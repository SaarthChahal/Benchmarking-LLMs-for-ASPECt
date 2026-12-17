# Benchmarking LLMs for ASPECT

Code and data for benchmarking large language models on ASPECT geodynamics
parameter files. The workflow is:

**source `.prm` -> reverse-engineered prompt -> regenerated `.prm` -> ASPECT validation and repair**

## Small reproducible example

Start with **[examples/annulus](examples/annulus/README.md)**. It includes an
original source parameter file, a Qwen-regenerated file, the saved reverse
prompt, and expected ASPECT output for both inputs. No API key is needed to run
the supplied files. The example README gives Docker commands and reference values.

## Repository layout

| Path | Contents |
| --- | --- |
| `latest/Pipe.py` | OpenRouter roundtrip generation, ASPECT validation, and repair loop |
| `latest/` | Retrieval context, task prompts, configuration, and evaluation code |
| `source_prm_dataset/` | 97-input and 1,700-input source pools, with provenance catalogs |
| `examples/annulus/` | Small runnable example and recorded expected output |
| `runs/` | Four recorded pipeline snapshots (692 source/model pairs), plus simulation-analysis tables |
| `sent/Sent.zip` | Archived VTU comparison tools and analysis results |

See [recorded run coverage and exclusions](runs/README.md) for the imported
prompts, regenerated inputs, logs, metrics, and original provenance.

The [context-bundle README](latest/README.md) describes the retrieval material;
it is also used as model context.

## Generate a new file (optional)

The generation pipeline uses Python 3.10+ and the standard library. Its ASPECT
validation uses WSL Docker on Windows and native Docker on Linux/macOS by
default. See [latest/README.md](latest/README.md) for backend selection.

1. Set `OPENROUTER_API_KEY`, or put your key in local `latest/key.txt` (ignored by Git).
2. From the repository root, run:

   ```powershell
   python latest/Pipe.py --config examples/annulus/config.json
   ```

3. Inspect `runs/journal_annulus/`: reverse prompts, regenerated parameter files,
   attempt files, validation logs, and `summary.json`.

All bundled configs resolve source and output paths relative to `latest/Pipe.py`
and match this repository layout. Check setup without an API key or paid calls:

```bash
python latest/Pipe.py --config examples/annulus/config.json --check-config
```

Generation receives the reverse prompt **and the original source file** as
reference. This is source-assisted regeneration.
Generation makes paid API requests. New LLM responses can differ from the saved
example. The pipeline validates the full generated simulation, which can exceed
the configured timeout; check validation logs rather than treating a timeout as
a syntax failure. Reruns reuse existing run artifacts; choose a new `run_name`
in the config for an independent run.

## Scope and limitations

The example checks that ASPECT can initialize and solve timestep zero. It does
not establish full-run convergence or physical equivalence between an original
and an LLM-generated model. Runtime and floating-point results depend on the
ASPECT build and hardware.

The comprehensive evaluator is self-contained; see its
[README](latest/comprehensive_metrics/README.md) for commands and input formats.
Historical catalogs and saved run summaries contain original machine paths;
update absolute artifact paths when moving old runs. Heuristic metrics do not
replace ASPECT execution or physical validation.

ASPECT references: [user documentation](https://aspect-documentation.readthedocs.io/en/stable/user/index.html)
and [upstream source](https://github.com/geodynamics/aspect). The source example
comes from ASPECT's `cookbooks/2d_annulus_visualization/2d_annulus_example.prm`.
Retain upstream notices and consult ASPECT's license for upstream material.
