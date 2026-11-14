"""Bounded local ZIP/RAR ingestion. Originals are never modified."""

import argparse
import ctypes as C
import ctypes.util
import shutil
import stat
import zipfile
from pathlib import Path, PurePosixPath

from ml.common import digest, write_json

MAX_TOTAL = 4 * 1024**3
MAX_MEMBER = 1024**3
ALLOWED = {".jpg", ".jpeg", ".png", ".webp", ".txt", ".md", ".pdf", ".rar"}


def safe_name(name):
    p = PurePosixPath(name)
    if not name or "\\" in name or ":" in name or p.is_absolute() or ".." in p.parts or not p.parts:
        raise ValueError(f"Unsafe archive path: {name!r}")
    return p


def preflight(entries, compressed_bytes):
    seen, total = set(), 0
    if len(entries) > 20000:
        raise ValueError("Archive entry limit exceeded")
    for e in entries:
        path = safe_name(e["name"])
        if str(path) in seen:
            raise ValueError("Duplicate archive path")
        seen.add(str(path))
        if e["link"] or e["encrypted"] or e["kind"] not in {"file", "directory"}:
            raise ValueError("Links, special files and encryption are not permitted")
        if e["kind"] == "file" and path.suffix.lower() not in ALLOWED:
            raise ValueError(f"Unexpected archive file type: {path}")
        if not 0 <= e["bytes"] <= MAX_MEMBER:
            raise ValueError("Member size limit exceeded")
        total += e["bytes"]
    if total > MAX_TOTAL or total > max(1, compressed_bytes) * 200:
        raise ValueError("Archive expansion budget exceeded")
    return total


class RarReader:
    """Use Ubuntu's existing libarchive; no external executable/download required."""

    def __init__(self, path):
        library = ctypes.util.find_library("archive")
        if not library:
            raise ValueError("RAR requires system libarchive, which is unavailable")
        self.lib = C.CDLL(library)
        signatures = {
            "archive_read_new": (C.c_void_p, []),
            "archive_read_support_format_rar": (C.c_int, [C.c_void_p]),
            "archive_read_support_format_rar5": (C.c_int, [C.c_void_p]),
            "archive_read_open_filename": (C.c_int, [C.c_void_p, C.c_char_p, C.c_size_t]),
            "archive_read_next_header": (C.c_int, [C.c_void_p, C.POINTER(C.c_void_p)]),
            "archive_entry_pathname": (C.c_char_p, [C.c_void_p]),
            "archive_entry_size": (C.c_int64, [C.c_void_p]),
            "archive_entry_filetype": (C.c_uint, [C.c_void_p]),
            "archive_entry_symlink": (C.c_char_p, [C.c_void_p]),
            "archive_entry_hardlink": (C.c_char_p, [C.c_void_p]),
            "archive_entry_is_encrypted": (C.c_int, [C.c_void_p]),
            "archive_read_data": (C.c_ssize_t, [C.c_void_p, C.c_void_p, C.c_size_t]),
            "archive_error_string": (C.c_char_p, [C.c_void_p]),
            "archive_read_free": (C.c_int, [C.c_void_p]),
        }
        for name, (result, args) in signatures.items():
            fn = getattr(self.lib, name)
            fn.restype, fn.argtypes = result, args
        self.handle = self.lib.archive_read_new()
        self.lib.archive_read_support_format_rar(self.handle)
        self.lib.archive_read_support_format_rar5(self.handle)
        self.check(self.lib.archive_read_open_filename(self.handle, str(path).encode(), 10240))

    def check(self, code):
        if code < 0:
            message = self.lib.archive_error_string(self.handle)
            raise ValueError(f"libarchive: {message.decode() if message else code}")

    def entries(self):
        entry = C.c_void_p()
        while True:
            result = self.lib.archive_read_next_header(self.handle, C.byref(entry))
            if result == 1:
                break
            self.check(result)
            kind = self.lib.archive_entry_filetype(entry)
            yield {
                "name": self.lib.archive_entry_pathname(entry).decode("utf-8"),
                "bytes": self.lib.archive_entry_size(entry),
                "kind": "file"
                if stat.S_ISREG(kind)
                else "directory"
                if stat.S_ISDIR(kind)
                else "special",
                "link": bool(
                    self.lib.archive_entry_symlink(entry) or self.lib.archive_entry_hardlink(entry)
                ),
                "encrypted": bool(self.lib.archive_entry_is_encrypted(entry)),
            }

    def copy(self, target, expected):
        buffer, count = C.create_string_buffer(1 << 20), 0
        while True:
            n = self.lib.archive_read_data(self.handle, buffer, len(buffer))
            self.check(n)
            if n == 0:
                break
            count += n
            if count > expected:
                raise ValueError("RAR payload exceeds header size")
            target.write(buffer.raw[:n])
        if count != expected:
            raise ValueError("RAR payload length mismatch")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.lib.archive_read_free(self.handle)


def inspect(path):
    path = Path(path)
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            entries = [
                {
                    "name": i.filename,
                    "bytes": i.file_size,
                    "kind": "directory" if i.is_dir() else "file",
                    "link": stat.S_IFMT(i.external_attr >> 16)
                    not in {0, stat.S_IFREG, stat.S_IFDIR},
                    "encrypted": bool(i.flag_bits & 1),
                }
                for i in z.infolist()
            ]
        kind = "ZIP"
    else:
        with path.open("rb") as f:
            if not f.read(8).startswith(b"Rar!\x1a\x07"):
                raise ValueError("Only ZIP or RAR supported")
        with RarReader(path) as rar:
            entries = list(rar.entries())
        kind = "RAR"
    total = preflight(entries, path.stat().st_size)
    return {
        "filename": path.name,
        "format": kind,
        "bytes": path.stat().st_size,
        "sha256": digest(path),
        "expanded_bytes": total,
        "entries": entries,
    }


def extract(path, destination):
    path, destination = Path(path), Path(destination)
    report = inspect(path)
    if destination.exists() or any(p.is_symlink() for p in [destination, *destination.parents]):
        raise ValueError("Destination must be new and have no symlink ancestors")
    parent = destination.parent
    parent.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(parent).free < report["expanded_bytes"] + 1024**3:
        raise ValueError("Insufficient disk with 1 GiB safety reserve")
    destination.mkdir()
    if report["format"] == "ZIP":
        with zipfile.ZipFile(path) as z:
            for e in report["entries"]:
                target = destination / e["name"]
                if e["kind"] == "directory":
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with z.open(e["name"]) as src, target.open("xb") as out:
                    count = 0
                    while chunk := src.read(1 << 20):
                        count += len(chunk)
                        if count > e["bytes"]:
                            raise ValueError("ZIP payload exceeds header size")
                        out.write(chunk)
                    if count != e["bytes"]:
                        raise ValueError("ZIP payload length mismatch")
    else:
        with RarReader(path) as rar:
            for index, e in enumerate(rar.entries()):
                if index >= len(report["entries"]) or e != report["entries"][index]:
                    raise ValueError("RAR headers changed after preflight")
                safe_name(e["name"])
                target = destination / e["name"]
                if e["kind"] == "directory":
                    target.mkdir(parents=True, exist_ok=True)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with target.open("xb") as out:
                        rar.copy(out, e["bytes"])
    if digest(path) != report["sha256"]:
        raise ValueError("Original archive changed during extraction")
    report["integrity"] = (
        "All payloads streamed without ZIP CRC/libarchive errors; original unchanged"
    )
    report["destination"] = str(destination)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", required=True)
    p.add_argument("--destination")
    p.add_argument("--report", required=True)
    args = p.parse_args()
    result = extract(args.archive, args.destination) if args.destination else inspect(args.archive)
    write_json(args.report, result)
    print({k: v for k, v in result.items() if k != "entries"})


if __name__ == "__main__":
    main()
