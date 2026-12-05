# Before / after: Noraxon Strike Analyzer (Force Plate + IMU)

The matching Agensi skill is
**[Noraxon Strike Analyzer (Force Plate + IMU)](https://www.agensi.io/skills/noraxon-strike-analyzer-force-plate-imu)**
by Dariusz Mosler (Biokineticum), built by Dariusz Mosler with Tomasz Góra. Price: **$5 USD, one-time**. It is also in the Biokineticum Lab Kit bundle ($19 instead of $30 separately). To run it on your own Noraxon Ultium recordings, buy or load the skill on Agensi.

This folder is a public usage example: a real input file (shared with the acceleration-detector example) and the visible result. The paid skill files are not in this repository, and this example does not include reproduction scripts.

## Before

The input is the same recording as in
[`../noraxon-acceleration-event-detector/noraxon_39_strikes.csv`](../noraxon-acceleration-event-detector/noraxon_39_strikes.csv)
— a real Noraxon Ultium export of a martial-arts punching trial of **39 strikes**, recorded 23 October 2024 (11–12 MB).

- 1,000 Hz (written in the file header and confirmed from the time column)
- Duration 0.000–57.518 s, 57,519 samples
- Time column `Time,s`; force plates and fist, forearm and upper-arm IMUs
- Privacy: session name “39 strikes” and the recording date only; no person names, IDs, birth dates or emails

## After

When the peak count was set to 39, the force-plate and fist-IMU modules each found **39 of 39 strikes**.

| File | What it is |
| --- | --- |
| `output/extract_force_peaks.png` | Force-plate resultant force over the trial, with the 39 detected peaks and contact-time markers. |
| `output/extract_filter_check_force.png` | Raw versus filtered force, for checking whether filtering clipped peaks. |
| `output/extract_peaks_summary.csv` | One row per strike: peak time, peak resultant force, contact time, and related fields. |
| `output/velocity_summary.csv` | Integrated velocity and force at each event, including velocity at the force peak. |
| `output/noraxon_39_strikes_event_1_velocity.png` | One sliced strike (event 1): force, acceleration and integrated velocity. |
| `output/air_events_summary.csv` | Fist-IMU events: peak resultant acceleration and related fields for the same 39 strikes. |
| `output/air_accel_peaks.png` | Fist IMU resultant acceleration over the trial, with the 39 detected peaks. |

The skill can also write per-event workbooks; those files are not included here.

On this trial: peak resultant force 497.7–875.4 N (median 722.9 N), contact time 0.084–0.205 s (median 0.110 s), fist velocity at max force 3.50–5.77 m/s, fist IMU peak resultant acceleration 176.1–441.9 m/s².

## Limitations

- Exploratory and educational, not clinical diagnostics. This is not a clinical decision system. It does not give injury-risk thresholds, diagnoses or normative values.
- Velocity comes from integrating acceleration, starting from zero at the beginning of each event window. The IMUs include gravity and no orientation correction is applied, so the integrated velocity can drift (in the event-1 plot it keeps rising after the strike). Treat it as an exploratory estimate, not a validated punch or kick speed.
- Contact time depends on the contact threshold and on filtering.
- Results depend on sensor placement, which IMU is used, units and any filtering already applied in Noraxon.
- Force peaks and IMU acceleration peaks of the same strike are not simultaneous. In this file the fist acceleration peak came after the force peak, so acceleration at the force peak is much lower than the IMU peak itself.
- The default peak count is 5; raise it for longer sessions such as this 39-strike trial.
- Filtering can clip peaks. Always look at the raw-versus-filtered plot before reporting filtered values.
