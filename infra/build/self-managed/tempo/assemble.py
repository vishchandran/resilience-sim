import copy
import hashlib
import io
import json
import pathlib
import sys
import tarfile

base = pathlib.Path(sys.argv[1])
original = pathlib.Path(sys.argv[2])
binary = pathlib.Path(sys.argv[3])
output = base / "corrected-rootfs.tar"
expected_version = "2026f-0+deb12u1"


def normalized(name):
    while name.startswith("./"):
        name = name[2:]
    name = name.rstrip("/")
    path = pathlib.PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"Unsafe path: {name}")
    return name or "."


def index(archive):
    result = {}
    for member in archive:
        name = normalized(member.name)
        if name in result:
            raise ValueError(f"Duplicate path: {name}")
        if not (
            member.isfile() or member.isdir()
            or member.issym() or member.islnk()
        ):
            raise ValueError(f"Unsupported entry: {name}")
        if member.sparse:
            raise ValueError(f"Sparse entry: {name}")
        result[name] = member
    return result


def read(archive, member):
    stream = archive.extractfile(member)
    if stream is None:
        raise ValueError(f"Missing file content: {member.name}")
    with stream:
        return stream.read()


def signature(archive, member):
    return {
        "type": member.type.hex(),
        "mode": member.mode,
        "uid": member.uid,
        "gid": member.gid,
        "link": member.linkname,
        "size": member.size,
        "sha256": (
            hashlib.sha256(read(archive, member)).hexdigest()
            if member.isfile() else None
        ),
    }


def require(condition, message="Validation failed"):
    if not condition:
        raise ValueError(message)


def field(record, key):
    matches = [
        line.split(":", 1)[1].strip()
        for line in record.splitlines()
        if line.startswith(key + ":")
    ]
    if len(matches) != 1:
        raise ValueError(f"Unexpected field count: {key}")
    return matches[0]


control = (base / "tzdata-new-control.txt").read_text()
old_status = (base / "tzdata-original-status.txt").read_text()

require(field(control, "Package") == "tzdata")
require(field(control, "Version") == expected_version)
require(field(control, "Architecture") == "all")
require(field(old_status, "Package") == "tzdata")

old_version = field(old_status, "Version")
require(old_version != expected_version)

print(f"tzdata original version: {old_version}")
print(f"tzdata replacement version: {expected_version}")

with tarfile.open(original, "r:*") as donor, \
     tarfile.open(base / "tzdata-payload.tar", "r:*") as package:

    before = index(donor)
    payload = index(package)
    root = payload.pop(".", None)
    if root is not None:
        if not root.isdir():
            raise ValueError("Package root is not a directory")
        print("Package archive root directory marker excluded")

    missing = set(payload) - set(before)
    if missing:
        raise ValueError(f"Unexpected new package paths: {missing}")

    status_paths = [
        name for name in before
        if name == "var/lib/dpkg/status.d/tzdata"
        or name.startswith("var/lib/dpkg/status.d/tzdata:")
    ]

    if len(status_paths) != 1:
        raise ValueError(
            "Expected one dedicated tzdata status fragment; "
            "do not modify a shared status database automatically"
        )

    status_path = status_paths[0]
    donor_status = read(donor, before[status_path]).decode()

    require(field(donor_status, "Package") == "tzdata")
    require(field(donor_status, "Version") == old_version)

    # Reconstruct metadata from the authenticated package control,
    # preserving the installed status from the original fragment.
    status_lines = [
        line for line in control.splitlines()
        if not line.startswith("Status:")
    ]

    original_status_fields = [
        line for line in donor_status.splitlines()
        if line.startswith("Status:")
    ]
    if len(original_status_fields) > 1:
        raise ValueError("Duplicate original Status fields")
    if original_status_fields:
        status_lines.insert(1, original_status_fields[0])
        print("Original installed status preserved")
    else:
        print("Distroless metadata convention preserved: no Status field")

    new_status = ("\n".join(status_lines) + "\n").encode()

    replacements = {
        "tempo": binary.read_bytes(),
        status_path: new_status,
    }

    timezone_entries = {}

    for name, member in payload.items():
        if member.isdir():
            continue

        if not name.startswith(("usr/share/zoneinfo/", "usr/share/doc/tzdata/")):
            # Non-runtime package files require separate review
            # if their contents differ.
            if signature(package, member) != signature(
                donor, before[name]
            ):
                raise ValueError(
                    f"Changed package entry outside timezone boundary: {name}"
                )
            continue

        if member.islnk():
            target_name = normalized(member.linkname)
            if target_name not in payload:
                raise ValueError(f"Missing package hardlink target: {name}")
            if not target_name.startswith(("usr/share/zoneinfo/", "usr/share/doc/tzdata/")):
                raise ValueError(f"Hardlink outside package boundary: {name}")
            if not payload[target_name].isfile():
                raise ValueError(f"Invalid package hardlink target: {name}")
        if not (member.isfile() or member.issym() or member.islnk()):
            raise ValueError(f"Unsupported timezone entry: {name}")

        timezone_entries[name] = member

    require(timezone_entries)
    require(before["tempo"].isfile())
    require(before[status_path].isfile())

    allowed = set(replacements) | set(timezone_entries)

    for name, member in before.items():
        if name not in allowed and member.islnk() and normalized(member.linkname) in allowed:
            raise ValueError(f"Hardlink to replacement path: {name}")

    with tarfile.open(output, "w", format=tarfile.PAX_FORMAT) as target:
        for name, member in before.items():
            entry = copy.copy(member)
            entry.pax_headers = dict(member.pax_headers)

            if name in replacements:
                data = replacements[name]
                entry.size = len(data)
                entry.pax_headers.pop("size", None)
                target.addfile(entry, io.BytesIO(data))

            elif name in timezone_entries:
                source = timezone_entries[name]
                entry = copy.copy(source)
                entry.name = member.name
                entry.pax_headers = dict(source.pax_headers)
                entry.pax_headers.pop("path", None)

                if source.isfile():
                    target.addfile(
                        entry, io.BytesIO(read(package, source))
                    )
                else:
                    target.addfile(entry)

            elif member.isfile():
                with donor.extractfile(member) as stream:
                    target.addfile(entry, stream)

            else:
                target.addfile(entry)

    print("=== FINAL FILESYSTEM RECONCILIATION ===")

    with tarfile.open(output, "r:*") as final:
        after = index(final)

        require(set(before) == set(after))

        changed = [
            name for name in before
            if signature(donor, before[name])
            != signature(final, after[name])
        ]

        unexpected = set(changed) - allowed
        require(not unexpected, str(unexpected))

        for name, member in timezone_entries.items():
            require(signature(package, member) == signature(final, after[name]), name)

        for name, data in replacements.items():
            require(read(final, after[name]) == data)

        for name in replacements:
            for attr in ("mode", "uid", "gid", "type"):
                require(getattr(before[name], attr) == getattr(after[name], attr))

        require("tempo" in changed)
        require(status_path in changed)

        changed_timezone = sorted(
            set(changed) & set(timezone_entries)
        )

        actual_timezone_changes = [
            name for name in changed_timezone
            if name.startswith("usr/share/zoneinfo/")
        ]
        print(f"Actual timezone changes: {len(actual_timezone_changes)}")
        print(f"Package documentation changes: {len(changed_timezone) - len(actual_timezone_changes)}")
        if not actual_timezone_changes:
            raise ValueError("No actual timezone payload changes")

        result = {
            "result": "PASS",
            "originalEntries": len(before),
            "finalEntries": len(after),
            "timezoneEntriesVerified": len(timezone_entries),
            "timezoneEntriesChanged": len(changed_timezone),
            "changedTimezonePaths": changed_timezone,
            "oldTzdataVersion": old_version,
            "newTzdataVersion": expected_version,
            "packageStatusPath": status_path,
            "binarySHA256": hashlib.sha256(
                replacements["tempo"]
            ).hexdigest(),
            "addedPaths": 0,
            "removedPaths": 0,
            "unrelatedChanges": 0,
        }

        (base / "filesystem-assemble.json").write_text(
            json.dumps(result, indent=2) + "\n"
        )

        for key, value in result.items():
            if key != "changedTimezonePaths":
                print(f"{key}: {value}")
