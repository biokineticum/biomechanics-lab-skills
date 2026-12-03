# Biodex Comprehensive Report — extracted values (verified against page images)

Source: `biodex_comprehensive_report.pdf` (3 pages, 60 / 180 / 300 deg/s), assembled from screenshots.
The PDF has no text layer, so values were obtained with Tesseract OCR and then checked against the images.
The CSV in this folder is the **verified** table (OCR misreads were corrected; see `ocr_mismatches.csv`).
This is not a clinical interpretation. Printed deficit colours and the 1–10 / 11–20 / >20 % legend were not applied as injury-risk thresholds.

## Peak torque, deficit, work, power, ROM, AGON/ANTAG

| Speed | Movement | Side | Peak torque (N·m) | PT/BW (%) | Deficit (%) | Total work (J) | Work fatigue (%) | Avg. power (W) | ROM (deg) | AGON/ANTAG (%) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 60 | Extension | Left | 366.7 | 394.4 | 11.2 | 1775.7 | 2.2 | 286.9 | 85.1 | 40.2 |
| 60 | Extension | Right | 325.5 | 350.0 |  | 1586.5 | 3.6 | 246.7 | 82.2 | 44.7 |
| 60 | Flexion | Left | 147.5 | 158.6 | 1.4 | 747.6 | 20.7 | 125.9 |  |  |
| 60 | Flexion | Right | 145.5 | 156.4 |  | 752.3 | 22.0 | 112.1 |  |  |
| 180 | Extension | Left | 229.7 | 247.0 | 5.2 | 1032.9 | 31.1 | 434.0 | 86.8 | 55.3 |
| 180 | Extension | Right | 217.7 | 234.1 |  | 944.6 | 33.1 | 458.6 | 78.1 | 56.5 |
| 180 | Flexion | Left | 127.0 | 136.6 | 3.1 | 496.1 | 43.9 | 200.0 |  |  |
| 180 | Flexion | Right | 123.1 | 132.4 |  | 484.7 | 40.2 | 218.3 |  |  |
| 300 | Extension | Left | 165.4 | 177.9 | 8.1 | 1721.6 | 49.4 | 336.9 | 89.7 | 55.6 |
| 300 | Extension | Right | 180.1 | 193.6 |  | 1845.3 | 47.5 | 382.0 | 88.6 | 51.2 |
| 300 | Flexion | Left | 91.9 | 98.8 | 0.3 | 867.8 | 49.0 | 146.6 |  |  |
| 300 | Flexion | Right | 92.2 | 99.1 |  | 781.7 | 52.6 | 172.6 |  |  |

## OCR accuracy

Numeric fields checked against the images: 288. OCR mismatches: 7.
Typical OCR error: a dropped decimal on a small coloured deficit or ratio (e.g. 1.4 → 14, 44.7 → 447, 4.5 → 45).
All 7 mismatches: 60°/s flexion PT deficit 14 vs 1.4; 60°/s AGON/ANTAG right 447 vs 44.7; 180°/s max-rep work deficits 45 vs 4.5 and 14 vs 1.4; 180°/s avg. power ext. deficit 54 vs 5.4; 300°/s torque-at-0.18 ext. deficit 24 vs 2.4; 300°/s max-rep work flex. deficit 29 vs 2.9.
The key peak-torque figures (60°/s ext. 366.7 / 325.5, deficit 11.2; 180°/s 229.7 / 217.7, 5.2; 300°/s 165.4 / 180.1, 8.1) were read correctly.
The verified CSV uses the image-checked values, not the raw OCR tokens.
