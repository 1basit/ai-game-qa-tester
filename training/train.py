"""Train a YOLOv8 detector on our labelled game footage (or run a practice check).

    python training/train.py --practice              # 3-epoch run on a tiny generated dataset:
                                                    # proves the GPU + install work, no labels needed
    python training/train.py                         # real run on training/datasets/clipping
    python training/train.py training/datasets/clipping --model yolov8m.pt --epochs 150

Steps of a real run:
1. build the dataset, split BY VIDEO (make_dataset.py): train / val / test,
2. train on train, choose the best epoch on val (Ultralytics does this),
3. score the best model ONCE on test (videos it never saw) and write TRAINING_SUMMARY.md,
4. copy the best weights to training/models/<run>.pt, ready to bring back to the main PC.

The test score is the number to report. Do not change settings after looking at it and
re-run, or it stops being a fair test (AGENTS.md, evaluation protocol); if you do, say so.
"""

from __future__ import annotations

import argparse
import json
import platform
import random
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_dataset  # noqa: E402


def pick_device(requested: str | None) -> str:
    import torch

    if requested:
        return requested
    if torch.cuda.is_available():
        return "0"
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def describe_device(device: str) -> str:
    import torch

    if device not in ("cpu", "mps") and torch.cuda.is_available():
        idx = int(device.split(",")[0])
        p = torch.cuda.get_device_properties(idx)
        return f"GPU {idx}: {p.name}, {p.total_memory / 2**30:.1f} GB (CUDA {torch.version.cuda})"
    return {"mps": "Apple GPU (MPS)", "cpu": "CPU only (no CUDA GPU found)"}.get(device, device)


def make_practice_dataset(root: Path, videos: int = 3, frames: int = 16) -> Path:
    """A tiny generated dataset (coloured squares on noise) in the same layout as real data."""
    from PIL import Image, ImageDraw

    if root.exists():
        shutil.rmtree(root)
    (root / "raw").mkdir(parents=True)
    (root / "classes.txt").write_text("square\n", encoding="utf-8")
    rng = random.Random(0)
    for v in range(videos):
        img_dir = root / "raw" / f"practice_video{v + 1}" / "images"
        lab_dir = img_dir.parent / "labels"
        img_dir.mkdir(parents=True)
        lab_dir.mkdir()
        for f in range(frames):
            im = Image.effect_noise((320, 320), 40).convert("RGB")
            d = ImageDraw.Draw(im)
            w, h = rng.randint(40, 120), rng.randint(40, 120)
            x, y = rng.randint(0, 320 - w), rng.randint(0, 320 - h)
            d.rectangle([x, y, x + w, y + h], fill=(220, 40, 200))
            im.save(img_dir / f"frame_{f:04d}.jpg", quality=90)
            (lab_dir / f"frame_{f:04d}.txt").write_text(
                f"0 {(x + w / 2) / 320:.6f} {(y + h / 2) / 320:.6f} {w / 320:.6f} {h / 320:.6f}\n", encoding="utf-8")
    return root


def metrics_dict(m) -> dict:
    return {"precision": round(float(m.box.mp), 4), "recall": round(float(m.box.mr), 4),
            "mAP50": round(float(m.box.map50), 4), "mAP50-95": round(float(m.box.map), 4)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dataset", nargs="?", default=str(HERE / "datasets" / "clipping"),
                    help="dataset folder (default training/datasets/clipping)")
    ap.add_argument("--practice", action="store_true", help="3-epoch check on a generated dataset")
    ap.add_argument("--model", default=None, help="start weights (default yolov8s.pt; practice: yolov8n.pt)")
    ap.add_argument("--epochs", type=int, default=None, help="default 100 (practice: 3)")
    ap.add_argument("--imgsz", type=int, default=None, help="image size (default 640; practice: 320)")
    ap.add_argument("--batch", type=int, default=16, help="images per step (16 fits an RTX 3080 at 640)")
    ap.add_argument("--device", default=None, help="'0' = first GPU (default if CUDA), 'cpu', 'mps'")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)

    try:
        from ultralytics import YOLO
    except ImportError:
        print("ultralytics is not installed: run training\\TRAIN.bat (Windows) or pip install ultralytics",
              file=sys.stderr)
        return 3

    device = pick_device(a.device)
    print(f"device : {describe_device(device)}")
    if device == "cpu":
        print("WARNING: training on the CPU is very slow. On the RTX PC check the NVIDIA driver and that the "
              "CUDA build of PyTorch is installed (TRAIN.bat does this).")

    if a.practice:
        ds = make_practice_dataset(HERE / "runs" / "practice_dataset")
        model, epochs, imgsz, name = a.model or "yolov8n.pt", a.epochs or 3, a.imgsz or 320, "practice"
    else:
        ds = Path(a.dataset)
        model, epochs, imgsz = a.model or "yolov8s.pt", a.epochs or 100, a.imgsz or 640
        name = f"{ds.name}_{Path(model).stem}_{time.strftime('%Y%m%d-%H%M%S')}"
        if not (ds / "raw").is_dir():
            print(f"No labelled data yet: {ds / 'raw'} does not exist.\n"
                  f"Put one folder per video there (images/ + labels/) and a classes.txt, see training/README.md.\n"
                  f"To check the GPU setup without data, run the practice mode.", file=sys.stderr)
            return 2

    try:
        data_yaml = make_dataset.build(ds)
    except make_dataset.DatasetError as exc:
        print(f"DATASET ERROR: {exc}", file=sys.stderr)
        return 2
    split = json.loads((data_yaml.parent / "split.json").read_text(encoding="utf-8"))
    for part, s in split["splits"].items():
        print(f"{part:5s}: {len(s['videos'])} videos, {s['images']} images, {s['boxes']} boxes")

    t0 = time.time()
    yolo = YOLO(model)
    yolo.train(data=str(data_yaml), epochs=epochs, imgsz=imgsz, batch=a.batch, device=device,
               workers=a.workers, project=str(HERE / "runs"), name=name, exist_ok=a.practice,
               plots=not a.practice, seed=0, deterministic=True, verbose=False)
    run_dir = Path(yolo.trainer.save_dir)
    best = run_dir / "weights" / "best.pt"
    train_minutes = (time.time() - t0) / 60

    best_model = YOLO(str(best))
    val_m = metrics_dict(best_model.val(data=str(data_yaml), split="val", imgsz=imgsz, device=device,
                                        plots=False, verbose=False))
    test_m = metrics_dict(best_model.val(data=str(data_yaml), split="test", imgsz=imgsz, device=device,
                                         plots=False, verbose=False))

    out_models = HERE / "models"
    out_models.mkdir(exist_ok=True)
    final = out_models / f"{name}.pt"
    shutil.copy2(best, final)

    summary = {
        "run": name, "practice": a.practice, "dataset": str(ds), "classes": split["classes"],
        "start_weights": model, "epochs": epochs, "imgsz": imgsz, "batch": a.batch,
        "device": describe_device(device), "python": platform.python_version(),
        "train_minutes": round(train_minutes, 1), "splits": split["splits"],
        "val": val_m, "test": test_m, "weights": str(final),
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    md = [f"# Training summary: {name}", "",
          "PRACTICE RUN on a generated dataset: these numbers say nothing about game bugs." if a.practice else
          "Report the **test** row: those videos were never used for training or for choosing the epoch.", "",
          f"- classes: {', '.join(split['classes'])}", f"- start weights: {model}, {epochs} epochs, image size {imgsz}",
          f"- device: {summary['device']}, training time {summary['train_minutes']} min",
          f"- videos: train {len(split['splits']['train']['videos'])}, val {len(split['splits']['val']['videos'])}, "
          f"test {len(split['splits']['test']['videos'])}", "",
          "| split | precision | recall | mAP50 | mAP50-95 |", "|---|---|---|---|---|",
          *(f"| {k} | {m['precision']} | {m['recall']} | {m['mAP50']} | {m['mAP50-95']} |"
            for k, m in (("val", val_m), ("test", test_m))),
          "", f"Weights: `{final}` (copy this file to data/models/ on the main PC; never commit it)."]
    (run_dir / "TRAINING_SUMMARY.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print("\n" + "\n".join(md[2:]))
    print(f"\nrun folder: {run_dir}")
    if a.practice:
        print("\nPRACTICE OK: the setup works. Add your labelled data and run TRAIN.bat again for the real model.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
