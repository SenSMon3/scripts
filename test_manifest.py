import json
import pytest
import manifest as m


def test_empty_folder(tmp_path):
    assert m.snapshot(tmp_path) == {}
    with pytest.raises(FileNotFoundError):
        m.snapshot(tmp_path / "gone")


def test_relative_names(tmp_path):
    items = []
    for label in ("left", "right"):
        root = tmp_path / label
        (root / "图").mkdir(parents=True)
        (root / "图/图 01.txt").write_bytes(b"hello")
        items.append(m.snapshot(root))
    assert items[0] == items[1]
    assert list(items[0]) == ["图/图 01.txt"]
