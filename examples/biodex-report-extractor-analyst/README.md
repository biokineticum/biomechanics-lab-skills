# Before / after: Biodex Report Extractor & Analyst

The matching Agensi skill is
**[Biodex Report Extractor & Analyst](https://www.agensi.io/skills/biodex-report-extractor-analyst)**
by Dariusz Mosler (Biokineticum). Price: **$5 USD, one-time**. The skill is written for **text-based** Biodex EXT/FLEX PDF reports. To run it on your own reports, buy or load the skill on Agensi.

This folder is a public usage example. The paid skill files are not in this repository.

## Part 1 — one Comprehensive Report (PDF → table)

### Before

`biodex_comprehensive_report.pdf` (3 pages): 60, then 180, then 300 deg/s. Assembled from real Biodex “Comprehensive Report” screenshots (knee extension/flexion, left and right).

The screenshots were cropped by the owner to remove identifying header fields. On the 180 deg/s page, leftover fragments (“Male” from a Gender line, and “Surgery/Injury D” from a Surgery/Injury Date line) were also painted out before the PDF was built. No person name, ID or date of birth is in the published file. Redacted page images are in `redacted_pages/`.

**This PDF is images only** (no text layer). A native text-based Biodex PDF is what the skill is written for. Values in this example were checked against the page images. Occasional OCR slips on small colour-printed deficits are listed in `output/ocr_mismatches.csv`; the published table uses the image-checked figures.

### After

| File | What it is |
| --- | --- |
| `output/comprehensive_report_extracted.csv` | Verified measurements from the three pages. |
| `output/comprehensive_report_short.md` | Short readable report. |

Key peak-torque figures (matching the pages):

| Speed | Extension L / R (N·m) | Deficit | Flexion L / R (N·m) | Deficit |
| --- | --- | --- | --- | --- | --- |
| 60 deg/s | 366.7 / 325.5 | 11.2 % | 147.5 / 145.5 | 1.4 % |
| 180 deg/s | 229.7 / 217.7 | 5.2 % | 127.0 / 123.1 | 3.1 % |
| 300 deg/s | 165.4 / 180.1 | 8.1 % | 91.9 / 92.2 | 0.3 % |

Also extracted: average peak torque, PT/BW, work, work fatigue, average power, ROM, and AGON/ANTAG (40.2 / 44.7 % at 60 deg/s; 55.3 / 56.5 % at 180; 55.6 / 51.2 % at 300). Reps: 5 per side at 60 and 180 deg/s, 15 at 300.

## Part 2 — eight-subject table (analysis)

`input_biodex_extracted_table.csv` is a separate, already-extracted table: 8 anonymous subjects (`Zawodnik` 1–8; no names, birth dates or IDs), EXT/FLEX at 60/180/300 °/s, left and right. Grouped peak torque at 60 °/s extension: L 309.5±42.4, R 275.6±52.4 N·m (n=8). See `output/peak_torque_grouped.csv`, `peak_torque_by_speed.png`, and `output/lr_deficit_check.csv`. In 2 of 48 pairs the printed deficit differs from a recomputation from peak torque; the skill uses the printed value when it is present.

## Limitations

- Not a clinical decision system. The printed 1–10 / 11–20 / >20 % deficit legend is not applied as a diagnosis.
- Screenshot or scanned PDFs are a poorer fit than a native text-based Biodex export.
- Other Biodex layouts are unsupported.
