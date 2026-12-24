import concurrent.futures
import json
import math
import sys
import time
import urllib.request

region, address = sys.argv[1:3]
duration = int(sys.argv[3])
start_at = float(sys.argv[4])

url = f"http://{address}:8080/"
opener = urllib.request.build_opener(
    urllib.request.ProxyHandler({})
)

def request():
    started = time.monotonic()
    status = None
    error = None

    try:
        with opener.open(url, timeout=5) as response:
            status = response.status
            response.read()
    except Exception as exc:
        error = str(exc)

    return {
        "status": status,
        "error": error,
        "duration_ms": round(
            (time.monotonic() - started) * 1000, 3
        ),
    }

def warmup(_):
    result = request()
    assert result["status"] == 200, result

with concurrent.futures.ThreadPoolExecutor(
    max_workers=4
) as pool:
    list(pool.map(warmup, range(12)))

assert time.time() < start_at, "Warmup exceeded start boundary"

time.sleep(max(0, start_at - time.time()))

started = time.monotonic()
deadline = started + duration

def worker(_):
    results = []

    while time.monotonic() < deadline:
        results.append(request())

    return results

with concurrent.futures.ThreadPoolExecutor(
    max_workers=4
) as pool:
    results = [
        item
        for batch in pool.map(worker, range(4))
        for item in batch
    ]

elapsed = time.monotonic() - started

successful = [
    item["duration_ms"]
    for item in results
    if item["status"] == 200
]

successful.sort()

def percentile(p):
    if not successful:
        return None
    index = max(0, math.ceil(
        len(successful) * p / 100
    ) - 1)
    return successful[index]

summary = {
    "region": region,
    "workers": 4,
    "duration_seconds": round(elapsed, 3),
    "attempted": len(results),
    "successful": len(successful),
    "failed": len(results) - len(successful),
    "successful_rps": round(
        len(successful) / elapsed, 3
    ),
    "p50_ms": percentile(50),
    "p95_ms": percentile(95),
    "p99_ms": percentile(99),
    "max_ms": max(successful) if successful else None,
    "errors": [
        item for item in results
        if item["status"] != 200
    ],
}

print(json.dumps({
    "summary": summary,
    "requests": results,
}), flush=True)
