import copy
import hashlib
import pathlib
import sys
import tarfile

root = pathlib.Path(sys.argv[1])
build = pathlib.Path(sys.argv[2])

original = root / "original-rootfs.tar"
corrected = root / "corrected-rootfs.tar"

replacements = {
    "bin/prometheus": build / "prometheus",
    "bin/promtool": build / "promtool",
}

def normalized(name):
    while name.startswith("./"):
        name = name[2:]
    return name.rstrip("/")

seen = set()
replaced = set()
count = 0

with tarfile.open(original, "r:") as src:
    with tarfile.open(corrected, "w:", format=tarfile.PAX_FORMAT) as dst:
        for entry in src:
            name = normalized(entry.name)

            if name.startswith("/") or ".." in name.split("/"):
                raise RuntimeError("Unsafe archive path")

            if name in seen:
                raise RuntimeError("Duplicate archive path: " + name)

            seen.add(name)
            count += 1

            if not (
                entry.isfile() or entry.isdir()
                or entry.issym() or entry.islnk()
            ):
                raise RuntimeError("Unsupported entry: " + name)

            if entry.sparse:
                raise RuntimeError("Sparse entry: " + name)

            if entry.islnk() and normalized(entry.linkname) in replacements:
                raise RuntimeError("Hardlink to replacement: " + name)

            if any(
                "xattr" in key.lower() or "acl" in key.lower()
                for key in entry.pax_headers
            ):
                raise RuntimeError("Extended metadata requires review")

            if name in replacements:
                if not entry.isfile():
                    raise RuntimeError("Replacement is not a regular file")

                updated = copy.copy(entry)
                updated.pax_headers = dict(entry.pax_headers)
                updated.pax_headers.pop("size", None)
                updated.size = replacements[name].stat().st_size

                with replacements[name].open("rb") as payload:
                    dst.addfile(updated, payload)

                replaced.add(name)
                print("Replaced:", name)
            elif entry.isfile():
                with src.extractfile(entry) as payload:
                    dst.addfile(entry, payload)
            else:
                dst.addfile(entry)

if replaced != set(replacements):
    raise RuntimeError("Incomplete binary replacement")

def inventory(filename):
    result = {}

    with tarfile.open(filename, "r:") as archive:
        for entry in archive:
            digest = None

            if entry.isfile():
                h = hashlib.sha256()

                with archive.extractfile(entry) as payload:
                    for chunk in iter(lambda: payload.read(1048576), b""):
                        h.update(chunk)

                digest = h.hexdigest()

            result[normalized(entry.name)] = (
                entry.type, entry.mode, entry.uid, entry.gid,
                entry.linkname, entry.mtime, entry.size, digest,
                {k: v for k, v in entry.pax_headers.items()
                 if k not in ("path", "linkpath", "size")}
            )

    return result

before = inventory(original)
after = inventory(corrected)

if before.keys() != after.keys():
    raise RuntimeError("Filesystem inventory changed")

changes = {
    name for name in before if before[name] != after[name]
}

if changes != set(replacements):
    raise RuntimeError("Unexpected filesystem changes: " + str(changes))

for name in replacements:
    if before[name][:6] != after[name][:6]:
        raise RuntimeError("Replacement metadata changed: " + name)

    if before[name][8] != after[name][8]:
        raise RuntimeError("Replacement extended metadata changed")

    expected = hashlib.sha256()

    with replacements[name].open("rb") as payload:
        for chunk in iter(lambda: payload.read(1048576), b""):
            expected.update(chunk)

    if after[name][7] != expected.hexdigest():
        raise RuntimeError("Replacement checksum mismatch")

print("Filesystem entries:", count)
print("Material changes:", len(changes))
print("Unrelated filesystem changes: 0")
print("Filesystem reconciliation: PASS")
