"""training/make_dataset.py: split by video, label checks (no training, no GPU needed)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "make_dataset", Path(__file__).resolve().parents[2] / "training" / "make_dataset.py")
md = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(md)


def _video(root: Path, name: str, frames: int, label: str | None = "0 0.5 0.5 0.2 0.2") -> None:
    img = root / "raw" / name / "images"
    lab = root / "raw" / name / "labels"
    img.mkdir(parents=True)
    lab.mkdir()
    for i in range(frames):
        (img / f"f{i}.jpg").write_bytes(b"\xff\xd8fake")
        if label is not None and i % 2 == 0:  # odd frames: no label file = no bug
            (lab / f"f{i}.txt").write_text(label + "\n")


def _dataset(tmp_path: Path, videos: int = 7) -> Path:
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "classes.txt").write_text("clipping\n")
    for v in range(videos):
        _video(tmp_path, f"vid{v}", frames=4)
    return tmp_path


def test_split_is_by_video_and_complete(tmp_path):
    data_yaml = md.build(_dataset(tmp_path))
    info = json.loads((data_yaml.parent / "split.json").read_text())
    splits = info["splits"]
    seen = [v for s in splits.values() for v in s["videos"]]
    assert sorted(seen) == [f"vid{v}" for v in range(7)] and len(seen) == len(set(seen))
    assert all(splits[p]["videos"] for p in ("train", "val", "test"))
    for part, s in splits.items():
        names = [p.name for p in (data_yaml.parent / "images" / part).iterdir()]
        assert len(names) == s["images"] == 4 * len(s["videos"])
        assert {n.split("__")[0] for n in names} == set(s["videos"])  # no video leaks into another split
        assert s["images_with_bug"] == 2 * len(s["videos"])
        assert len(list((data_yaml.parent / "labels" / part).iterdir())) == s["images"]  # empty .txt for negatives
    text = data_yaml.read_text()
    assert "nc: 1" in text and "0: clipping" in text


def test_split_is_deterministic(tmp_path):
    a = json.loads((md.build(_dataset(tmp_path / "a")).parent / "split.json").read_text())["splits"]
    b = json.loads((md.build(_dataset(tmp_path / "b")).parent / "split.json").read_text())["splits"]
    assert {k: v["videos"] for k, v in a.items()} == {k: v["videos"] for k, v in b.items()}


def test_needs_three_videos(tmp_path):
    with pytest.raises(md.DatasetError, match="at least 3 videos"):
        md.build(_dataset(tmp_path, videos=2))


@pytest.mark.parametrize("bad, msg", [
    ("0 0.5 0.5 0.2", "expected 5 numbers"),
    ("1 0.5 0.5 0.2 0.2", "class 1"),
    ("0 120 80 30 30", "between 0 and 1"),
])
def test_bad_labels_are_refused(tmp_path, bad, msg):
    (tmp_path / "classes.txt").write_text("clipping\n")
    for v in range(3):
        _video(tmp_path, f"vid{v}", frames=2, label=bad if v == 1 else "0 0.5 0.5 0.2 0.2")
    with pytest.raises(md.DatasetError, match=msg):
        md.build(tmp_path)


def test_missing_classes_file(tmp_path):
    with pytest.raises(md.DatasetError, match="classes.txt"):
        md.build(tmp_path)
