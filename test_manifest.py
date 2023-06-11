import json
import pytest
import manifest as m


def test_empty_folder(tmp_path):
    assert m.snapshot(tmp_path) == {}
    with pytest.raises(FileNotFoundError):
        m.snapshot(tmp_path / "gone")
