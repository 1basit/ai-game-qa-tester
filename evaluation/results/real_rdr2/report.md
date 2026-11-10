# Real-footage check: Red Dead Redemption 2 recordings with an FPS overlay (2026-11-10)

Four recordings provided by the team (file metadata: created 2026-11-09), Red Dead Redemption 2,
2560×1440, 60 FPS, H.264 ~115 Mbit/s, with an MSI Afterburner / RivaTuner on-screen overlay
(GPU/CPU load, **game FPS** and a **frame-time graph**). This is the first real footage with
in-game performance evidence and with characters on screen. Videos: `evaluation/videos/`
(git-ignored); per-video results: `*.analysis.json` here.

Method: `python main.py analyze --video <file>` with the **unchanged default settings** (target 60,
drop < 45 FPS, freeze ≥ 250 ms, stutter ≥ 3 missed/s). No threshold was changed after seeing these
videos. The tool's events were then compared with the overlay's frame-time graph, read from
crops of the video at several times (`stuttering_overlay_frametime.png`,
`clipping_overlay_frametime.png`).

## FPS analysis results

| Video | Length | Overlay (game) | Tool: events | Median eff. FPS | 1 % low | Measurable | Review |
|---|---|---|---|---|---|---|---|
| Smooth Gameplay | 34.0 s | 85–100 FPS, flat frame-time graph | **none** | 60 | 60 | 47 % | **Correct** (no false alarm) |
| Stuttering Gameplay | 7.3 s | FPS dips to 76, frame-time spikes up to 61.7 ms between ~1 and ~4.5 s, flat by ~6.5 s | **stutter 0.50–4.25 s** (up to 15 missed/s, avg 45 FPS); longest held picture 133 ms | 58.5 | 20 | 100 % | **Correct**: matches the overlay's spike period |
| Clipping Bug Test | 11.8 s | 85–91 FPS, frame-time graph almost flat (small bumps only) | **stutter 6.50–8.25 s** (up to 9 missed/s, avg 51 FPS) | 60 | 30 | 75 % | **Uncertain**: the video really contains 11 exact repeated pictures during motion in 6.4–7.5 s (difference ≈ 0.001 vs 1–3 for neighbours), but the game's graph shows no clear spike: most likely a recorder/encoder hitch, not game rendering |
| Collision Bug | 7.9 s | ~99–100 FPS, flat | **none** (2 isolated missed frames) | 60 | 60 | 100 % | **Correct** |

Processing: about 2× faster than real time at 1440p (Apple M1).

## Observations

- **The 60 FPS cap is real:** the game ran at 85–105 FPS, but a 60 FPS recording can never show
  more than 60. The tool correctly reports 60 for the smooth parts.
- **Stutter is visible even when the average is high:** in "Stuttering Gameplay" the overlay
  averages ~92–100 FPS, yet frame-time spikes (up to 61.7 ms) cause repeated pictures in the
  recording, and the tool reports them as stutter with a 1 % low of 20 FPS.
- **Game vs recorder cannot be separated from the video alone:** in "Clipping Bug Test" the
  repeats are real in the file, but the overlay suggests the game itself was steady.
- **Low "measurable" share in "Smooth Gameplay" (47 %):** a slow walk-and-talk scene. With the game
  at ~88 FPS captured at 60, consecutive pictures alternate between small and large differences;
  during slow motion the small steps fall under the repeat threshold and the motion test does
  not pass, so those stretches are skipped (no false alarms, but no measurement either).

## Visual bugs in these videos (for the other detectors)

| Video | What is on screen (reviewed by eye) |
|---|---|
| Stuttering Gameplay | the player character stands in a **T-pose-like reference pose** (arms straight, angled down) from the start until ~6.5 s |
| Collision Bug | the character **ragdolls off a roof and ends up inside / through the building** (falls through geometry) |
| Clipping Bug Test | the character walks into a wooden post and an NPC; body overlap with the post |
| Smooth Gameplay | normal walk-and-talk scene (clean reference) |

### NPC anomaly detector on "Stuttering Gameplay" (default settings): **0 detections, missed**

YOLOv8 finds the character in every checked frame (confidence 0.91–0.96) and MediaPipe finds the
pose; elbows are straight (163–177°) and the wrist span is 3.2–3.4× shoulder width (rule ≥ 2.2),
but:
1. **Arm angle:** measured 21–35° from the torso, outside the rule's 70–110° window (the rule
   was written for a textbook 90° T-pose; this game's reference pose holds the arms lower, and the
   pose model may underestimate the angle on this outfit).
2. **Viewmodel filter:** the character's box touches the bottom of the screen (bottom ≈ 0.99) and
   stays fixed on screen (third-person camera), which is exactly how the first-person-hand filter
   recognises a "viewmodel", so its events would be discarded anyway.

### NPC detector v1.1 (2026-11-10): fixed **on this footage** (tuning disclosed)

Pose features were measured on every analysed frame (12 FPS) of all five real videos (these four
plus the YouTube Unity video), and two changes were made in `backend/src/gameqa/detectors/npc.py`:

1. **Arm angle measured shoulder→wrist, accepted range 25–110°** (was shoulder→elbow, 70–110°), so
   the bind pose is recognised whether it is a T-pose or an A-pose. Measured on frames that already
   pass "both elbows ≥ 150° and wrist span ≥ 2.2× shoulder width":

   | Footage | Frames passing | Smaller of the two arm angles |
   |---|---|---|
   | Stuttering Gameplay (A-pose, 0–6.3 s) | 79 | **27–37°** while posed |
   | Smooth Gameplay (normal walking / talking) | 25 | ≤ 5° |
   | Clipping Bug Test (normal) | 11 | ≤ 15° |
   | Collision Bug (incl. ragdoll) | 6 | ≤ 11° |
   | YouTube Unity video (first-person hand) | 0 | — |

   The 25° bound lies between the largest normal value (15°) and the smallest posed value (27°).
2. **Viewmodel filter skips full bodies:** a track that shows an upright full body (head above
   shoulders above hips) in at least half of its poses is a third-person character, never a
   first-person hand. The RDR2 character was upright in 88 of 88 poses.

Result with v1.1 (default settings, `npc_v1.1_*.json` here):

| Video | Detections | Review by eye |
|---|---|---|
| Stuttering Gameplay | **t_pose 0.00–6.33 s** (conf 0.49) | correct: the pose is held from the first frame and released between 6.33 and 6.6 s |
| Smooth Gameplay | none | correct (NPC and player walking and talking) |
| Clipping Bug Test | none | correct for NPC rules (no T-pose / sliding / ragdoll failure) |
| Collision Bug | none | the fall through the building is a geometry problem, not an NPC-pose failure; the ragdoll motion looks physically normal |
| YouTube Unity video | none | correct (no characters; hand still filtered) |

**Honest status:** the new bound was chosen on this footage, so these numbers show the fix works
here, not that it generalises. There is only **one** real bind-pose example. Validation needs new
footage recorded after this change (other games, other characters, NPCs in T-pose, idle NPCs with
arms out), and the result must be reported separately from these tuning videos.
