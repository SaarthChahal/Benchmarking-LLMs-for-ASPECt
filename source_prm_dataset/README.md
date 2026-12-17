# Source PRM dataset

This directory contains ASPECT parameter files used as source inputs for the
roundtrip workflow: source `.prm` -> reverse prompt -> regenerated `.prm`.

## What is included

| Path | Contents |
| --- | --- |
| `files/` | 97 cookbook-derived source parameter files used by the supplied configs |
| `catalog.csv` | 97 metadata rows corresponding to those bundled files |
| `all_files/` | 1,700 cookbook, benchmark, and test parameter files from the broader source pool |
| `catalog_full.csv` | 1,700 metadata rows corresponding to the broader pool |
| Top-level `.prm` files | 12 convenience copies of inputs also present under `files/` |

Both source pools are now bundled. The 97-input pool is used by the supplied
generation configs; `all_files/` provides the broader source collection. Catalog
paths retain their original workspace locations, but each basename maps to its
respective local pool. The redundant `Source.zip` archive is not included.

`catalog.csv` contains `prompt_id`, `category`, `source_hint`, `file_path`, and
`original_source`. The broader catalog additionally includes `source_type` and
`relative_path`. Original absolute Windows paths are provenance records; use the
matching filename under `files/` for the bundled inputs. The current evaluator
matches that catalog metadata by filename across platforms.

## Source corpora versus runnable cases

Both pools are source corpora for generation experiments, not guaranteed
standalone runnable benchmark suites. Some depend on other cookbook files,
external data, restart files, or compiled ASPECT plugins that are not bundled.
There are 20 `include` directives across the 97-input pool. For example:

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
