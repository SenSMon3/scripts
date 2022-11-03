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


def merge_csv(files, target):
    # Validate before creating a file, even in dry-run mode.
    headers = None
    for p in files:
        rows = csv.reader(io.StringIO(decode(p), newline=""), strict=True)
        head = next(rows, None)
        if not head:
            continue
        if headers is None:
            headers = head
        if head != headers:
            raise ValueError(f"{p.name} 的列名或顺序不同")
        for row in rows:
            if row and len(row) != len(head):
                raise ValueError(
                    f"{p.name} 第 {rows.line_num} 行有 {len(row)} 列，应为 {len(head)} 列"
                )
    if headers is None:
        raise ValueError("所有 CSV 都是空的")
    if target is None:
        return
    with target.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for p in files:
            rows = csv.reader(io.StringIO(decode(p), newline=""), strict=True)
            if next(rows, None):
                writer.writerows(row for row in rows if row)
