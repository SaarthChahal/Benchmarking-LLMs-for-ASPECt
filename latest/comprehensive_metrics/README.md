# Comprehensive metrics

The current `Pipe.py` evaluator is self-contained and uses Python 3.10+ with no
third-party Python dependencies. Run from the repository root:

```bash
python -m latest.comprehensive_metrics.evaluate_pipe_run --run-dir runs/<run_name>
```

Direct script invocation also works:

```bash
python latest/comprehensive_metrics/evaluate_pipe_run.py --run-dir runs/<run_name>
```

The run must contain `summary.json`, a list of rows with `source_file`,
`reverse_prompt_file`, `regenerated_prm_file`, and optionally `model`,
`parse_valid`, and `attempts_used`. Artifact paths may be absolute (as written
by the current pipeline), or relative to the run directory. After moving a run
between machines, update absolute artifact paths or convert them to relative
paths. Catalog metadata comes from root `source_prm_dataset/catalog*.csv`;
historical Windows paths are matched by filename across platforms.

Outputs are `comprehensive_summary.json`, `comprehensive_summary.csv`, and
`comprehensive_aggregate.json` in the run directory. The headline values are:

| Metric | Meaning |
| --- | --- |
| `param_omission` | Fraction of baseline parameter keys absent from regeneration |
| `hallucination` | Fraction of regenerated parameter keys absent from baseline |
| `structural_retention` | Mean of section-set and parameter-key Jaccard similarity |
| `category_alignment_loss` | Fraction of expected category concepts not detected |
| `physics_retention` | Ratio of smaller to larger absolute heuristic PPS score |
| `pps_delta` | Regenerated PPS minus baseline PPS |

See [new_metrics.md](../new_metrics.md) for formulas. The current headline
summary does not score reverse-prompt fidelity, although utility functions
remain available in `metrics.py`. It compares structure using parameter keys,
not equality of all numerical parameter values. PPS and category concept rules
are heuristics; they do not prove physical validity or simulation equivalence.

`prm_parser.py` and `novel.py` are the original local study implementations
previously imported from the sibling `aspect_eval/` project. The PPS formulas
are retained; only import wiring is changed. The parser is permissive and
does not expand `include` directives; evaluate complete input files, not the
smoke wrappers. Use ASPECT execution to establish actual validity. The legacy
`parse_valid` value is copied from the run summary, not inferred by this parser.

`evaluate_run.py` and `run_evaluate.py` support the older **CSV summary** format,
not the JSON summary written by `Pipe.py`. `run_evaluate.py` additionally needs
an ASPECT executable or wrapper via `--aspect-executable` (or
`ASPECT_EXECUTABLE`). Historical catalogs contain absolute paths: adjust artifact
paths before using moved legacy runs. These tools do not execute automatically
as part of `Pipe.py`.

The statistics reader now uses ASPECT's numbered comment headers and retains
the initial data row even when its final column is a visualization filename.
This corrects older behavior that could mistake that row for a header. Existing
historical result tables are preserved and have not been recomputed.

Tests: `python -m unittest discover -s tests -v` from repository root.
