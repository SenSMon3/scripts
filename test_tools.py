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


def test_text(tmp_path, monkeypatch):
    src = tmp_path / "in"
    src.mkdir()
    (src / "a.csv").write_bytes("name\n小岛\n".encode("gbk"))
    (src / "b.csv").write_text("name\n山\n", "utf8")
    invoke(monkeypatch, "merge-csv", src, "-o", tmp_path / "out", "--apply")
    assert (tmp_path / "out/merged.csv").read_text("utf-8-sig").splitlines() == [
        "name",
        "小岛",
        "山",
    ]
    invoke(monkeypatch, "utf8", src, "-o", tmp_path / "text", "--apply")
    assert (tmp_path / "text/a.csv").read_text("utf8").endswith("小岛\n")


def test_no_read_for_unique_sizes(tmp_path, monkeypatch):
    for name, data in [
        ("first", "a"),
        ("second", "b"),
        ("third", "a"),
        ("unique", "ab"),
    ]:
        (tmp_path / name).write_text(data)
    calls = []
    digest = tools.hashlib.file_digest

    def checked(file, algorithm):
        calls.append(file.name)
        return digest(file, algorithm)

    monkeypatch.setattr(tools.hashlib, "file_digest", checked)
    assert tools.group(sorted(tmp_path.iterdir())) == [
        [tmp_path / "first", tmp_path / "third"]
    ]
    assert len(calls) == 3 and str(tmp_path / "unique") not in calls


@pytest.mark.parametrize("bad", ["b,a\n1,2\n", "a,b\n1,2,3\n", "a,b\n1\n"])
def test_csv_mismatch_leaves_no_partial_table(tmp_path, monkeypatch, bad):
    src = tmp_path / "tables"
    src.mkdir()
    (src / "a.csv").write_text("a,b\n1,2\n", encoding="utf8")
    (src / "b.csv").write_text(bad, encoding="utf8")
    with pytest.raises(ValueError):
        invoke(monkeypatch, "merge-csv", src)
    with pytest.raises(ValueError):
        invoke(monkeypatch, "merge-csv", src, "-o", tmp_path / "out", "--apply")
    assert not (tmp_path / "out/merged.csv").exists()
