"""Compare two folders by content, retaining enough detail to explain a move."""

import argparse
import hashlib
import json
import os
from collections import defaultdict
from pathlib import Path


def fingerprint(path):
    before = path.stat()
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    after = path.stat()
    if (before.st_size, before.st_mtime_ns, before.st_ino) != (
        after.st_size,
        after.st_mtime_ns,
        after.st_ino,
    ):
        raise OSError(f"file changed during read: {path.name}")
    return after.st_size, digest


def regular_files(root):
    if not root.is_dir():
        raise NotADirectoryError(root)

    def fail(error):
        raise error

    for base, dirs, files in os.walk(root, onerror=fail):
        current = Path(base)
        dirs[:] = sorted(
            d for d in dirs
            if not (current / d).is_symlink()
            and not getattr(current / d, "is_junction", lambda: False)()
        )
        for filename in sorted(files):
            path = current / filename
            if not path.is_symlink() and path.is_file():
                yield path


def snapshot(root):
    root = Path(root).resolve(strict=True)
    return {
        path.relative_to(root).as_posix(): fingerprint(path)
        for path in regular_files(root)
    }


def save(root, target):
    root, target = Path(root).resolve(), Path(target)
    if target.resolve().is_relative_to(root) or target.is_symlink():
        raise ValueError("save the manifest outside the input folder")
    result = {"version": 1, "files": snapshot(root)}
    with target.open("x", encoding="utf8", newline="\n") as fp:
        json.dump(result, fp, sort_keys=True, ensure_ascii=False, indent=2)
        fp.write("\n")


def read(path):
    obj = json.loads(Path(path).read_text(encoding="utf8"))
    if not isinstance(obj, dict) or obj.get("version") != 1:
        raise ValueError("unknown manifest version")
    if not isinstance(obj.get("files"), dict):
        raise ValueError("missing files")
    result = {}
    for name, value in obj["files"].items():
        if not isinstance(value, list) or len(value) != 2:
            raise ValueError("invalid file record")
        size, digest = value
        if (
            type(size) is not int or size < 0 or not isinstance(digest, str)
            or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest)
        ):
            raise ValueError("invalid size or digest")
        result[name] = (size, digest)
    return result


def by_content(files):
    groups = defaultdict(list)
    for name in sorted(files):
        groups[files[name]].append(name)
    return dict(groups)


def moves(left, right):
    a, b = by_content(left), by_content(right)
    return sorted(
        (paths[0], b[key][0])
        for key, paths in a.items()
        if len(paths) == 1 and len(b.get(key, [])) == 1
    )


def diff(old, new):
    common = old.keys() & new.keys()
    lost = {name: old[name] for name in old.keys() - common}
    found = {name: new[name] for name in new.keys() - common}
    moved = moves(lost, found)
    return {
        "changed": sorted(name for name in common if old[name] != new[name]),
        "moved": moved,
        "missing": sorted(lost.keys() - {a for a, _ in moved}),
        "added": sorted(found.keys() - {b for _, b in moved}),
    }


def duplicate_bytes(files):
    return sum(
        size * (len(paths) - 1)
        for (size, _), paths in by_content(files).items()
    )


def inventory(path):
    p = Path(path)
    return snapshot(p) if p.is_dir() else read(p)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    record = commands.add_parser("save")
    record.add_argument("folder", type=Path)
    record.add_argument("out", type=Path)
    compare = commands.add_parser("diff")
    compare.add_argument("old", type=Path)
    compare.add_argument("new", type=Path)
    stats = commands.add_parser("info")
    stats.add_argument("source", type=Path)
    args = cli.parse_args(argv)
    if args.action == "save":
        save(args.folder, args.out)
    elif args.action == "info":
        files = inventory(args.source)
        print(json.dumps({"files": len(files), "duplicate_bytes": duplicate_bytes(files)}))
    else:
        result = diff(inventory(args.old), inventory(args.new))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return int(any(result.values()))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError) as exc:
        raise SystemExit(f"manifest: {exc}") from None
