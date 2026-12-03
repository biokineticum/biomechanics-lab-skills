# Before / after: Axis Studio Hip Jump Event Detector

The matching Agensi skill is
**[Axis Studio Hip Jump Event Detector](https://www.agensi.io/skills/axis-studio-hip-jump-event-detector)**
by Dariusz Mosler (Biokineticum). Price: **$5 USD, one-time**. To run it on your own Axis Studio exports, buy or load the skill on Agensi.

This folder is a public usage example: a real input file and the visible result. The paid skill files are not in this repository.

## Before

`jump_chr01.xlsx` — a real Noitom Perception Neuron / Axis Studio Excel export (1,110 frames × 1,240 columns). Anonymous motion data. The file itself does not store a sampling rate; Dariusz Mosler confirmed the recording is **60 Hz**, so the trial lasts 18.5 s.

The export has `Frame-No` and `Hips-Joint-Posi-y` (metres) in the header row expected by the skill.

## After

| File | What it is |
| --- | --- |
| `output/jump_events.csv` | Candidate jump-like hip-rise events. |
| `output/hip_height_events.png` | Hip height over the trial, with the three events marked. |

Three events were detected: hip rise **19.0, 18.9 and 20.1 cm** above a standing baseline of 0.953 m, each lasting 0.37–0.38 s, with peaks at 7.33, 9.17 and 10.92 s. Each is preceded by a crouch to about 0.83 m.

## Limitations

- This is hip rise relative to a baseline, not a validated centre-of-mass jump height or flight time.
- Incomplete events at the end of a recording are omitted.
- Noitom / Perception Neuron is usable for education, not for clinical diagnostics.
- The result was not compared with a force plate.
- This is not a clinical decision system.
