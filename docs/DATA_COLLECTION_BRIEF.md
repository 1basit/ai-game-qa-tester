# Master brief: data collection for the clipping model

**For:** Zayyam Waseem (data collection), and any AI assistant helping him (Claude, ChatGPT,
Gemini, Copilot…). Furqan Khalid does the same job and can use this brief too.
**From:** Abdul Basit (group leader). **Last updated:** 2026-12-04.

Part A explains the whole project from A to Z. Part B is the job, step by step. Part C is the
rules. Part D is a checklist and troubleshooting.

---

## 0. Instructions for the AI assistant (read this first)

You are helping a student on a Final Year Project team **collect and label gameplay videos**
for training an object detector. Work like this:

1. **Read this whole file before answering.** Then, if you can read the repository, also skim
   `AGENTS.md` (project rules), `training/README.md` (how training works) and
   `docs/PROJECT_GUIDE.md` §11b (how the existing detectors work).
2. **Your job is Part B.** Help Zayyam plan recordings, run the commands, follow the labelling
   rules in §B4 exactly, check his folder layout, and fix errors. Answer in simple English.
3. **Use the commands as written here.** They match the scripts in this repository. If he is on
   macOS or Linux, translate the Windows commands (backslashes, `mkdir`) to that system.
4. **Never invent results or numbers.** Every number in this project comes from a real run.
   Do not tell him "the model will reach X %": nobody knows until the test run. If something was
   not tested, say so.
5. **Do not change the labelling rules on your own.** If a case is unclear, tell him to skip that
   picture, write it in the log, and ask Abdul. Consistency matters more than any single frame.
6. **Never suggest uploading videos, frames or labels to GitHub.** They stay out of git.
7. **When he is unsure what the team wants, the answer is: ask Abdul.** Do not guess decisions
   such as deadlines, which games to use, or changes to the folder layout.

---

# Part A: the project from A to Z

## A1. What the project is

**AI Game QA Tester: Automated Game Bug Detection and Reporting Using AI and Computer Vision.**
Final Year Project, PUCIT, University of the Punjab. Supervisor: Ma'am Tayyaba.

**The problem:** game testers watch hours of gameplay video by hand to find bugs. Short bugs
(a half-second freeze, a gun poking through a wall) are easy to miss, and "it felt laggy" does
not tell a developer **when** it happened or **how bad** it was.

**Our idea:** software that watches a recorded gameplay **video** (no access to the game or its
code) and reports each bug with its **exact time**, evidence pictures, charts and a Word report.

## A2. The team

| Person | Role |
|---|---|
| Abdul Basit (BCSF23M526) | Group leader; designed and built the system: video engine, FPS analysis, the five detectors, testing, documentation, model training |
| Furqan Khalid (BCSF23M534) | Data collection: record gameplay, collect real bug footage, label it |
| **Zayyam Waseem (BCSF23M549)** | **Data collection: record gameplay, label it, build the labelled dataset (this brief)** |
| Husnain Mughal (BCSF23M530) | GUI and web: local web page, results page, on-screen charts, dashboard |

## A3. How the tool works (the pipeline)

1. **Gameplay video in**: any screen recording (.mp4, .mkv, .avi).
2. **Read every picture** (frame) and its exact time.
3. **Line pictures up ("Step 0")**: cancel the camera's movement, so only real changes are left.
4. **Run five checks** (below).
5. **Bug report**: every bug with its time, a screenshot, a short clip, charts, a Word file.

People use it from the **terminal** (`python main.py analyze --video game.mp4`) or a **local web
page** (`python main.py --gui`).

## A4. The five bug types and where each one stands

| # | Feature | What it finds | How (today) | Status (real numbers) |
|---|---|---|---|---|
| 1 | **FPS / lag** | freezes, FPS drops, stutter | counts repeated pictures while the camera moves | **Works.** Hidden-bug exam videos: 26 of 27 found, 0 false alarms. 4 RDR2 recordings with the game's own FPS counter: 3 match, 1 unsure |
| 2 | **Texture pop-in** | a surface suddenly turns sharp or blurry | image maths (SSIM + detail check) | In development: score 0.76 on computer-made test videos; on a real video all 9 alarms were false (menus) |
| 3 | **Animation glitch** | flicker, jitter, one-frame jumps | optical flow + rules | In development: score 0.92 on computer-made test videos; false alarms at video cuts and menus on real video |
| 4 | **NPC problems** | T-pose, frozen/sliding NPC, ragdoll | pretrained YOLOv8 + MediaPipe Pose + rules | In development: found 1 real T-pose (rule tuned on that same video); frozen/ragdoll untested; floating not built |
| 5 | **Clipping** | a gun or body going through a wall | hand-written rules | **Failed:** on 10 real clipping moments it was about as good as guessing, so it is switched off |

Sources: `docs/EVALUATION.md`, `evaluation/results/`, `DEVELOPMENT_PROGRESS.md`.

## A5. Why your job is now the most important one

- **No AI model has been trained by the team yet.** The detectors use models pretrained by
  others (YOLOv8 on real-world photos, MediaPipe) or hand-written rules.
- Clipping (feature 5) failed with hand-written rules because a flat picture cannot show
  whether a gun is *behind* a wall or *inside* it. The plan is to **teach YOLOv8 a new class,
  `clipping`**, from labelled examples. A trained model can learn the look of clipping.
- **The training setup is ready and tested**: a friend's PC with an RTX 3080 runs
  `training\TRAIN.bat` (one double-click). What is missing is **the labelled data**. Without
  it, nothing can be trained. That is your job.

## A6. Words you will see

| Word | Meaning |
|---|---|
| Frame | one still picture of a video (60 per second at 60 FPS) |
| Clipping | an object or body visibly passing into or through something solid |
| Label | the answer for one picture: a box around each clipping, or nothing if there is none |
| Bounding box | a rectangle drawn around the thing to find |
| YOLO format | one `.txt` per picture, one line per box: `class x_centre y_centre width height`, all between 0 and 1 |
| CVAT | free website for drawing boxes on pictures (app.cvat.ai) |
| Positive / negative | a picture with a bug / a picture without one. The model needs both |
| Train / validation / test | the model learns on train, the best version is picked on validation, and the final honest score is measured on test |
| Split by video | a whole video goes to only one of train / validation / test, never spread across them |

## A7. Where things are in the repository

```
AGENTS.md                      project rules for AI assistants (read it)
docs/PROJECT_GUIDE.md          the whole project in simple English
docs/DATA_COLLECTION_BRIEF.md  this file
training/README.md             how training works on the GPU PC
training/TRAIN.bat             one double-click: setup + training (Windows, NVIDIA)
training/make_dataset.py       checks labels and splits the data by video (you can run it too)
training/train.py              trains YOLOv8 and writes the score
evaluation/videos/sources.md   where every test video came from
```

Videos, frames, labels and trained models are **not** in git (size and licences).

---

# Part B: your job, step by step

**Goal:** a folder called `clipping` with many short gameplay videos cut into pictures, every
picture labelled (box around each clipping, or no box), in exactly the layout in §B6.

## B0. Install once

| Tool | Why | How (Windows) |
|---|---|---|
| OBS Studio | record gameplay | obsproject.com |
| FFmpeg | cut videos into pictures | `winget install Gyan.FFmpeg`, then open a new terminal and check `ffmpeg -version` |
| CVAT account | draw the boxes | free account at app.cvat.ai |
| Git (optional) | get the repository | `git clone https://github.com/1basit/ai-game-qa-tester.git` (Abdul must add you as a collaborator first) |
| Python 3 (optional) | run the checker in §B7 | python.org |

## B1. Record the videos

Record two kinds of clips. The model needs both.

| Kind | What to record | How to cause it |
|---|---|---|
| Clipping, first person | the gun or hands going into a wall (like the YouTube Unity video in our tests) | walk into walls and corners with the gun out; aim at a wall up close |
| Clipping, third person | a body, arm or leg going through a wall, post, door or another character (like our RDR2 "Clipping Bug Test") | walk into posts, doors and crowds; squeeze through gaps |
| Falling through things | a character sinking into a floor or falling through a roof (like our RDR2 "Collision Bug") | ragdoll on stairs, roofs and slopes |
| **Normal (no clipping)** | the same games and places, close to walls and objects but **not** through them | normal play right next to walls, posts and other characters |

**Settings:** 1920 × 1080, 60 FPS, MP4. **No webcam, no FPS counter, no overlays** (the model
could learn the overlay instead of the bug). **10 to 60 seconds per clip**, one scene per clip.

**Variety beats quantity:** at least 3 different games; indoor and outdoor; day and night;
first and third person. The test uses videos the model never saw, so it must not just memorise
one map.

**File names:** `game_place_number.mp4`, only letters, numbers and single underscores, e.g.
`rdr2_saloon_door_01.mp4`. **Never two underscores in a row (`__`)**: the script refuses it.

**Licence:** own recordings are fine. Someone else's footage (YouTube) only where the licence
allows it, and its link goes in the log.

## B2. Fill the video log (one row per video, right after recording)

| Video file | Game | Recorded by | Date | Source | Length (s) | Clipping moments (s) | Notes |
|---|---|---|---|---|---|---|---|
| rdr2_saloon_door_01.mp4 *(example)* | Red Dead Redemption 2 | Zayyam | 2026-12-05 | own recording | 24 | 6.0–9.5, 15.2–17.0 | arm through door frame |

- **Clipping moments:** start–end in seconds, or `none` for a normal clip.
- Keep it as a shared sheet so Furqan and Abdul can see it. Abdul adds the videos to
  `evaluation/videos/sources.md` later.

## B3. Cut each video into pictures

Take **5 pictures per second** (60 FPS neighbours look almost identical). A 30 s clip gives 150
pictures. The folder name must equal the video name without `.mp4`.

One video (Windows, in the folder that holds the videos):

```
mkdir clipping\raw\rdr2_saloon_door_01\images
ffmpeg -i rdr2_saloon_door_01.mp4 -vf fps=5 -q:v 2 clipping\raw\rdr2_saloon_door_01\images\frame_%05d.jpg
```

All videos in the folder at once (PowerShell):

```
Get-ChildItem *.mp4 | ForEach-Object { $n = $_.BaseName; New-Item -ItemType Directory -Force "clipping\raw\$n\images" | Out-Null; ffmpeg -loglevel error -i $_.FullName -vf fps=5 -q:v 2 "clipping\raw\$n\images\frame_%05d.jpg" }
```

**One recording = one folder.** Never split one recording into two folders: the training script
keeps each folder together in train, validation or test, and a split recording would leak test
pictures into training.

## B4. Draw the boxes in CVAT (the most important step)

**Set up once:**
1. Log in at app.cvat.ai.
2. Create a project `gameqa-clipping` with one label: `clipping`, type **rectangle**.
3. For each video, create a task in that project, named like the video, and upload that
   video's `images` folder.

**The labelling rules (everyone uses exactly these):**

1. **Box it** when a gun, hand, body part or object visibly goes **into or through** something
   solid: a wall, door, post, floor or another character.
2. **What the box covers:** the whole object that is clipping (the whole gun, the whole arm)
   plus the small part of the surface where it disappears. Tight, no extra empty space.
3. **One box per clipping.** Two separate clippings in one picture = two boxes.
4. **No box** when the object is only close to the surface, touching it, or normally hidden
   **behind** it.
5. **Not sure?** Delete that picture from the folder and write it in the log notes. Never guess.
6. **Every picture left in the folder must be checked.** A picture without a box means "no
   clipping here". A clipping you forgot to box teaches the model that clipping is normal. If you
   will not label some pictures, delete them.

**Export:**
1. Task → Actions → **Export task dataset** → format **YOLO 1.1**.
2. Unzip. Copy the `.txt` files (inside `obj_train_data`) into a `labels` folder next to that
   video's `images` folder.
3. Each `.txt` must have the same name as its picture: `frame_00012.jpg` ↔ `frame_00012.txt`.
   A picture with no clipping may have an empty `.txt` or none at all; both mean "no clipping".
4. Open one `.txt`: every line is `0` followed by four numbers between 0 and 1.

## B5. Second pair of eyes

Furqan checks about 1 in 10 of your labelled pictures, and you check 1 in 10 of his. Fix
disagreements together. If you change a rule, re-check the pictures labelled before the change
and tell Abdul.

## B6. The folder layout (exactly this)

```
clipping\
    classes.txt                      one line: clipping
    raw\
        rdr2_saloon_door_01\
            images\frame_00001.jpg ...
            labels\frame_00001.txt ...
        rdr2_saloon_door_02\
            images\ ...
            labels\ ...
```

## B7. Check it before sending (optional, needs Python and the repository)

From the repository folder:

```
python training\make_dataset.py C:\path\to\clipping
```

It checks every label file and prints how the videos would be split, for example
`train: 7 videos, 1050 images (310 with a bug, 330 boxes)`. Errors name the file and line, e.g.
`class 1 but classes.txt has 1 classes` or `box values must be between 0 and 1`. It also writes a
`yolo` folder inside `clipping`; delete that before zipping if you like (training rebuilds it).

## B8. Hand it over

1. Zip the whole `clipping` folder and send it to Abdul (Google Drive or USB). **Not GitHub.**
2. Abdul puts it on the GPU PC as `training\datasets\clipping\` and double-clicks
   `training\TRAIN.bat`. It splits the videos about 70 / 15 / 15 % into train / validation /
   test, trains YOLOv8, and reports precision, recall and mAP on the **test** videos.

---

# Part C: rules we must not break

1. **No fake results.** Never write a number in a report or slide that did not come from a real
   run. If something was not tested, say "not tested".
2. **Split by video, never by picture.** (The script does this; do not work around it, e.g. by
   copying one recording into two folders.)
3. **No data in git.** Videos, frames, labels, models stay out of GitHub.
4. **Licences.** Only footage we recorded or may use; every source in the log.
5. **Same rules for everyone**; unclear cases are skipped and logged, not guessed.
6. **Do not tune on the test score.** If Abdul retrains after seeing the test score, that must be
   disclosed in the report.

---

# Part D: targets, checklist, troubleshooting

## D1. Targets

| Milestone | Videos | Labelled pictures with clipping | Purpose |
|---|---|---|---|
| Minimum to run | 3 | any | the script refuses fewer than 3 videos |
| First real try | 10 or more, from 3+ games | a few hundred, plus about as many normal pictures | first honest score |
| Good model | as many as possible, many games | about 1,500 (Ultralytics' suggestion per class) | a result worth presenting |

Deadline for the first real try: **to be agreed with Abdul.**

## D2. Checklist

- [ ] Agree with Furqan who records which games
- [ ] Record clipping clips and normal clips (B1)
- [ ] One log row per video (B2)
- [ ] Cut each video into a frame folder at 5 pictures per second (B3)
- [ ] Label every picture in CVAT, export YOLO 1.1, copy into `labels` (B4)
- [ ] Cross-check 1 in 10 with Furqan (B5)
- [ ] `classes.txt` + layout exactly as B6; run the checker if you can (B7)
- [ ] Zip and send to Abdul (B8)

## D3. Troubleshooting

| Problem | Fix |
|---|---|
| `ffmpeg` is not recognised | open a new terminal after installing; or reinstall with `winget install Gyan.FFmpeg` |
| CVAT label file names do not match the pictures | upload the pictures with their original names (`frame_00001.jpg` …); do not rename them in CVAT |
| Checker: `need at least 3 videos` | add more video folders under `raw\` |
| Checker: `must not contain '__'` | rename the video folder: single underscores only |
| Checker: `missing images/ folder` | each video folder needs `images\` (and `labels\`) directly inside it |
| Checker: `box values must be between 0 and 1` | the export was not YOLO format; export again as YOLO 1.1 |
| Unsure whether something is clipping | skip it: delete the picture, note it in the log, ask Abdul |
