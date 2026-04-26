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


def test_changed_during_read(tmp_path, monkeypatch):
    p = tmp_path / "busy"
    p.write_bytes(b"a")
    original = m.hashlib.file_digest

    def change(stream, algo):
        result = original(stream, algo)
        p.write_bytes(b"longer")
        return result

    monkeypatch.setattr(m.hashlib, "file_digest", change)
    with pytest.raises(OSError, match="changed"):
        m.fingerprint(p)


def test_manifest_inside_tree(tmp_path):
    with pytest.raises(ValueError):
        m.save(tmp_path, tmp_path / "index.json")
    assert not list(tmp_path.iterdir())


def test_round_trip(tmp_path):
    root = tmp_path / "input"
    root.mkdir()
    (root / "空.txt").touch()
    path = tmp_path / "x.json"
    m.save(root, path)
    assert m.read(path) == m.snapshot(root)
    assert str(tmp_path) not in path.read_text("utf8")


def test_existing_manifest(tmp_path):
    root = tmp_path / "src"
    root.mkdir()
    path = tmp_path / "old.json"
    path.write_bytes(b"keep")
    with pytest.raises(FileExistsError):
        m.save(root, path)
    assert path.read_bytes() == b"keep"


@pytest.mark.parametrize("bad", [
    [], {"version": 2}, {"version": 1, "files": []},
    {"version": 1, "files": {"a": [True, "f" * 64]}},
    {"version": 1, "files": {"a": [-1, "a" * 64]}},
    {"version": 1, "files": {"a": [0, "X" * 64]}},
    {"version": 1, "files": {"a": None}},
])
def test_bad_record(tmp_path, bad):
    path = tmp_path / "broken.json"
    path.write_text(json.dumps(bad))
    with pytest.raises(ValueError):
        m.read(path)


def test_same_path():
    result = m.diff({"a": (1, "old")}, {"a": (1, "new")})
    assert result == {"changed": ["a"], "added": [], "missing": [], "moved": []}


def test_single_move():
    result = m.diff({"old/x": (2, "x")}, {"new/y": (2, "x")})
    assert result["moved"] == [("old/x", "new/y")]
    assert not result["missing"] and not result["added"]


def test_ambiguous_sources():
    result = m.diff({"A": 1, "B": 1}, {"Y": 1})
    assert not result["moved"]
    assert result["missing"] == ["A", "B"]
    assert result["added"] == ["Y"]


def test_new_copy():
    result = m.diff({"a": 1}, {"a": 1, "b": 1})
    assert result["added"] == ["b"]
    assert not result["moved"]


def test_swapped():
    result = m.diff({"a": 1, "b": 2}, {"a": 2, "b": 1})
    assert result["changed"] == ["a", "b"]
    assert not result["moved"]


def test_bytes():
    files = {"a": (8, "x"), "b": (8, "y"), "c": (8, "x"), "d": (8, "x")}
    assert m.duplicate_bytes(files) == 16


def test_cli(tmp_path, capsys):
    root = tmp_path / "src"
    root.mkdir()
    path = tmp_path / "old.json"
    assert m.main(["save", str(root), str(path)]) == 0
    assert m.main(["diff", str(path), str(root)]) == 0
    capsys.readouterr()
    (root / "new").touch()
    assert m.main(["diff", str(path), str(root)]) == 1
    assert json.loads(capsys.readouterr().out)["added"] == ["new"]


def test_info(tmp_path, capsys):
    for name in ("A", "B"):
        (tmp_path / name).write_bytes(b"123")
    assert m.main(["info", str(tmp_path)]) == 0
    assert json.loads(capsys.readouterr().out) == {"files": 2, "duplicate_bytes": 3}


def test_diff_is_reversible():
    a = {"old": "q", "m": "h", "same": "s", "gone": "n"}
    b = {"new": "q", "m": "v", "same": "s", "plus": "w"}
    left, right = m.diff(a, b), m.diff(b, a)
    assert left["changed"] == right["changed"]
    assert left["missing"] == right["added"] and right["missing"] == left["added"]
    assert left["moved"] == [(y, x) for x, y in right["moved"]]
