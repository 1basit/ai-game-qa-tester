"""Build a YOLO training dataset from labelled frames, split BY VIDEO.

Input (what the labelling team produces, e.g. a CVAT export in YOLO format):

    training/datasets/<name>/
        classes.txt                      one class name per line, e.g. "clipping"
        raw/<video_id>/images/*.jpg|png  frames of ONE video (from `gameqa extract`)
        raw/<video_id>/labels/*.txt      YOLO labels, same file stem as the image:
                                         "<class> <x_centre> <y_centre> <width> <height>", all 0-1
                                         (an image with no .txt or an empty .txt = no bug in that frame)

Output:

    training/datasets/<name>/yolo/images/{train,val,test}/   copies, renamed <video_id>__<frame>
    training/datasets/<name>/yolo/labels/{train,val,test}/
    training/datasets/<name>/yolo/data.yaml                  what Ultralytics trains on
    training/datasets/<name>/yolo/split.json                 which video went where, and counts

Rule (AGENTS.md, evaluation protocol): a video goes to exactly ONE of train / val / test.
Frames of one video look almost identical, so splitting by frame would leak test pictures
into training and make the score look better than it is.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


class DatasetError(Exception):
    pass


def read_classes(root: Path) -> list[str]:
    f = root / "classes.txt"
    if not f.exists():
        raise DatasetError(f"missing {f}: write one class name per line (e.g. 'clipping')")
    names = [line.strip() for line in f.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not names:
        raise DatasetError(f"{f} is empty")
    return names


def check_label_file(path: Path, n_classes: int) -> int:
    """Return the number of boxes; raise DatasetError on a malformed line."""
    boxes = 0
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        parts = line.split()
        if not parts:
            continue
        if len(parts) != 5:
            raise DatasetError(f"{path}:{i}: expected 5 numbers, got {len(parts)}")
        try:
            cls = int(parts[0])
            x, y, w, h = (float(p) for p in parts[1:])
        except ValueError as exc:
            raise DatasetError(f"{path}:{i}: not numbers: {line!r}") from exc
        if not 0 <= cls < n_classes:
            raise DatasetError(f"{path}:{i}: class {cls} but classes.txt has {n_classes} classes")
        if not all(0.0 <= v <= 1.0 for v in (x, y, w, h)) or w == 0 or h == 0:
            raise DatasetError(f"{path}:{i}: box values must be between 0 and 1 (normalised): {line!r}")
        boxes += 1
    return boxes


def scan_video(vdir: Path, n_classes: int) -> list[tuple[Path, Path | None, int]]:
    """(image, label or None, n_boxes) for every image of one video folder."""
    img_dir = vdir / "images"
    lab_dir = vdir / "labels"
    if not img_dir.is_dir():
        raise DatasetError(f"{vdir}: missing images/ folder")
    items = []
    for img in sorted(p for p in img_dir.iterdir() if p.suffix.lower() in IMAGE_EXT):
        lab = lab_dir / (img.stem + ".txt")
        if lab.exists():
            items.append((img, lab, check_label_file(lab, n_classes)))
        else:
            items.append((img, None, 0))
    if not items:
        raise DatasetError(f"{img_dir}: no images")
    return items


def split_videos(videos: list[str], val: float, test: float, seed: str) -> dict[str, list[str]]:
    """Deterministic split by video name (same input -> same split on every PC)."""
    if len(videos) < 3:
        raise DatasetError(f"need at least 3 videos to split by video (train/val/test), found {len(videos)}")
    order = sorted(videos, key=lambda v: hashlib.sha256(f"{seed}:{v}".encode()).hexdigest())
    n = len(order)
    n_test = max(1, round(n * test))
    n_val = max(1, round(n * val))
    if n_test + n_val >= n:
        n_test, n_val = 1, 1
    return {"test": sorted(order[:n_test]), "val": sorted(order[n_test:n_test + n_val]),
            "train": sorted(order[n_test + n_val:])}


def build(root: Path, val: float = 0.15, test: float = 0.15, seed: str = "gameqa") -> Path:
    root = root.resolve()
    names = read_classes(root)
    raw = root / "raw"
    if not raw.is_dir():
        raise DatasetError(f"missing {raw}: put one folder per video inside it (raw/<video_id>/images, labels)")
    videos = sorted(p.name for p in raw.iterdir() if p.is_dir())
    for v in videos:
        if "__" in v:
            raise DatasetError(f"video folder name {v!r} must not contain '__'")
    scanned = {v: scan_video(raw / v, len(names)) for v in videos}
    split = split_videos(videos, val, test, seed)

    out = root / "yolo"
    if out.exists():
        shutil.rmtree(out)
    stats: dict[str, dict] = {}
    for part, vids in split.items():
        (out / "images" / part).mkdir(parents=True)
        (out / "labels" / part).mkdir(parents=True)
        n_img = n_pos = n_box = 0
        for v in vids:
            for img, lab, boxes in scanned[v]:
                stem = f"{v}__{img.stem}"
                shutil.copy2(img, out / "images" / part / (stem + img.suffix.lower()))
                target = out / "labels" / part / (stem + ".txt")
                if lab is not None:
                    shutil.copy2(lab, target)
                else:
                    target.write_text("", encoding="utf-8")
                n_img += 1
                n_pos += boxes > 0
                n_box += boxes
        stats[part] = {"videos": vids, "images": n_img, "images_with_bug": n_pos,
                       "images_without_bug": n_img - n_pos, "boxes": n_box}
        if n_img == 0:
            raise DatasetError(f"the {part} split is empty")

    yaml_lines = [f"path: {out.as_posix()}", "train: images/train", "val: images/val", "test: images/test",
                  f"nc: {len(names)}", "names:"] + [f"  {i}: {n}" for i, n in enumerate(names)]
    (out / "data.yaml").write_text("\n".join(yaml_lines) + "\n", encoding="utf-8")
    (out / "split.json").write_text(json.dumps({"classes": names, "seed": seed, "splits": stats}, indent=2),
                                    encoding="utf-8")
    return out / "data.yaml"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dataset", help="dataset folder, e.g. training/datasets/clipping")
    ap.add_argument("--val", type=float, default=0.15, help="share of videos for validation (default 0.15)")
    ap.add_argument("--test", type=float, default=0.15, help="share of videos for the final test (default 0.15)")
    ap.add_argument("--seed", default="gameqa", help="changes which videos land in which split")
    a = ap.parse_args(argv)
    try:
        data_yaml = build(Path(a.dataset), a.val, a.test, a.seed)
    except DatasetError as exc:
        print(f"DATASET ERROR: {exc}", file=sys.stderr)
        return 2
    info = json.loads((data_yaml.parent / "split.json").read_text(encoding="utf-8"))
    for part, s in info["splits"].items():
        print(f"{part:5s}: {len(s['videos'])} videos, {s['images']} images "
              f"({s['images_with_bug']} with a bug, {s['boxes']} boxes)")
    print(f"written: {data_yaml}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
