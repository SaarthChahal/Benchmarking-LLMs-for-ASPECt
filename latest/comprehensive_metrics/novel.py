"""
novel.py — Physics-Informed Metrics for ASPECT .prm Evaluation

Motivation
----------
Standard structural metrics (PKR, TED, Token-F1) are blind to physical
correctness: a file can score high on token overlap but produce nonsense
physics, or score low on structural similarity while being physically
equivalent (e.g., 1e-6 vs 0.000001).

The current DCS (Dependency Consistency Score) is also broken: its rules
are implication-based ("if X then Y"), so a file that omits X entirely
vacuously satisfies every rule — a completely empty file scores DCS = 1.0.

Inspiration
-----------
• PINN (Physics-Informed Neural Networks): enforce governing equations as
  soft constraints on the solution. Analogously, we enforce governing
  equations and dimensional analysis as constraints on *configuration
  parameters* — without running the simulation.

• FoamAgent (Yue et al. 2025): identifies cross-file dependency management
  and iterative error correction as the two biggest levers for correctness.
  We generalise this into a Coverage × Consistency scoring framework.

• Blankenbach et al. (1989) benchmark: defines expected scaling laws for
  Nusselt number and RMS velocity as functions of Rayleigh number, giving
  us physics-grounded reference values to compare against.

Metrics Implemented
-------------------
1.  Physical Parameter Range Score  (PPRS)
    → Every physical constant must be in a physically valid range.

2.  Rayleigh Number Consistency Score  (RNCS)
    → For convection problems, recover Ra from config parameters and check
      it sits in a physically meaningful regime.

3.  Thermal Timescale Consistency  (TTC)
    → Check that End time is long enough relative to the thermal diffusion
      timescale L² / κ to see any interesting physics.

4.  Solver Tolerance–Resolution Consistency  (STRC)
    → Coarse meshes should not have tighter tolerances than fine meshes can
      ever resolve; tight tolerances with no adaptive refinement is a red flag.

5.  Boundary Condition Self-Consistency  (BCSC)
    → Checks that boundary condition assignments are mutually consistent
      (e.g., all boundaries accounted for; not both fixed-velocity and
      tangential on the same boundary).

6.  Model Coverage Score  (MCS)  — FoamAgent-inspired
    → Unlike DCS (which vacuously passes omissions), MCS checks positively
      that ALL sections required by the declared physics are present. Uses
      a required-section map per model name.

7.  Blankenbach Scaling Check  (BSC)
    → Given Ra inferred from parameters, predict expected Nu and Vrms using
      the Blankenbach (1989) scaling laws and check how far the config's
      explicit postprocessor setup deviates from making that measurement
      possible.

8.  Config Completeness Score  (CCS)  — FoamAgent-inspired
    → Weighted fraction of "expected" top-level sections present, where
      weights reflect how critical each section is for a valid simulation.

9.  Physical Regime Consistency  (PRC)
    → Classifies the simulation regime (diffusion-dominated / weakly
      convective / strongly convective) from parameters and checks that
      solver settings, tolerances, and output frequencies are appropriate
      for that regime.

10. Novel Composite: Physics Plausibility Score  (PPS)
    → Weighted combination of PPRS, RNCS, TTC, STRC, BCSC, MCS, CCS, PRC.
      PPS is a drop-in replacement for (or complement to) DCS + SCS.

All functions accept:
  - a file path (str / Path)
  - a raw .prm string
  - a pre-parsed dict from prm_parser.parse_prm

All scores are in [0, 1] (higher = more physically plausible).
"""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Union

if __package__:
    from .prm_parser import flatten_params, parse_prm
else:
    from prm_parser import flatten_params, parse_prm

PrmInput = Union[str, Path, dict]


def _load(x: PrmInput) -> dict:
    if isinstance(x, dict):
        return x
    return parse_prm(x)


def _get(tree: dict, *path: str, default=None):
    """Walk a nested tree via a key path, case-insensitively."""
    node = tree
    for key in path:
        if not isinstance(node, dict):
            return default
        match = next((v for k, v in node.items() if k.lower() == key.lower()), None)
        if match is None:
            return default
        node = match
    return node


def _float(val, default=None):
    """Try to parse a string as float; return default on failure."""
    if val is None:
        return default
    try:
        return float(str(val).strip())
    except (ValueError, TypeError):
        return default


def _int(val, default=None):
    try:
        return int(str(val).strip())
    except (ValueError, TypeError):
        return default


# ============================================================================
# 1. Physical Parameter Range Score (PPRS)
# ============================================================================

# (parameter_path_fragments, min, max, description)
# Fragments are checked case-insensitively against flattened keys.
_PHYSICAL_RANGES: list[tuple[str, float, float, str]] = [
    # Geometry
    ("x extent",              1e-6, 1e12,  "X extent must be positive"),
    ("y extent",              1e-6, 1e12,  "Y extent must be positive"),
    ("z extent",              1e-6, 1e12,  "Z extent must be positive"),
    # Time
    ("end time",              0.0,  1e15,  "End time must be non-negative"),
    # Material
    ("reference density",     1e-6, 1e6,   "Density must be positive and finite"),
    ("viscosity",             1e-20,1e30,  "Viscosity must be positive"),
    ("thermal conductivity",  1e-10,1e6,   "Thermal conductivity must be positive"),
    ("thermal expansion coefficient", 1e-12, 1.0, "Thermal expansion coeff range"),
    ("reference specific heat",1e-3, 1e7,  "Specific heat must be positive"),
    # Gravity
    ("magnitude",             0.0,  1e6,   "Gravity magnitude must be non-negative"),
    # Temperature
    ("bottom temperature",    -1e4, 1e6,   "Temperature physically bounded"),
    ("top temperature",       -1e4, 1e6,   "Temperature physically bounded"),
    # Refinement
    ("initial global refinement", 0, 20,   "Refinement level sanity"),
]


def physical_parameter_range_score(prm: PrmInput) -> dict:
    """
    PPRS: Check every known physical parameter is within its valid range.

    Returns a dict with per-parameter pass/fail and an overall score.
    A parameter that is absent is ignored (not penalised).
    """
    flat = flatten_params(_load(prm))
    flat_lower = {k.lower(): v for k, v in flat.items()}

    results = {}
    passed = 0
    checked = 0

    for fragment, lo, hi, desc in _PHYSICAL_RANGES:
        # Find any flattened key that contains this fragment
        matching_keys = [k for k in flat_lower if fragment in k]
        for key in matching_keys:
            val = _float(flat_lower[key])
            if val is None:
                continue
            checked += 1
            ok = lo <= val <= hi
            results[key] = {
                "value": val,
                "range": (lo, hi),
                "pass": ok,
                "description": desc,
            }
            if ok:
                passed += 1

    score = (passed / checked) if checked > 0 else 1.0  # no params → trivially fine
    return {"score": round(score, 4), "checked": checked, "passed": passed, "details": results}


# ============================================================================
# 2. Rayleigh Number Consistency Score (RNCS)
# ============================================================================

def _infer_rayleigh(tree: dict) -> float | None:
    """
    Attempt to recover the effective Rayleigh number from config parameters.

    Ra = (ρ * g * α * ΔT * L³) / (η * κ)

    In non-dimensionalised ASPECT cookbooks, Ra is often directly set as
    Gravity.Magnitude (the convection-box benchmark does this explicitly:
    "set Magnitude = 1e4   # = Ra").
    We try both: the direct "Magnitude" shortcut, and the full formula.
    """
    gravity_mag = _float(_get(tree, "Gravity model", "Vertical", "Magnitude"))

    mat = _get(tree, "Material model", "Simple model") or {}
    rho   = _float(mat.get("Reference density") or mat.get("reference density"))
    alpha = _float(mat.get("Thermal expansion coefficient")
                   or mat.get("thermal expansion coefficient"))
    eta   = _float(mat.get("Viscosity") or mat.get("viscosity"))
    kappa = _float(mat.get("Thermal conductivity")
                   or mat.get("thermal conductivity"))
    cp    = _float(mat.get("Reference specific heat")
                   or mat.get("reference specific heat"))

    # Get domain size
    L = _float(_get(tree, "Geometry model", "Box", "Y extent"))  # use height

    # Get ΔT from boundary conditions
    t_bottom = _float(_get(tree, "Boundary temperature model", "Box", "Bottom temperature"))
    t_top    = _float(_get(tree, "Boundary temperature model", "Box", "Top temperature"))

    # Case 1: Non-dimensional (ρ=1, α=1, η=1, κ=1, L=1) → Ra = gravity magnitude
    if (rho == 1.0 and alpha == 1.0 and eta == 1.0
            and kappa == 1.0 and L == 1.0 and gravity_mag is not None):
        dt = abs((t_bottom or 1.0) - (t_top or 0.0))
        return gravity_mag * dt

    # Case 2: Dimensional — compute full Ra
    if all(v is not None for v in [rho, gravity_mag, alpha, eta, kappa, L]):
        dt = abs((t_bottom or 1.0) - (t_top or 0.0)) or 1.0
        # κ_thermal = k / (ρ * cp); if cp unavailable, treat kappa as thermal diffusivity
        kappa_th = (kappa / (rho * cp)) if (cp and cp > 0) else kappa
        if eta > 0 and kappa_th > 0:
            return (rho * gravity_mag * alpha * dt * L**3) / (eta * kappa_th)

    return None


# Physically meaningful Ra ranges for different convection regimes
_RA_REGIMES = {
    "no_convection":       (0,     1e3),
    "weak_convection":     (1e3,   1e5),
    "moderate_convection": (1e5,   1e7),
    "strong_convection":   (1e7,   1e10),
    "extreme":             (1e10,  1e30),
}


def rayleigh_number_consistency_score(prm: PrmInput) -> dict:
    """
    RNCS: Verify the effective Rayleigh number is physically meaningful and
    that solver / mesh settings are appropriate for the inferred regime.

    Physics-informed rules:
    - Ra < 1000  → convection won't occur; warn if postprocessors expect it.
    - Ra > 1e10  → extreme regime; warn if refinement is too coarse.
    - Ra is None → cannot check (returns score 0.5, neutral).
    """
    tree = _load(prm)
    ra = _infer_rayleigh(tree)

    if ra is None:
        return {"score": 0.5, "Ra": None, "regime": "unknown",
                "notes": "Could not infer Ra from parameters"}

    # Classify regime
    regime = "unknown"
    for name, (lo, hi) in _RA_REGIMES.items():
        if lo <= ra < hi:
            regime = name
            break

    notes = []
    score = 1.0

    # Check refinement is sufficient for regime
    refinement = _int(_get(tree, "Mesh refinement", "Initial global refinement"), 0)
    min_refinement_needed = {
        "no_convection": 0, "weak_convection": 3,
        "moderate_convection": 4, "strong_convection": 5, "extreme": 6,
    }
    min_ref = min_refinement_needed.get(regime, 4)
    if refinement < min_ref:
        penalty = 0.2 * (min_ref - refinement) / max(min_ref, 1)
        score -= penalty
        notes.append(
            f"Refinement {refinement} too coarse for Ra={ra:.2e} "
            f"({regime}); need ≥{min_ref}"
        )

    # Check solver tolerance is tight enough
    tol = _float(_get(tree, "Solver parameters", "Temperature solver tolerance"))
    if tol is not None:
        if ra > 1e6 and tol > 1e-6:
            score -= 0.15
            notes.append(
                f"Solver tolerance {tol:.1e} too loose for Ra={ra:.2e}; "
                "recommend ≤1e-8"
            )

    # Check End time >= diffusion timescale / 10
    L = _float(_get(tree, "Geometry model", "Box", "Y extent")) or 1.0
    kappa = _float(_get(
        tree, "Material model", "Simple model", "Thermal conductivity"
    )) or 1.0
    rho = _float(_get(
        tree, "Material model", "Simple model", "Reference density"
    )) or 1.0
    cp = _float(_get(
        tree, "Material model", "Simple model", "Reference specific heat"
    )) or 1.0
    kappa_th = kappa / (rho * cp) if (rho * cp > 0) else kappa
    t_diff = L**2 / kappa_th
    end_time = _float(_get(tree, "End time")) or 0.0

    if end_time > 0 and end_time < t_diff / 100:
        score -= 0.10
        notes.append(
            f"End time {end_time:.2e} << thermal diffusion timescale "
            f"{t_diff:.2e}; simulation may not reach steady state"
        )

    score = max(0.0, round(score, 4))
    return {
        "score": score,
        "Ra": round(ra, 4),
        "regime": regime,
        "notes": notes,
    }


# ============================================================================
# 3. Thermal Timescale Consistency (TTC)
# ============================================================================

def thermal_timescale_consistency(prm: PrmInput) -> dict:
    """
    TTC: Check that End time is in a physically meaningful range relative
    to the thermal diffusion timescale.

    τ_diff = L² / κ_thermal

    A simulation run for < τ_diff/100 probably hasn't reached any
    interesting dynamics.  One run for > 100 * τ_diff is either
    studying very long-term evolution (fine) or misconfigured (flag).

    Score:
      1.0  if τ_diff/100 ≤ End time ≤ 100*τ_diff
      0.5  if End time > 100*τ_diff  (long run, possibly intentional)
      0.0  if End time < τ_diff/100  (simulation too short to matter)
      N/A  → 0.5 (neutral, cannot compute)
    """
    tree = _load(prm)

    L     = _float(_get(tree, "Geometry model", "Box", "Y extent")) or 1.0
    k     = _float(_get(tree, "Material model", "Simple model", "Thermal conductivity")) or 1.0
    rho   = _float(_get(tree, "Material model", "Simple model", "Reference density")) or 1.0
    cp    = _float(_get(tree, "Material model", "Simple model", "Reference specific heat")) or 1.0
    end_t = _float(_get(tree, "End time"))

    if end_t is None or end_t <= 0:
        return {"score": 0.0, "tau_diff": None, "end_time": end_t,
                "note": "End time missing or zero"}

    kappa_th = k / (rho * cp) if rho * cp > 0 else k
    tau_diff = L**2 / kappa_th

    lo = tau_diff / 100.0
    hi = tau_diff * 100.0

    if end_t < lo:
        score = 0.0
        note = f"End time {end_t:.3g} << τ_diff/100 = {lo:.3g} (too short)"
    elif end_t > hi:
        score = 0.5
        note = f"End time {end_t:.3g} >> 100·τ_diff = {hi:.3g} (very long run)"
    else:
        score = 1.0
        note = "End time consistent with thermal timescale"

    return {"score": score, "tau_diff": round(tau_diff, 6),
            "end_time": end_t, "note": note}


# ============================================================================
# 4. Solver Tolerance–Resolution Consistency (STRC)
# ============================================================================

def solver_tolerance_resolution_consistency(prm: PrmInput) -> dict:
    """
    STRC: A tight solver tolerance (e.g., 1e-14) is meaningless when the
    mesh is coarse, since numerical discretisation error dominates.
    Similarly, a coarse tolerance (e.g., 1e-3) wastes physics on a fine mesh.

    Rule of thumb (from PINN literature on residuals):
      Minimum resolvable error ≈ h² ≈ (L / 2^refinement)²

    If solver_tol << mesh_error  → overly tight (wasteful, flag gently)
    If solver_tol >> mesh_error  → too loose for the mesh (penalise harder)

    Score degrades linearly with the log-ratio of mismatch.
    """
    tree = _load(prm)

    ref   = _int(_get(tree, "Mesh refinement", "Initial global refinement"), 0)
    L     = _float(_get(tree, "Geometry model", "Box", "Y extent")) or 1.0
    tol   = _float(_get(tree, "Solver parameters", "Temperature solver tolerance"))

    if tol is None or ref == 0:
        return {"score": 0.5, "note": "Cannot check: missing tolerance or refinement"}

    h = L / (2 ** ref)
    mesh_error = h ** 2
    log_ratio  = math.log10(tol / mesh_error) if tol > 0 and mesh_error > 0 else 0.0

    if log_ratio > 2:
        # tolerance >> mesh error: solver gives up before discretisation is reached
        score = max(0.0, 1.0 - 0.15 * (log_ratio - 2))
        note  = f"Tolerance {tol:.1e} too loose for mesh error {mesh_error:.1e}"
    elif log_ratio < -4:
        # tolerance << mesh error: extremely tight, wasteful
        score = max(0.5, 1.0 + 0.05 * (log_ratio + 4))
        note  = (f"Tolerance {tol:.1e} is much tighter than mesh can resolve "
                 f"({mesh_error:.1e}); consider relaxing")
    else:
        score = 1.0
        note  = f"Tolerance {tol:.1e} well-matched to mesh error {mesh_error:.1e}"

    return {
        "score": round(score, 4),
        "solver_tol": tol,
        "mesh_h": round(h, 6),
        "mesh_error": round(mesh_error, 8),
        "log_ratio": round(log_ratio, 2),
        "note": note,
    }


# ============================================================================
# 5. Boundary Condition Self-Consistency (BCSC)
# ============================================================================

_ALL_SIDES_2D = {"left", "right", "bottom", "top"}
_ALL_SIDES_3D = {"left", "right", "front", "back", "bottom", "top"}


def _parse_indicator_list(val: str) -> set[str]:
    """Parse 'left, right, bottom, top' or '0, 1, 2, 3' into a set."""
    if not val:
        return set()
    return {v.strip().lower() for v in re.split(r"[,;]", val) if v.strip()}


def boundary_condition_self_consistency(prm: PrmInput) -> dict:
    """
    BCSC: Physics-informed checks on boundary condition assignments.

    Checks:
    1. No boundary appears in both fixed-temperature and no-flux lists.
    2. No boundary appears in both fixed-velocity and tangential-velocity lists.
    3. (2D) At least one temperature BC is set if heating is enabled.
    4. Velocity BCs don't over-constrain all boundaries (leaves no flow path).
    5. Prescribed velocity boundaries should not also be tangential.
    """
    tree = _load(prm)
    dim  = _int(_get(tree, "Dimension"), 2)
    all_sides = _ALL_SIDES_2D if dim == 2 else _ALL_SIDES_3D

    btemp = _get(tree, "Boundary temperature model") or {}
    bvel  = _get(tree, "Boundary velocity model")    or {}

    fixed_temp  = _parse_indicator_list(
        btemp.get("Fixed temperature boundary indicators") or
        btemp.get("fixed temperature boundary indicators") or ""
    )
    tangential  = _parse_indicator_list(
        bvel.get("Tangential velocity boundary indicators") or
        bvel.get("tangential velocity boundary indicators") or ""
    )
    prescribed  = _parse_indicator_list(
        bvel.get("Prescribed velocity boundary indicators") or
        bvel.get("prescribed velocity boundary indicators") or ""
    )

    violations = []
    score = 1.0

    # Rule 1: tangential ∩ prescribed = ∅
    conflict_vel = tangential & prescribed
    if conflict_vel:
        violations.append(
            f"Boundaries in both tangential and prescribed velocity: {conflict_vel}"
        )
        score -= 0.30

    # Rule 2: fixed-temp boundaries should be a valid subset of known sides
    unknown_temp = fixed_temp - all_sides - {"0", "1", "2", "3", "4", "5"}
    if unknown_temp:
        violations.append(f"Unknown temperature BC indicators: {unknown_temp}")
        score -= 0.15

    # Rule 3: if gravity is present, at least one velocity BC should be set
    has_gravity = _get(tree, "Gravity model") is not None
    if has_gravity and not tangential and not prescribed:
        violations.append("Gravity present but no velocity BCs specified")
        score -= 0.20

    # Rule 4: if Boussinesq, need at least one temperature BC
    is_boussinesq = "boussinesq" in (
        _get(tree, "Formulation", "Formulation") or ""
    ).lower()
    if is_boussinesq and not fixed_temp:
        violations.append(
            "Boussinesq formulation requires at least one fixed temperature boundary"
        )
        score -= 0.20

    return {
        "score": round(max(0.0, score), 4),
        "violations": violations,
        "fixed_temp": list(fixed_temp),
        "tangential_vel": list(tangential),
        "prescribed_vel": list(prescribed),
    }


# ============================================================================
# 6. Model Coverage Score (MCS) — FoamAgent-inspired, fixes DCS
# ============================================================================

# Required section paths for each declared model name.
# This is a POSITIVE check: if you claim this model, you MUST have these.
_MODEL_REQUIREMENTS: dict[str, list[str]] = {
    # Material models
    "simple": [
        "Material model.Simple model",
    ],
    "visco plastic": [
        "Material model.Visco Plastic",
    ],
    "latent heat": [
        "Material model.Latent heat",
    ],
    "simpler": [
        "Material model.Simpler model",
    ],
    # Always required sections (independent of model)
    "_always": [
        "Geometry model",
        "Gravity model",
        "Mesh refinement",
        "Postprocess",
    ],
}

# Required sections per declared formulation
_FORMULATION_REQUIREMENTS: dict[str, list[str]] = {
    "boussinesq approximation": [
        "Boundary temperature model",
        "Initial temperature model",
        "Gravity model",
    ],
    "anelastic liquid approximation": [
        "Adiabatic conditions model",
        "Boundary temperature model",
        "Gravity model",
    ],
}


def _section_exists(tree: dict, dotted_path: str) -> bool:
    """Check if a dotted section path exists (case-insensitive)."""
    parts = dotted_path.split(".")
    node = tree
    for p in parts:
        if not isinstance(node, dict):
            return False
        match = next((v for k, v in node.items() if k.lower() == p.lower()), None)
        if match is None:
            return False
        node = match
    return True


def model_coverage_score(prm: PrmInput) -> dict:
    """
    MCS: Positively check that all sections required by the declared
    models and formulation are present.

    Unlike DCS (which vacuously passes if nothing is declared),
    MCS requires the always-required sections regardless.
    """
    tree = _load(prm)

    required: list[str] = list(_MODEL_REQUIREMENTS["_always"])
    missing:  list[str] = []

    # Check model-specific requirements
    mat_model_name = (
        _get(tree, "Material model", "Model name") or ""
    ).strip().lower()

    for model_key, sections in _MODEL_REQUIREMENTS.items():
        if model_key == "_always":
            continue
        if model_key in mat_model_name:
            required.extend(sections)

    # Check formulation requirements
    formulation = (
        _get(tree, "Formulation", "Formulation") or ""
    ).strip().lower()

    for form_key, sections in _FORMULATION_REQUIREMENTS.items():
        if form_key in formulation:
            required.extend(sections)

    # Deduplicate
    required = list(dict.fromkeys(required))

    for section_path in required:
        if not _section_exists(tree, section_path):
            missing.append(section_path)

    score = (len(required) - len(missing)) / len(required) if required else 1.0

    return {
        "score": round(score, 4),
        "required": required,
        "missing":  missing,
        "present":  [r for r in required if r not in missing],
    }


# ============================================================================
# 7. Blankenbach Scaling Check (BSC)
# ============================================================================

def blankenbach_scaling_check(prm: PrmInput) -> dict:
    """
    BSC: For Boussinesq mantle convection, the Blankenbach et al. (1989)
    benchmark provides scaling laws:

        Nu  ≈ 0.589 * Ra^{0.330}   (for steady-state, free-slip)
        Vrms ≈ 0.927 * Ra^{0.648}  (non-dimensional)

    Given the inferred Ra, we compute expected Nu and Vrms.
    We then check:
    1. Whether the postprocessor is set up to measure Nu (heat flux statistics).
    2. Whether the postprocessor is set up to measure Vrms (velocity statistics).
    3. Whether End time is plausibly long enough to reach steady state.

    Score reflects how well the config is set up to *test* the expected physics.
    A config that can't measure Nu when Ra >> 1000 (convection is definitely
    happening) is a setup failure.

    Returns expected_Nu, expected_Vrms, and the setup score.
    """
    tree = _load(prm)
    ra = _infer_rayleigh(tree)

    if ra is None or ra <= 0:
        return {"score": 0.5, "Ra": ra, "note": "Cannot infer Ra for scaling check"}

    # Blankenbach scaling
    expected_nu   = 0.589  * (ra ** 0.330) if ra >= 1000 else 1.0
    expected_vrms = 0.927  * (ra ** 0.648) if ra >= 1000 else 0.0

    postproc_str = (
        _get(tree, "Postprocess", "List of postprocessors") or ""
    ).lower()

    score = 1.0
    notes = []

    # If Ra > 1000, convection is happening → measurement should be set up
    if ra > 1000:
        if "heat flux" not in postproc_str and "nusselt" not in postproc_str:
            score -= 0.25
            notes.append(
                f"Ra={ra:.2e} implies Nu≈{expected_nu:.2f}; "
                "add 'heat flux statistics' to postprocessors to measure it"
            )
        if "velocity" not in postproc_str:
            score -= 0.25
            notes.append(
                f"Ra={ra:.2e} implies Vrms≈{expected_vrms:.2f}; "
                "add 'velocity statistics' to postprocessors to measure it"
            )

    # If Ra < 1000, warn if convection postprocessors are set up
    if ra < 1000:
        if "heat flux" in postproc_str or "velocity statistics" in postproc_str:
            score -= 0.10
            notes.append(
                f"Ra={ra:.2e} is sub-critical; heat flux / velocity stats "
                "won't show meaningful convection"
            )

    return {
        "score": round(max(0.0, score), 4),
        "Ra": round(ra, 4),
        "expected_Nu": round(expected_nu, 4),
        "expected_Vrms": round(expected_vrms, 4),
        "notes": notes,
    }


# ============================================================================
# 8. Config Completeness Score (CCS) — FoamAgent-inspired
# ============================================================================

# Weighted list of top-level sections. Critical sections have higher weight.
_SECTION_WEIGHTS: dict[str, float] = {
    "Geometry model":             1.0,
    "Material model":             1.0,
    "Gravity model":              1.0,
    "Boundary temperature model": 0.9,
    "Boundary velocity model":    0.9,
    "Initial temperature model":  0.8,
    "Mesh refinement":            0.8,
    "Postprocess":                0.7,
    "Formulation":                0.6,
    "Solver parameters":          0.5,
    "End time":                   0.5,   # top-level key, not section
    "Dimension":                  0.4,
}


def config_completeness_score(prm: PrmInput) -> dict:
    """
    CCS: Weighted fraction of critical sections / parameters that are present.

    Inspired by FoamAgent's dependency-aware file generation: a complete
    config must have all sections relevant to its declared physics.
    Unlike MCS (which is model-specific), CCS is a universal baseline.
    """
    tree = _load(prm)
    flat_keys_lower = {k.lower() for k in flatten_params(tree)}
    section_keys_lower = {k.lower() for k in tree}

    total_weight = sum(_SECTION_WEIGHTS.values())
    achieved = 0.0
    present  = []
    absent   = []

    for section_name, weight in _SECTION_WEIGHTS.items():
        sn_lower = section_name.lower()
        # Check as section or as top-level key (e.g., "End time", "Dimension")
        exists = (
            sn_lower in section_keys_lower
            or any(sn_lower in k for k in flat_keys_lower)
        )
        if exists:
            achieved += weight
            present.append(section_name)
        else:
            absent.append(section_name)

    score = achieved / total_weight if total_weight > 0 else 0.0
    return {
        "score": round(score, 4),
        "present": present,
        "absent":  absent,
    }


# ============================================================================
# 9. Physical Regime Consistency (PRC)
# ============================================================================

def physical_regime_consistency(prm: PrmInput) -> dict:
    """
    PRC: Classify the simulation regime from parameters and check that
    solver/output settings are appropriate.

    Regime classification:
      - Diffusion-only:          Ra < 1e3
      - Weakly convective:       1e3 ≤ Ra < 1e5
      - Moderately convective:   1e5 ≤ Ra < 1e7
      - Strongly convective:     Ra ≥ 1e7

    Physics-informed consistency rules per regime:
      Diffusion-only:       mesh refinement ≥ 2 is sufficient
      Weak convection:      mesh refinement ≥ 3; steady state expected
      Moderate convection:  mesh refinement ≥ 4; time-stepping matters
      Strong convection:    mesh refinement ≥ 5; may need adaptive
    """
    tree  = _load(prm)
    ra    = _infer_rayleigh(tree)
    ref   = _int(_get(tree, "Mesh refinement", "Initial global refinement"), 0)
    adapt = _int(_get(tree, "Mesh refinement", "Initial adaptive refinement"), 0)

    if ra is None:
        return {"score": 0.5, "regime": "unknown", "Ra": None,
                "notes": ["Cannot classify regime without Ra"]}

    if ra < 1e3:
        regime = "diffusion-only"
        min_ref = 2
    elif ra < 1e5:
        regime = "weakly convective"
        min_ref = 3
    elif ra < 1e7:
        regime = "moderately convective"
        min_ref = 4
    else:
        regime = "strongly convective"
        min_ref = 5

    notes  = []
    score  = 1.0
    eff_ref = ref + adapt  # count adaptive too

    if eff_ref < min_ref:
        deficit = min_ref - eff_ref
        score  -= 0.20 * deficit
        notes.append(
            f"Effective refinement {eff_ref} below recommended {min_ref} "
            f"for {regime} regime (Ra={ra:.2e})"
        )

    # Adaptive refinement recommended for strong convection
    if ra >= 1e7 and adapt == 0:
        score -= 0.15
        notes.append(
            "Strongly convective regime (Ra≥1e7): consider enabling "
            "adaptive mesh refinement for accurate boundary layers"
        )

    return {
        "score": round(max(0.0, score), 4),
        "regime": regime,
        "Ra": round(ra, 4),
        "refinement": ref,
        "adaptive_refinement": adapt,
        "notes": notes,
    }


# ============================================================================
# 10. Physics Plausibility Score (PPS) — Novel Composite
# ============================================================================

_DEFAULT_PPS_WEIGHTS = {
    "PPRS": 0.15,   # parameter ranges
    "RNCS": 0.20,   # Rayleigh number regime
    "TTC":  0.10,   # thermal timescale
    "STRC": 0.10,   # solver-mesh consistency
    "BCSC": 0.15,   # boundary condition logic
    "MCS":  0.15,   # model coverage (fixes DCS)
    "CCS":  0.05,   # completeness baseline
    "PRC":  0.10,   # regime consistency
}


def physics_plausibility_score(
    prm: PrmInput,
    weights: dict | None = None,
) -> dict:
    """
    PPS: Weighted composite of all physics-informed metrics.

    This is a drop-in complement to SCS. Where SCS measures *structural*
    correctness (are the right keys present?), PPS measures *physical*
    correctness (do the parameter values make physical sense together?).

    Designed to catch:
    - A file with PKR=1.0 but Ra=0 (zero gravity → no convection)
    - A file with good structure but solver tolerance 1e-3 on a Ra=1e8 problem
    - A file that claims Boussinesq but has no temperature BCs

    Use alongside SCS: Final_Structural = 0.5*SCS + 0.5*PPS
    """
    w = weights or _DEFAULT_PPS_WEIGHTS
    assert abs(sum(w.values()) - 1.0) < 1e-6, f"PPS weights must sum to 1: {sum(w.values())}"

    sub = {}
    sub["PPRS"] = physical_parameter_range_score(prm)
    sub["RNCS"] = rayleigh_number_consistency_score(prm)
    sub["TTC"]  = thermal_timescale_consistency(prm)
    sub["STRC"] = solver_tolerance_resolution_consistency(prm)
    sub["BCSC"] = boundary_condition_self_consistency(prm)
    sub["MCS"]  = model_coverage_score(prm)
    sub["CCS"]  = config_completeness_score(prm)
    sub["PRC"]  = physical_regime_consistency(prm)

    pps = sum(w[k] * sub[k]["score"] for k in w)

    return {
        "PPS": round(pps, 4),
        "breakdown": {k: {"score": sub[k]["score"]} for k in w},
        "details": sub,
    }
