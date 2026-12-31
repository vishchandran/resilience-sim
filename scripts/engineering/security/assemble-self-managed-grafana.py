#!/usr/bin/env python3

"""Assemble a Grafana rootfs without extracting donor archive paths."""

import argparse
import copy
import hashlib
import json
import os
import pathlib
import tarfile

REPO = pathlib.Path(__file__).resolve().parents[3]
INPUTS = REPO / "infra/build/self-managed/grafana"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(stream):
    result = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        result.update(block)
    return result.hexdigest()


def file_digest(file):
    with file.open("rb") as stream:
        return digest(stream)


def normalize(name):
    require(not name.startswith("/"), "Absolute archive path")
    path = pathlib.PurePosixPath(name)
    require(".." not in path.parts, "Unsafe archive path")
    return str(path)


def verify_checksums(manifest):
    for line in manifest.read_text().splitlines():
        expected, filename = line.split(maxsplit=1)
        target = (INPUTS / filename).resolve()

        require(
            INPUTS.resolve() in target.parents,
            "Checksum path outside input directory",
        )
        require(file_digest(target) == expected,
                "Input checksum mismatch: " + filename)


def load_contract():
    verify_checksums(INPUTS / "BUILD-INPUTS.sha256")
    verify_checksums(INPUTS / "SHA256SUMS")

    contract = json.loads(
        (INPUTS / "assembly-contract.json").read_text()
    )

    replacements = {}

    for record in contract["replacements"]:
        target = record["target"]
        require(target.startswith("/usr/share/grafana/"),
                "Invalid replacement destination")

        name = normalize(target.lstrip("/"))

        require(name not in replacements,
                "Duplicate replacement destination")

        replacements[name] = record

    require(len(replacements) == 29,
            "Replacement inventory mismatch")

    return replacements


def inventory(archive):
    result = {}

    for member in archive:
        name = normalize(member.name)

        require(name not in result,
                "Duplicate archive member: " + name)

        require(
            member.isfile() or member.isdir()
            or member.issym() or member.islnk(),
            "Unsupported filesystem member: " + name,
        )

        require(
            not any(
                "xattr" in key.lower() or "acl" in key.lower()
                for key in member.pax_headers
            ),
            "Extended metadata requires separate qualification",
        )

        if member.islnk():
            normalize(member.linkname)

        result[name] = member

    return result


def metadata(member):
    return (
        member.type, member.uid, member.gid,
        member.mode, member.uname, member.gname,
        member.linkname, member.mtime,
        {
            key: value
            for key, value in member.pax_headers.items()
            if not (key == "path" and value == member.name)
        },
    )


def assemble(donor, binaries, output, replacements):
    require(donor.is_file(), "Donor archive missing")
    require(not output.exists(), "Output already exists")

    sources = {}

    for name, record in replacements.items():
        root = INPUTS if record["kind"] == "manifest" else binaries
        source = (root / record["source"]).resolve()

        require(root.resolve() in source.parents,
                "Replacement source outside approved directory")
        require(source.is_file(), "Replacement missing: " + name)
        require(source.stat().st_size == record["bytes"],
                "Replacement size mismatch: " + name)
        require(file_digest(source) == record["sha256"],
                "Replacement digest mismatch: " + name)

        sources[name] = source

    print("Replacement inputs: 29/29 PASS", flush=True)

    temporary = output.with_name(output.name + ".partial")
    require(not temporary.exists(), "Partial archive already exists")

    try:
        with tarfile.open(donor, "r:*") as original:
            members = inventory(original)

            for name in replacements:
                require(name in members, "Missing donor path: " + name)
                require(members[name].isfile(),
                        "Replacement is not a regular file: " + name)

            for member in members.values():
                if member.islnk():
                    require(
                        normalize(member.linkname) not in replacements,
                        "Hardlink references replacement target",
                    )

            with tarfile.open(
                temporary, "x", format=tarfile.PAX_FORMAT
            ) as candidate:

                for name, member in members.items():
                    entry = copy.copy(member)
                    entry.pax_headers = dict(member.pax_headers)

                    if name in replacements:
                        source = sources[name]
                        entry.size = source.stat().st_size
                        entry.pax_headers.pop("size", None)

                        with source.open("rb") as stream:
                            candidate.addfile(entry, stream)

                    elif member.isfile():
                        with original.extractfile(member) as stream:
                            candidate.addfile(entry, stream)

                    else:
                        candidate.addfile(entry)

        print("Archive assembly: COMPLETE", flush=True)

        with tarfile.open(donor, "r:*") as original:
            with tarfile.open(temporary, "r:*") as candidate:

                before = inventory(original)
                after = inventory(candidate)

                require(before.keys() == after.keys(),
                        "Filesystem inventory mismatch")

                verified = 0

                for name, previous in before.items():
                    current = after[name]

                    require(metadata(previous) == metadata(current),
                            "Metadata mismatch: " + name)

                    if not previous.isfile():
                        continue

                    with candidate.extractfile(current) as stream:
                        actual = digest(stream)

                    if name in replacements:
                        expected = replacements[name]["sha256"]
                        verified += 1
                    else:
                        require(previous.size == current.size,
                                "Unexpected size change: " + name)

                        with original.extractfile(previous) as stream:
                            expected = digest(stream)

                    require(actual == expected,
                            "Content mismatch: " + name)

                require(verified == 29,
                        "Replacement verification incomplete")

                print("Filesystem entries:", len(after))
                print("Verified replacements:", verified)
                print("Unexpected material differences: 0")

        os.link(temporary, output)
        temporary.unlink()

        print("Rootfs SHA256:", file_digest(output))
        print("Verified rootfs archive:", output)

    except Exception:
        print("Assembly failed; partial evidence retained if created.")
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["verify", "assemble"])
    parser.add_argument("--donor", type=pathlib.Path)
    parser.add_argument("--binaries", type=pathlib.Path)
    parser.add_argument("--output", type=pathlib.Path)

    args = parser.parse_args()
    replacements = load_contract()

    print("Sealed assembly contract: PASS")
    print("Approved replacement destinations:", len(replacements))

    if args.mode == "assemble":
        require(
            all((args.donor, args.binaries, args.output)),
            "Donor, binaries and output are required",
        )

        assemble(
            args.donor.resolve(),
            args.binaries.resolve(),
            args.output.resolve(),
            replacements,
        )

    print("Publication / deployment: NONE")


if __name__ == "__main__":
    main()
