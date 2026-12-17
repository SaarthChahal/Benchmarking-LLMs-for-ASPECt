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
| `source_prm_dataset/` | Source ASPECT inputs and provenance catalogs |
| `examples/annulus/` | Small runnable example and recorded expected output |
| `runs/` | Recorded run status, runtime, and residual comparison tables |
| `sent/Sent.zip` | Archived VTU comparison tools and analysis results |

The [context-bundle README](latest/README.md) describes the retrieval material;
it is also used as model context.

## Generate a new file (optional)

The generation pipeline uses Python 3.10+ and the standard library. Its ASPECT
validation command currently targets **Windows with WSL and Docker available
inside WSL**. The supplied smoke example also works with native Docker on Linux.

1. Put your OpenRouter API key in a local `latest/key.txt` file (ignored by Git).
2. From the repository root, run:

   ```powershell
   python latest/Pipe.py --config examples/annulus/config.json
   ```

3. Inspect `runs/journal_annulus/`: reverse prompts, regenerated parameter files,
   attempt files, validation logs, and `summary.json`.

This example config resolves source and output paths relative to `latest/Pipe.py`
and matches this repository layout. The older `latest/config*.json` files assume
a dataset inside `latest/`; adjust those paths before using them here.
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

The historical comprehensive evaluator under `latest/comprehensive_metrics/`
imports `novel` and `prm_parser` from a separate `aspect_eval/` directory that is
not included in this repository. It is not needed for the runnable example;
the complete metrics workflow requires those original dependencies. Historical
catalogs and helper scripts also contain machine-specific paths.

ASPECT references: [user documentation](https://aspect-documentation.readthedocs.io/en/stable/user/index.html)
and [upstream source](https://github.com/geodynamics/aspect). The source example
comes from ASPECT's `cookbooks/2d_annulus_visualization/2d_annulus_example.prm`.
Retain upstream notices and consult ASPECT's license for upstream material.
