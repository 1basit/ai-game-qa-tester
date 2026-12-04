# Training a model on the GPU PC

One double-click sets everything up and trains: **`training\TRAIN.bat`** (Windows, NVIDIA GPU).
Tested target: RTX 3080 (10 GB), Ryzen 5 5600X, 32 GB RAM.

## On the GPU PC, once

1. Install the latest **NVIDIA driver** and **Git**.
2. Get the code:
   ```
   git clone https://github.com/1basit/ai-game-qa-tester.git
   cd ai-game-qa-tester
   git checkout fyp-implementation
   ```
   (The repo is private: the owner adds your GitHub account under Settings → Collaborators.)
3. Double-click `training\TRAIN.bat`.

The first run installs Python 3.12 if needed (winget asks you to accept its terms), creates
`training\.venv`, downloads PyTorch with CUDA and Ultralytics (about 3 GB), checks that the GPU is
visible, and then:

- **no labelled data yet** → a **practice run**: 3 epochs on a tiny generated dataset (coloured
  squares). It proves the install and the GPU work. Its numbers mean nothing about game bugs.
- **labelled data present** → the **real training** (below).

## The labelled data (from the data-collection team)

Full instructions for the people who record and label it (and their AI assistants):
`docs/DATA_COLLECTION_BRIEF.md`.

```
training\datasets\clipping\
    classes.txt                      one class per line, e.g.  clipping
    raw\<video_id>\images\*.jpg      frames of ONE video  (gameqa extract VIDEO -o ...)
    raw\<video_id>\labels\*.txt      YOLO labels from CVAT, same name as the image
```

- One folder per **video**. At least 3 videos; many more for a useful model.
- Label format (CVAT export "YOLO"): `class x_centre y_centre width height`, all 0–1.
- Frames **without** a bug are needed too: no `.txt`, or an empty one. Without them the model
  raises false alarms (gun close to the wall but not through it, etc.).
- Copy this folder to the GPU PC (USB / Google Drive). It is git-ignored: never commit data.

`make_dataset.py` splits **by video**: about 70 % of videos for training, 15 % validation,
15 % test. A video is never in two splits (frames of one video look alike; mixing them
would make the score look better than it is).

## What a real run does and gives you

```
TRAIN.bat                                   default: yolov8s, 100 epochs, image size 640, batch 16
TRAIN.bat --model yolov8m.pt --epochs 150   bigger model / longer
```

1. builds the dataset split, 2. trains (Ultralytics keeps the best epoch on **val**),
3. scores the best model **once on test**, 4. writes:

- `training\runs\<run>\TRAINING_SUMMARY.md` and `summary.json`: precision, recall, mAP50,
  mAP50-95 for val and test, the videos in each split, training time
- `training\models\<run>.pt`: the trained model. Bring it back to the main PC into `data\models\`.

**Report the test row.** If you change settings after seeing the test score and train again,
say so in the report (AGENTS.md, evaluation protocol).

## Other operating systems / by hand

```
python -m venv training/.venv
training/.venv/bin/pip install torch torchvision ultralytics
training/.venv/bin/python training/train.py --practice     # or: training/train.py <dataset>
```
