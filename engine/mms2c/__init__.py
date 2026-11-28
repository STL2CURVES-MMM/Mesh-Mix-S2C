"""stl2curves: convert STL meshes and 3MF projects into solid STEP files with true
curved surfaces (see README.md). The command line is `stl2curves` (convert.main)."""

__version__ = "2.0.1"

import os as _os
import platform as _platform
import sys as _sys

BLAS_CORE = "Sandybridge"   # OpenBLAS kernel family every x86-64 PC with AVX runs alike (see _pin_blas)


def _has_avx():
    """Whether this processor runs AVX code, found without loading numpy (Windows and Linux;
    elsewhere unknown, so False)."""
    try:
        if _sys.platform == "win32":
            import ctypes
            return bool(ctypes.windll.kernel32.IsProcessorFeaturePresent(39))     # (PF_AVX_INSTRUCTIONS_AVAILABLE)
        if _sys.platform.startswith("linux"):
            with open("/proc/cpuinfo") as f:
                for line in f:
                    if line.startswith("flags"):
                        return "avx" in line.split()
    except Exception:  # not engine work: finding out about the processor, False when unsure
        pass
    return False


def _pin_blas():
    """Run numpy's and scipy's OpenBLAS on one kernel family on every PC.

    OpenBLAS picks a kernel built for the processor it finds (AVX-512 on a new laptop, AVX2 on
    an older desktop), and the kernels round the last digit differently. A last-digit
    difference is harmless, except where a decision sits right on its threshold: then the
    two machines decide it differently and the difference grows from there (stl2step's test13
    gave 106 faces on one machine and 94 on the other from the same code). The AVX kernels
    run on every x86-64 processor with AVX, alike, so all of them give the same result.

    Not the Haswell (AVX2) kernels, which this pin used until 2.0.2: on a Ryzen 9 9955HX3D (Zen 5)
    they end the process with an access violation in numpy's solve, with nothing else loaded,
    from about size 200 when called repeatedly (OpenBLAS 0.3.34; not on an Intel Xeon with
    AVX-512). A pipe's spline fit of size 186 ended whole conversions that way. tests/mmm/test_blas_pin.py
    runs these calls in a child process. Set
    before numpy loads (it reads the setting once), and inherited by the worker processes.
    Not set over the user's own choice, nor when numpy is already loaded in this process: its
    workers must then run the kernel it runs. Macs use Apple's own library and can't be
    pinned this way."""
    if "OPENBLAS_CORETYPE" in _os.environ or "numpy" in _sys.modules:
        return
    if _platform.machine().lower() in ("amd64", "x86_64") and _has_avx():
        _os.environ["OPENBLAS_CORETYPE"] = BLAS_CORE


_pin_blas()


# The standing engine settings (2026-11-24): what the owners adopted and the benchmark measures, as the engine's own
# defaults, so that the app and a plain `python -m mms2c.merged` convert the way the benchmark does. Until now only
# bench/run_set.py set them (from bench/standing.env, which tests/mmm/test_standing.py holds equal to this table), and a
# user's conversion ran with none of them. A setting already in the environment is left alone; MM_S2C_NO_STANDING=1
# leaves them all out (the engine as its code defaults have it). Set before any engine module is imported, because many
# are read at import, and inherited by the worker processes.
STANDING = {
    "DESIGN_TIERS": "1",
    "DESIGN_NOISE_VETO": "1",
    "DESIGN_TIER_STRIPS": "2",
    "DESIGN_TIER_CORNERS": "6",
    "DESIGN_SKETCH": "1",
    "DESIGN_DIR_CONSENSUS": "1",
    "DESIGN_PCURVE_CHECK": "1",
    "DESIGN_PCURVE_MORE": "1",
    "DESIGN_TWO_RINGS": "1",
    "DESIGN_CLAIM_POOL": "1",
    "DESIGN_NO_SAME_RETRY": "1",
    "DESIGN_CORNER_NOFOLD": "1",
    "DESIGN_CORNER_JOIN": "1",
    "DESIGN_FIX_AREA": "1",
    "DESIGN_SIGNED_ALT": "1",
    "DESIGN_SPAN_SINGLE": "1",
    "DESIGN_CLAIM_OPEN": "1",
    "DESIGN_CHORD_JUDGE": "1",
    "DESIGN_APEX_CAP": "1",
    "DESIGN_CHORD_NEIGHBOUR": "1",
    "DESIGN_SEAM_NEAR": "1",
    "DESIGN_SWEEP_UNLOCKED": "1",
    "DESIGN_SWEEP_TURN": "1",
    "DESIGN_SWEEP_AXIS": "0",
    "DESIGN_SWEEP_KEEP_EXACT": "4",
    "DESIGN_SWEEP_LOCKED_FF": "1",
    "DESIGN_SWEEP_ORDER": "1",
    "DESIGN_SWEEP_STRETCH": "1",
    "DESIGN_SWEEP_OVER_FF": "1",
    "DESIGN_SWEEP_CUT_PAYS": "1",
    "DESIGN_SWEPT_PCURVE": "1",
    "DESIGN_SWEEP_KINK": "1",
    "DESIGN_SKETCH_LINE_PLANE": "1",
    # (bundle4, 2026-11-25: the freeform bundle, the profile bundle and its sketch-lin steps)
    "DESIGN_BAND_FRAME": "1",
    "DESIGN_PATCH_SEEDS": "1",
    "DESIGN_QUADFACE": "1",
    "DESIGN_ROUND_ON_CORNERS": "1",
    "DESIGN_STATED_GIVE_BACK": "1",
    "DESIGN_STATED_ONLY": "1",
    "DESIGN_SWEEP_STATED": "1",
    "DESIGN_GIVE_BACK_JOIN": "1",
    "DESIGN_SEAM_NEAR_TOL": "1",
    "DESIGN_RING_DETERMINED": "1",
    "DESIGN_R1_TRIM": "1",
    "DESIGN_QF_SPARSE": "1",
    "DESIGN_QF_LEAN": "1",
    "DESIGN_QF_CACHE": "1",
    "EFF_SPLU": "1",
    "EFF_BASIS": "1",
    "EFF_EXCESS": "1",
    "EFF_REJUDGE": "1",
    "EFF_SEED_STOP": "1",
    "EFF_PROJECT_ONCE": "1",
    "DESIGN_SWEEP_CLAMP": "1",
    "DESIGN_SWEEP_CLAMP_ENDS": "1",
    "DESIGN_SKETCH_EXACT_SKIP": "1",
    "EFF_SKETCH_ONCE": "1",
    "EFF_SKETCH_TRIOS": "1",
    "EFF_SKETCH_EMPTY": "1",
    "DESIGN_SKETCH_GROW": "1",
    # (bundle5, 2026-11-25)
    "DESIGN_PROFILE_STATED": "1",
    "DESIGN_SAVED_TINY": "1",
    "DESIGN_REPAIR_SOUND": "1",
    "DESIGN_SKETCH_GROW_ALONG": "1",
    # (chord strips, 2026-11-25)
    "DESIGN_CHORD_STRIP": "1",
    "DESIGN_CONE_CYLINDER": "1",
    # (bundle6, 2026-11-25: the extrusion reading and the swept surfaces' sag, Profile Surfaces)
    "DESIGN_PRISM": "1",
    "DESIGN_SWEEP_SAG": "1",
    # (stated-coarse, 2026-11-26: the stated rules on clean-cornered coarse meshes, Freeform Face)
    "DESIGN_STATED_COARSE": "1",
    "DESIGN_PIPE_HOLD": "1",
    "DESIGN_STATED_REGROW": "1",
    # (two rings, 2026-11-26: a band on two rings of corners joins the determined coaxial surface; a determined round let off its coarse chords, Freeform Face)
    "DESIGN_TWO_RING_RULE": "1",
    "DESIGN_SIMPLE_SAG": "1",
    # (3.0.0 judge and build, 2026-11-27: the judge and the build check measure on the faces' own surfaces; a face over
    # FACE_OFF_LIMIT off the mesh marks the result poor, Profile Surfaces and Freeform Face)
    "DESIGN_JUDGE_SURFACE": "1",
    "DESIGN_BUILD_SURFACE": "1",
    "DESIGN_VERDICT_FACE": "1",
}


def _standing():
    if _os.environ.get("MM_S2C_NO_STANDING") == "1":
        return
    for name, value in STANDING.items():
        _os.environ.setdefault(name, value)


_standing()


def __getattr__(name):
    # stl_to_solid and friends live in convert, which loads OpenCascade: import it only
    # when asked, so `import mms2c` (a worker process, --version) stays light.
    if name in ("stl_to_solid", "write_step", "count", "volume", "main"):
        from . import convert
        return getattr(convert, name)
    raise AttributeError(f"module 'mms2c' has no attribute {name!r}")
