# Recorded experiment artifacts

These snapshots were imported from the original `Latest/runs/` workspace.
They preserve saved experiment artifacts; they are not new API or simulation runs.

| Directory | Source/model pairs | Coverage |
| --- | --- | --- |
| `roundtrip_97prms_7models/` | 679 | 97 inputs across seven models |
| `roundtrip_annulus_7models/` | 7 | Annulus input across seven models |
| `roundtrip_annulus_demo/` | 2 | Earlier annulus demo with two models |
| `roundtrip_demo/` | 4 | Earlier two-input/two-model demo |

Each snapshot contains the available source-to-prompt artifacts: reverse prompts,
regenerated PRMs, prompt logs, manifests, summaries, and (where available) repair
attempts, validation logs, and comprehensive metrics. Counts do not imply success;
inspect each summary and validation log for actual outcomes. Early demos have
different metadata coverage. Historical metric tables have not been recomputed
with the current code or corrected zero-PPS convention.

## Portable paths and provenance

`summary.json` uses paths relative to its run directory, pointing to the bundled
source corpus and run artifacts. The original summary is retained byte for byte
at `provenance/summary.original.json`. `provenance/import.json` records original
artifact SHA-256 checksums, import coverage, and excluded output sizes. Original
manifests, prompt/validation logs, and metric tables retain historical paths and
text, including references to earlier context and workspace layouts.

To calculate fresh configuration metrics, copy a snapshot to a new run directory
and evaluate that copy. The evaluator overwrites comprehensive metric files:

```bash
python -m latest.comprehensive_metrics.evaluate_pipe_run --run-dir <copied-run-directory>
```

When moving the copy, adjust its source-file paths to the bundled corpus. Use a
new `run_name` when requesting new API generation; the pipeline reuses existing
artifacts in a run directory. Historical absolute paths in original logs are
provenance records, not prerequisites for the portable configuration evaluator.

## Scope of the import

The snapshots include pipeline artifacts, including full saved prompt and
validation logs. Nested solver-output directories (VTU meshes, checkpoints,
expanded ASPECT parameters, and other runtime output) are not included. They
were mixed into shared pipeline output directories and are not a complete,
independently attributed set of per-pair simulation results. The large duplicate
`roundtrip_97prms_7models.zip` and source `Source.zip` were also omitted.
Use the separate `examples/annulus/` smoke example for compact expected solver
output. Full historical simulation fields are not supplied by this import.

The root CSVs (`run_status.csv`, `parsed_aspect_logs.csv`, and the two
`residue_and_runtime*.csv` tables) remain separate historical simulation-analysis
records; they do not cover the same number of rows as the generation snapshots.

The Git ignore rules exclude new experiment run directories. Imported snapshot
files are intentionally tracked; subsequent generated files remain ignored.
