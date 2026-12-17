# ASPECT LLM pipeline and context bundle

This folder contains the roundtrip generation pipeline and its local retrieval
context: source `.prm` -> reverse prompt -> regenerated `.prm` -> ASPECT execution
and repair. For the supplied runnable example, see
[examples/annulus](../examples/annulus/README.md).

## Setup and offline check

Use Python 3.10 or later. The pipeline and configuration metrics use only the
Python standard library. Run commands from the repository root:

```bash
python latest/Pipe.py --config latest/config.one_file_annulus.json --check-config
python -m unittest discover -s tests -v
```

The check resolves source/context paths without reading a key, calling an API,
running Docker, or writing run output. All paths inside a config, except the
config filename itself, are relative to `latest/Pipe.py`. The bundled configs
use `../source_prm_dataset/files` and write to `../runs`.

## Generate and validate

Provide an OpenRouter API key through `OPENROUTER_API_KEY`, or a local
`latest/key.txt`. The environment variable takes precedence. Both are local
credentials; do not commit keys. Then run:

```bash
python latest/Pipe.py --config latest/config.one_file_annulus.json
```

This performs paid API calls. Docker must be running. `validation_backend` is
`auto` by default: Windows uses `wsl docker`, Linux/macOS use native `docker`.
Set it to `docker` for native Docker on Windows, or `wsl` explicitly on Windows.
Bundled configs pin the ASPECT image tested with the example: ASPECT 3.1.0-pre,
commit `b69d0a4be`, DEBUG build. Changing the image may change accepted parameters.

The generator receives **both the reverse prompt and the original source file**
as reference, plus the configured context. This is source-assisted regeneration,
not generation from a natural-language description alone. The context is exactly
the configured `context_include_paths`; unrelated files are not added to it.

`config.one_file_annulus.json` runs one source/two models;
`config.one_file_seven_models.json` runs one source/seven models;
`config.97_files_7models.json` selects up to 97 sources/seven models.
`config.json` is the default one-source config. Check every config before a paid
run. Model availability is determined by the API provider.

Run artifacts live in `runs/<run_name>/`: `run_manifest.json`, `reverse_prompts/`,
`regenerated_prms/`, `attempt_prms/`, `logs/`, `validation_logs/`, and `summary.json`.
Runs reuse existing artifacts; change `run_name` for an independent experiment.
The legacy `parse_valid` field means the complete ASPECT command exited zero,
not just that syntax parsed. A timeout is unsuccessful execution and does not
prove a syntax error. The repair loop may use that feedback; inspect the logs.
The full annulus simulation can exceed the default 180-second validation limit.

## Evaluate a generated run

```bash
python -m latest.comprehensive_metrics.evaluate_pipe_run --run-dir runs/roundtrip_annulus_demo
```

Run this after generating that run. The evaluator writes
`comprehensive_summary.json`, `.csv`, and `comprehensive_aggregate.json` inside it.
The parser and physics plausibility scorer are bundled; no sibling project is
required. See the [metrics README](comprehensive_metrics/README.md) for formulas,
input formats, limitations, and legacy CSV-summary tools.

## Context and auxiliary tools

`llms.txt` indexes syntax/structure guides, `tasks/`, `docs/`, and retrieval
indexes under `latest/examples/`. Runnable artifacts are under the separate
root `examples/` directory. Only explicit context paths enter supplied runs.

`run_aspect_validation.ps1 -PrmDirectory <directory>` executes each `.prm` in a
directory through WSL Docker; `-Backend docker` selects native Docker. Inputs
control output directories, so separate simulations to avoid overwriting output.
The `run_selected_aspect.ps1` and `run_aspect_comparison_*.ps1` scripts reproduce
historical selections and expect the matching regenerated files in `runs/`.
The remaining-output and repair scripts require an explicit `-BatchRoot`.
The repair script applies case-specific edits, including replacing one input;
it is an archival recovery tool, not part of LLM generation or evaluation.

Poster generation is optional: install `latest/requirements-poster.txt`, provide
Chrome/Chromium, and run `python latest/generate_research_poster_png.py`.
It overwrites `latest/research_poster.png`. Poster/blog/experiment notes are
historical material and are not added to explicitly configured model context.

Upstream: [ASPECT user documentation](https://aspect-documentation.readthedocs.io/en/stable/user/index.html)
and [ASPECT source](https://github.com/geodynamics/aspect).
