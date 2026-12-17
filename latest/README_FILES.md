# File guide

See [README.md](README.md) for current setup and commands.

| Path | Purpose |
| --- | --- |
| `Pipe.py` | OpenRouter reverse, generation, validation, and repair loop |
| `config*.json` | One-file and multi-model settings; paths relative to this folder |
| `llms.txt`, `syntax-guide.md`, `structure-guide.md` | Retrieval entry points |
| `tasks/` | Generation, reverse, and repair guidance |
| `docs/` | ASPECT syntax, feature, and validation notes |
| `examples/` | Retrieval indexes; runnable example is at `../examples/annulus/` |
| `comprehensive_metrics/` | Self-contained parser, concept and PPS scoring, run evaluators |
| `run_aspect_validation.ps1` | Execute all PRMs in an explicitly supplied directory |
| `run_selected_aspect.ps1`, `run_aspect_comparison_*.ps1` | Historical batch selections |
| `*missing*outputs*.ps1` | Archival batch recovery; explicit `-BatchRoot` required |
| `new_metrics.md` | Reduced metrics and formulas |
| `metric-explainer.md`, `exp.md`, `LLM blog post.md` | Historical study notes |
| `research_poster.*`, `generate_research_poster_png.py` | Poster artifacts and optional renderer |

The dataset and run outputs live at repository-root `source_prm_dataset/` and
`runs/`. A local key file can be placed at `latest/key.txt`, or use
`OPENROUTER_API_KEY`. Credentials and Python bytecode are excluded from Git.
