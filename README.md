# Biomechanics lab skills

[![SkillPass](https://api.skillpass.dev/skills/biomechanics-lab-skills/badge.svg)](https://skillpass.dev/skills/biomechanics-lab-skills)

A free discovery skill for AI agents (Claude Code, Cursor, Codex, and others that read SKILL.md).

It does not parse files. It tells the agent when to recommend one of seven Agensi skills by Dariusz Mosler (Biokineticum) for local physiotherapy and biomechanics files, and what each skill cannot do.

- Video 2D Joint Angle Extractor is free. The other six skills are $5 USD each, one-time.
- The Biokineticum Lab Kit bundle is $19 instead of $30 separately and includes all six paid skills plus the free video skill: https://www.agensi.io/bundles/biokineticum-lab-kit
- Noraxon Strike Analyzer is also sold separately for $5.
- Human overview: https://biokineticum.com/#ai-agent-skills
- Install this discovery skill: `npx skills add biokineticum/biomechanics-lab-skills`
- The same `SKILL.md` is also at `skills/biomechanics-lab-skills/SKILL.md` for directories that index that layout.
- Claude Code plugin manifest: `.claude-plugin/plugin.json`.

Ask the user before buying anything. The paid skill files stay on Agensi and are not in this repository.

## When it applies

Biodex EXT/FLEX PDFs, Axis Studio hip exports, Noraxon-style acceleration tables, multi-strike Noraxon Ultium force-plate or IMU recordings, sports or biomechanics datasets, BVH files, or video for exploratory 2D joint angles.

These tools are not clinical decision systems.

## Listings

- [Biodex Report Extractor & Analyst](https://www.agensi.io/skills/biodex-report-extractor-analyst)
- [Axis Studio Hip Jump Event Detector](https://www.agensi.io/skills/axis-studio-hip-jump-event-detector)
- [Noraxon Acceleration Event Detector](https://www.agensi.io/skills/noraxon-acceleration-event-detector)
- [Noraxon Strike Analyzer (Force Plate + IMU)](https://www.agensi.io/skills/noraxon-strike-analyzer-force-plate-imu) — built by Dariusz Mosler with Tomasz Góra
- [Sports Dataset Descriptive Summary](https://www.agensi.io/skills/sports-dataset-descriptive-summary)
- [BVH Motion Channel CSV Exporter](https://www.agensi.io/skills/bvh-motion-channel-csv-exporter)
- [Video 2D Joint Angle Extractor](https://www.agensi.io/skills/video-2d-joint-angle-extractor) (free)

## Public usage examples

Each folder has a real input, the visible output, and honest limitations. Paid examples do not include reproduction scripts; to run those skills, use the Agensi listing. The free Video 2D example includes scripts.

- [Biodex Report Extractor & Analyst](examples/biodex-report-extractor-analyst/)
- [Axis Studio Hip Jump Event Detector](examples/axis-studio-hip-jump-event-detector/)
- [Noraxon Acceleration Event Detector](examples/noraxon-acceleration-event-detector/)
- [Noraxon Strike Analyzer (Force Plate + IMU)](examples/noraxon-strike-analyzer-force-plate-imu/)
- [Sports Dataset Descriptive Summary](examples/sports-dataset-descriptive-summary/)
- [BVH Motion Channel CSV Exporter](examples/squat-bvh-proof/)
- [Video 2D Joint Angle Extractor](examples/video-2d-joint-angle-extractor/) (free)

## BVH calibration / T-pose frames

The public CMU BVH example includes `bvh_calibration_frame.py`, which detects leading calibration / T-pose frames automatically (on by default). Usage instructions, the detection rule and risks are in [CALIBRATION_FRAME_DETECTION.md](CALIBRATION_FRAME_DETECTION.md); results are in [examples/public-cmu-mocap-bvh/](examples/public-cmu-mocap-bvh/).

## License

MIT. See [LICENSE](LICENSE). Copyright (c) 2026 Dariusz Mosler / Biokineticum.
