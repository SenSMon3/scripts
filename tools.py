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


def sheet(files, target):
    if len(files) > 400:
        raise ValueError("每次最多 400 张图片")
    cols = min(4, len(files))
    rows = (len(files) + cols - 1) // cols
    pic = Image.new("RGB", (cols * 272 + 16, rows * 208 + 59), "#182232")
    draw = ImageDraw.Draw(pic)
    try:
        font = ImageFont.truetype("msyh.ttc", 14)
        title = ImageFont.truetype("msyhbd.ttc", 19)
    except OSError:
        font = ImageFont.load_default(size=14)
        title = ImageFont.load_default(size=19)
    draw.text(
        (22, 14),
        f"CONTACT SHEET     /     {len(files):02d} FILES",
        fill="#edf6ff",
        font=title,
    )
    for i, path in enumerate(files):
        x, y = 16 + (i % cols) * 272, 54 + i // cols * 208
        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im)
            original = im.size
            im.thumbnail((256, 160))
            pic.paste(im, (x + (256 - im.width) // 2, y + (160 - im.height) // 2))
        draw.text((x, y + 166), path.name[:20], fill="#f5f6ff", font=font)
        draw.text(
            (x + 256, y + 166),
            "%d × %d" % original,
            anchor="ra",
            font=font,
            fill="#afbed0",
        )
    pic.save(target)


def process(cmd, src, dest, size):
    if cmd in ("rename", "flatten", "sort"):
        shutil.copy2(src, dest)
    elif cmd in ("resize", "webp-to-png"):
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im)
            if cmd == "resize":
                im.thumbnail((size, size))
            im.save(dest, format="PNG")
    elif cmd == "utf8":
        with dest.open("x", encoding="utf8", newline="") as f:
            f.write(decode(src))
    elif cmd in ("extract-audio", "compress-video"):
        opts = (
            ["-map", "0:a:0", "-vn", "-c:a", "pcm_s16le"]
            if cmd == "extract-audio"
            else [
                "-map",
                "0:v:0",
                "-map",
                "0:a?",
                "-c:v",
                "libx264",
                "-crf",
                "25",
                "-c:a",
                "aac",
                "-movflags",
                "+faststart",
            ]
        )
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-n",
                "-i",
                str(src),
                *opts,
                str(dest),
            ],
            check=True,
        )
