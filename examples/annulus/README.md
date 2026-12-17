# Annulus roundtrip example

A small example of a source ASPECT parameter file and its LLM-regenerated
counterpart, with reference output that can be reproduced without an API key.

| File | Purpose |
| --- | --- |
| `source.prm` | Original ASPECT 2D annulus cookbook input, copied without edits |
| `regenerated.prm` | Saved Qwen (`qwen/qwen3-32b`) regeneration, copied without edits |
| `reverse_prompt.txt` | Saved natural-language prompt used for regeneration |
| `smoke-source.prm`, `smoke-regenerated.prm` | Include the respective input, change output directory, and stop at timestep zero |
| `expected/source/`, `expected/regenerated/` | Recorded ASPECT logs and statistics from the smoke runs |
| `expected/environment.json` | Reference build, Docker image digest, and run results |
| `provenance.json` | Artifact origins and SHA-256 checksums |
| `config.json` | Optional configuration for a fresh API generation run |

The model uses a 2D spherical shell, Boussinesq formulation, simple material,
radial gravity, fixed inner/outer temperatures, and tangential velocity boundaries.
The regenerated file differs from the source, including omission of the explicit
`Use conduction timestep = true` setting. These are real roundtrip artifacts,
not a claim of identical physics or full-run equivalence.

## Run the supplied inputs

Install Docker and make sure it is running. From the repository root on
**Windows/PowerShell with WSL**, run:

```powershell
Set-Location examples/annulus
$exampleMount = (wsl wslpath -a $PWD.Path).Trim() + ':/workspace'
$aspectImage = 'geodynamics/aspect@sha256:13194b45ca7b9d8d980380e76fce590ea0ed94ee9c2effb76664799dd464b649'
wsl docker run --rm -v $exampleMount -w /workspace $aspectImage aspect smoke-source.prm
wsl docker run --rm -v $exampleMount -w /workspace $aspectImage aspect smoke-regenerated.prm
```

On **Linux with Docker**, from the repository root:

```bash
cd examples/annulus
aspect_image=geodynamics/aspect@sha256:13194b45ca7b9d8d980380e76fce590ea0ed94ee9c2effb76664799dd464b649
docker run --rm -v "$PWD:/workspace" -w /workspace "$aspect_image" aspect smoke-source.prm
docker run --rm -v "$PWD:/workspace" -w /workspace "$aspect_image" aspect smoke-regenerated.prm
```

The first use may download the Docker image. Outputs are written separately to
`actual/source/` and `actual/regenerated/`. Both commands must exit with code 0.
Each run solves the initial state only; the original inputs specify end step
100. To run those full simulations, invoke `aspect source.prm` or
`aspect regenerated.prm` separately, archiving the shared `output/` directory
between runs. Those full simulations can take substantially longer.

## Expected output and comparison

Compare each `actual/<case>/statistics` with its corresponding
`expected/<case>/statistics`. The headers explain the column meanings. The
reference has one data row (step 0, time 0), 3,072 active mesh cells, and 41,280
total degrees of freedom. Both cases have initial RMS velocity approximately
`4.04e-4 m/year` and maximum velocity approximately `6.79e-4 m/year`.

For a numerical smoke check, compare the RMS and maximum velocity columns with
relative tolerance `1e-3` (0.1%). This is a suggested reproduction tolerance,
not a paper acceptance threshold. See `expected/environment.json` for the
recorded values and run status. Timing, memory, solver iteration counts, and
log ordering may vary; do not require byte-identical logs or visualization files.
ASPECT also writes visualization and expanded parameter files under `actual/`;
only compact logs and statistics are committed as expected output.

## Provenance and optional regeneration

The source is also present at
`../../source_prm_dataset/files/2d_annulus_visualization__2d_annulus_example.prm`.
The regenerated file and reverse prompt came from the original `Latest`
workspace's `runs/roundtrip_annulus_demo/` artifacts. Historical validation
timed out; the expected output here comes from fresh, explicitly shortened
smoke runs. Original inputs and the reverse prompt are preserved byte for byte.

To request a new LLM generation, follow the root README and run
`python latest/Pipe.py --config examples/annulus/config.json` from the repository
root. That optional workflow requires an OpenRouter API key and Windows/WSL;
its full-run validation and generated text need not reproduce the smoke output.
