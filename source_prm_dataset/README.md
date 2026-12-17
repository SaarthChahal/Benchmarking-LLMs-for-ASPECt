# Source PRM dataset

This directory contains ASPECT parameter files used as source inputs for the
roundtrip workflow: source `.prm` -> reverse prompt -> regenerated `.prm`.

## What is included

| Path | Contents |
| --- | --- |
| `files/` | 97 cookbook-derived source parameter files used by the supplied configs |
| `catalog.csv` | 97 metadata rows corresponding to those bundled files |
| `catalog_full.csv` | Historical metadata for a broader 1,700-input source pool; the full pool is not bundled |
| Top-level `.prm` files | 12 convenience copies of inputs also present under `files/` |

There is no `all_files/` directory in this repository. References to it in
`catalog_full.csv` describe the original study workspace, not available local
inputs. The broader catalog is retained as historical metadata.

`catalog.csv` contains `prompt_id`, `category`, `source_hint`, `file_path`, and
`original_source`. The broader catalog additionally includes `source_type` and
`relative_path`. Original absolute Windows paths are provenance records; use the
matching filename under `files/` for the bundled inputs. The current evaluator
matches that catalog metadata by filename across platforms.

## Source corpus versus runnable cases

The 97 files are a source corpus for generation experiments, not a guaranteed
standalone runnable benchmark suite. Some depend on other cookbook files,
external data, restart files, or compiled ASPECT plugins that are not bundled.
There are 20 `include` directives across the corpus. For example:

- `inclusions__ellipse_pure_shear.prm` includes `ellipse_ref.prm`; the copied
  reference has the flattened name `inclusions__ellipse_ref.prm`.
- `future__mantle_setup_restart.prm` includes `./mantle_setup_start.prm` and
  requires the associated restart setup.
- `vankeken_subduction__vankeken_corner_flow.prm` loads
  `./plugin/libvankeken_subduction.so`, which is not included here.
- Other files use `$ASPECT_SOURCE_DIR` to locate upstream cookbook inputs/data.

Before running a dependent case, obtain its supporting files/plugins from a
matching ASPECT source tree and preserve or reconstruct the expected directory
layout. The configuration metric parser does not expand `include` directives;
use complete inputs when interpreting structural or physics scores. Selecting
a file successfully with `--check-config` verifies input/context paths, not its
ASPECT dependencies, compatibility, or convergence.

For the supplied execution example, use
[examples/annulus](../examples/annulus/README.md). It includes original and
regenerated inputs plus recorded timestep-zero output from the pinned ASPECT
image. This verifies initialization and the initial solve, not full-run
convergence or physical equivalence.

The inputs originate from the [ASPECT source repository](https://github.com/geodynamics/aspect).
Preserve upstream notices when redistributing source examples.
