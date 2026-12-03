# Before / after: Noraxon Acceleration Event Detector

The matching Agensi skill is
**[Noraxon Acceleration Event Detector](https://www.agensi.io/skills/noraxon-acceleration-event-detector)**
by Dariusz Mosler (Biokineticum). Price: **$5 USD, one-time**. To run it on your own Noraxon-style recordings, buy or load the skill on Agensi.

This folder is a public usage example: a real input file and the visible result. The paid skill files are not in this repository.

## Before

`noraxon_39_strikes.csv` — a real Noraxon Ultium export of a martial-arts punching trial of **39 strikes**, recorded 23 October 2024 (11–12 MB).

- 1,000 Hz (written in the file header and confirmed from the time column)
- Duration 0.000–57.518 s, 57,519 samples
- Time column `Time,s`; fist IMU axes `Ultium EMG.piesc X/Y/Z,mG` (milli-g)
- The file also has forearm and upper-arm IMUs and two force plates, which the skill does not use
- Privacy: session name “39 strikes” and the recording date only; no person names, IDs, birth dates or emails

## After

| File | What it is |
| --- | --- |
| `output/acceleration_events.csv` | 39 candidate resultant-acceleration peaks (time and magnitude). |
| `output/resultant_acceleration_peaks.png` | Full trial plus a zoom around the tallest peak. |
| `output/event_magnitudes.png` | One stem per event. |

**39 strikes were performed, and all 39 were detected**, between 5.386 s and 49.403 s. Peak resultant acceleration (including gravity): min 176.1, median 296.9, max 441.9 m/s² (the maximum is at 10.486 s). Typical spacing is about 1.0–1.2 s.

## Limitations

- Resultant acceleration is not velocity, impact force, effective mass, or punch speed.
- Gravity is included (no orientation correction). At these peak magnitudes that bias is small.
- This is not a clinical measurement, and not a clinical decision system.
