# Before / after: Sports Dataset Descriptive Summary

The matching Agensi skill is
**[Sports Dataset Descriptive Summary](https://www.agensi.io/skills/sports-dataset-descriptive-summary)**
by Dariusz Mosler (Biokineticum). Price: **$5 USD, one-time**. To run it on your own sports or biomechanics tables, buy or load the skill on Agensi.

This folder is a public usage example. The paid skill files are not in this repository.

An honest limitation of the listing: the skill relies on an LLM (often a local one) to choose columns and write the narrative. This example shows the **numeric** descriptive summary only.

## Before

`input_biodex_extracted_table.csv` — a real already-extracted Biodex table (96 rows: 8 anonymous subjects × EXT/FLEX × 60/180/300 °/s × left/right). The identifier column `Zawodnik` is numbered 1–8 and was **not** selected as a measurement. No names, birth dates or IDs are in the file.

## After

`output/descriptive_summary_60dps_extension.csv` — descriptive statistics (count, missing, mean, median, sample SD, min, max) for named numeric columns, here the 60 °/s extension subset (16 rows: 8 subjects × left/right). Example: peak torque mean 292.5, median 296.2, sample SD 49.3 N·m, range 194.3–369.5; zero missing values.

## Limitations

- Descriptive statistics only. No group comparisons, inferential tests, or diagnoses.
- Left and right rows of one subject are pooled in this subset, so the rows are not independent.
- This is not a clinical decision system.
