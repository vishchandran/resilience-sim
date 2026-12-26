#!/usr/bin/env python3
"""Prepare restricted, hash-verified Python service build contexts."""

import argparse
import hashlib
import json
import re
import shutil
import http.client
import ssl
from urllib.parse import urlsplit

from pathlib import Path


def sha256(content):
    return hashlib.sha256(content).hexdigest()



def download_wheel(url):
    """Download only from the approved HTTPS artifact host."""
    parsed = urlsplit(url)

    if (
        parsed.scheme != "https"
        or parsed.netloc != "files.pythonhosted.org"
        or not parsed.path.startswith("/")
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Unapproved build tooling URL")

    connection = http.client.HTTPSConnection(
        "files.pythonhosted.org",
        port=443,
        timeout=60,
        context=ssl.create_default_context(),
    )

    try:
        connection.request("GET", parsed.path)
        response = connection.getresponse()

        if response.status != 200:
            raise ValueError(
                "Build tooling download rejected"
            )

        return response.read()
    finally:
        connection.close()


def prepare(root, component, destination, cache):

    build = root / "infra/build/python-service"
    service = root / "services" / component

    lock = json.loads(
        (build / "build-tooling.lock.json").read_text()
    )

    if not (lock['schema_version'] == 1):
        raise ValueError("Build context integrity check failed: lock['schema_version'] == 1")
    if not (lock['package'] == 'pip'):
        raise ValueError("Build context integrity check failed: lock['package'] == 'pip'")
    if not (lock['runtime_installation_allowed'] is False):
        raise ValueError("Build context integrity check failed: lock['runtime_installation_allowed'] is False")

    filename = lock["filename"]

    if not (re.fullmatch('pip-[A-Za-z0-9._-]+\\.whl', filename)):
        raise ValueError("Build context integrity check failed: re.fullmatch('pip-[A-Za-z0-9._-]+\\\\.whl', filename)")

    if not (re.fullmatch('[a-f0-9]{64}', lock['sha256'])):
        raise ValueError("Build context integrity check failed: re.fullmatch('[a-f0-9]{64}', lock['sha256'])")

    if not (lock['url'].startswith('https://files.pythonhosted.org/')):
        raise ValueError("Build context integrity check failed: lock['url'].startswith('https://files.pythonhosted.org/')")

    if not (not destination.exists()):
        raise ValueError('Build context integrity check failed: not destination.exists()')

    cache.mkdir(parents=True, exist_ok=True)

    wheel = cache / filename

    if wheel.exists():
        content = wheel.read_bytes()
    else:
        content = download_wheel(lock["url"])

    if not (sha256(content) == lock['sha256']):
        raise ValueError('Build tooling integrity verification failed')

    if not wheel.exists():
        wheel.write_bytes(content)

    destination.mkdir(parents=True)

    tooling = destination / "build-tooling"
    tooling.mkdir()

    (tooling / filename).write_bytes(content)

    shutil.copy2(
        build / "Dockerfile",
        destination / "Dockerfile",
    )

    shutil.copy2(
        service / "requirements.txt",
        destination / "requirements.txt",
    )

    application = service / "application"

    if not (application.is_dir()):
        raise ValueError('Build context integrity check failed: application.is_dir()')

    files = sorted(application.rglob("*.py"))

    if not (files):
        raise ValueError('Build context integrity check failed: files')

    for source in files:

        if not (not source.is_symlink()):
            raise ValueError('Build context integrity check failed: not source.is_symlink()')

        relative = source.relative_to(application)

        target = (
            destination / "application" / relative
        )

        target.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        shutil.copy2(source, target)

    manifest = {
        "component": component,
        "tooling_version": lock["version"],
        "tooling_sha256": lock["sha256"],
        "application_files": len(files),
        "files": {
            str(file.relative_to(destination)):
                sha256(file.read_bytes())
            for file in sorted(destination.rglob("*"))
            if file.is_file()
        },
    }

    print(json.dumps(manifest, indent=2))


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--root",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--component",
        choices=("ledger", "api-gateway"),
        required=True,
    )

    parser.add_argument(
        "--destination",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--cache",
        type=Path,
        required=True,
    )

    args = parser.parse_args()

    prepare(
        args.root.resolve(),
        args.component,
        args.destination.resolve(),
        args.cache.resolve(),
    )


if __name__ == "__main__":
    main()
