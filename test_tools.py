import sys

import pytest
import tools
from PIL import Image


def invoke(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["tools.py"] + list(map(str, args)))
    tools.main()


def test_safe_copy(tmp_path, monkeypatch):
    src = tmp_path / "in"
    src.mkdir()
    (src / "a.txt").write_text("x")
    (src / "sub").mkdir()
    (src / "sub/a.txt").write_text("x")
    dst = tmp_path / "out"
    invoke(monkeypatch, "rename", src, "-o", dst)
    assert not dst.exists()
    assert len(tools.group([src / "a.txt", src / "sub/a.txt"])) == 1
    for d in [src, src / "inside"]:
        with pytest.raises(SystemExit):
            invoke(monkeypatch, "sort", src, "-o", d, "--apply")
    for cmd in ("flatten", "sort", "rename"):
        out = dst / cmd
        invoke(monkeypatch, cmd, src, "--recursive", "-o", out, "--apply")
        assert len(list(out.rglob("*.txt"))) == 2
        with pytest.raises(SystemExit):
            invoke(monkeypatch, cmd, src, "-o", out, "--apply")
    assert (src / "a.txt").read_text() == "x"


def test_pictures(tmp_path, monkeypatch):
    src = tmp_path / "in"
    src.mkdir()
    Image.new("RGB", (70, 50)).save(src / "input.webp")
    for cmd in ["webp-to-png", "sheet", "resize"]:
        out = tmp_path / cmd
        invoke(monkeypatch, cmd, src, "-o", out, "--apply", "--size", 35)
        with Image.open(next(out.glob("*.png"))) as im:
            if cmd == "resize":
                assert im.size == (35, 25)
            im.verify()
