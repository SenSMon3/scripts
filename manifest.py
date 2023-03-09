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
