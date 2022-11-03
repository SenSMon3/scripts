"""Batch utilities. Reads the original tree and writes only to a new destination."""

import argparse
import csv
import hashlib
import io
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

PIC = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff", ".gif"}
VIDEO = {".mov", ".mp4", ".mkv", ".avi", ".webm", ".m4v"}


def group(files):
    by_size = defaultdict(list)
    for p in files:
        by_size[p.stat().st_size].append(p)
    duplicates = []
    for candidates in by_size.values():
        if len(candidates) < 2:
            continue
        hashes = defaultdict(list)
        for p in candidates:
            with p.open("rb") as f:
                hashes[hashlib.file_digest(f, "sha256").hexdigest()].append(p)
        duplicates.extend(group for group in hashes.values() if len(group) > 1)
    return duplicates


def decode(p):
    b = p.read_bytes()
    if b.startswith((b"\xff\xfe", b"\xfe\xff")):
        return b.decode("utf16")
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("gb18030")
