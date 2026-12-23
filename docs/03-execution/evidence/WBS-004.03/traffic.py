import concurrent.futures
import json
import os
import sys
import time
import urllib.request
import uuid

phase = sys.argv[1]
count = int(sys.argv[2])
region = os.environ["SERVICE_REGION"]

address = {
    "ca": "172.30.240.10",
    "us": "172.30.241.10",
}[region]

def request(index):
    trace_id = uuid.uuid4().hex
    parent_id = uuid.uuid4().hex[:16]

    req = urllib.request.Request(
        f"http://{address}:8080/",
        headers={
            "traceparent": f"00-{trace_id}-{parent_id}-01",
        },
    )

    start = time.monotonic()
    status = None
    error = None

    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            status = response.status
            response.read()
    except Exception as exc:
        error = str(exc)

    return {
        "phase": phase,
        "region": region,
        "index": index,
        "trace_id": trace_id,
        "status": status,
        "error": error,
        "duration_ms": round(
            (time.monotonic() - start) * 1000, 3
        ),
    }

with concurrent.futures.ThreadPoolExecutor(
    max_workers=4
) as executor:
    for result in executor.map(request, range(count)):
        print(json.dumps(result), flush=True)
