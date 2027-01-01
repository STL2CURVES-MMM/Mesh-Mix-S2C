"""The add-on's side of the conversion engine: finding it, starting it and reading what it says.

The engine is the program the Mesh Mix-S2C app installs beside itself (engine/mmm-engine): a
separate program with everything it needs inside it. The add-on runs that same program, so FreeCAD
gives the same result as the app, and nothing is installed into FreeCAD or its Python. The engine
is told what to do on its command line and answers with one JSON object per line on its standard
output (engine/mmm/report.py): stage, progress, log, warning, part, result and error events.

Nothing here needs FreeCAD or Qt, so it can be tested without them (desktop/tests/test_freecad_engine.py).
It must keep running on the Python FreeCAD bundles (3.11).
"""
import json
import os
import subprocess
import sys

APP_NAME = "Mesh Mix-S2C"
RELEASES = "https://github.com/Mesh-Mix-S2C/Mesh-Mix-S2C/releases"
MIN_VERSION = (3, 0, 0)       # the first version whose engine this add-on was written against
WINDOWS_APP_ID = "{6B7D3C2A-4E1F-4C8B-9A5E-2F0D8C1B7E43}_is1"   # the installer's entry (desktop/packaging/windows/installer.iss)
ENGINE_NOTE = "engine.json"   # written beside this file by the app that installed the add-on (desktop/mmm_app/freecad_addon.py): how to start its engine
ENGINE_EXE = "mmm-engine.exe" if os.name == "nt" else "mmm-engine"
NO_WINDOW = 0x08000000 if os.name == "nt" else 0   # CREATE_NO_WINDOW: no console flashing up
VERSION_WAIT = 120            # seconds to wait for the engine to say its version (its first start unpacks nothing,
#                               but a virus scanner can hold a new program for a while)

PRESETS = (("cad", "CAD"), ("smooth", "Smooth"))   # the app's own two, the first where nothing else was chosen
UNITS = (("mm", "Millimeters"), ("cm", "Centimeters"), ("m", "Meters"), ("in", "Inches"))   # the app's own list


def _is_program(path):
    return bool(path) and os.path.isfile(path) and os.access(path, os.X_OK)


def _windows_installs():
    """Where the app's installer says it put the app (for this user, then for everyone)."""
    try:
        import winreg
    except ImportError:
        return []
    found = []
    key = "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\" + WINDOWS_APP_ID
    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for view in (0, getattr(winreg, "KEY_WOW64_64KEY", 0)):
            try:
                with winreg.OpenKey(root, key, 0, winreg.KEY_READ | view) as k:
                    found.append(winreg.QueryValueEx(k, "InstallLocation")[0])
            except OSError:
                pass
    return found


def app_folders(env=None):
    """The folders the app may be installed in, likeliest first."""
    env = os.environ if env is None else env
    home = os.path.expanduser("~")
    if os.name == "nt":
        folders = _windows_installs()
        for base in (env.get("LOCALAPPDATA") and os.path.join(env["LOCALAPPDATA"], "Programs"),
                     env.get("ProgramFiles"), env.get("ProgramFiles(x86)")):
            if base:
                folders.append(os.path.join(base, APP_NAME))
        return folders
    if sys.platform == "darwin":
        # (an app updated from before 3.0 may have kept its old name)
        return [os.path.join(base, name + ".app", "Contents", "Resources")
                for name in (APP_NAME, "Manifold Mesh Mix") for base in ("/Applications", os.path.join(home, "Applications"))]
    # Linux: the app comes as an AppImage, which has no fixed place and keeps its engine inside itself;
    # these are where an unpacked copy (--appimage-extract) is usually put
    return [os.path.join(base, name) for base in (os.path.join(home, ".local", "share"), "/opt", home)
            for name in (APP_NAME, "mesh-mix-s2c", os.path.join("squashfs-root", "usr", "bin"))]


def noted_engine(note):
    """The command the app left in the add-on's folder when it installed it, or None. (A Linux app is one AppImage file that
    can lie anywhere and holds its engine inside: without this note the add-on could not find it.)"""
    try:
        with open(note, encoding="utf-8") as fh:
            command = json.load(fh).get("command")
    except (OSError, ValueError, AttributeError):
        return None
    if not isinstance(command, list) or not command or not all(isinstance(c, str) and c for c in command):
        return None
    # (a moved or deleted app: the usual places are looked through instead)
    return command if _is_program(command[0]) and all(os.path.isfile(c) for c in command[1:2] if os.path.isabs(c)) else None


def find_engine(chosen="", env=None, folders=None, note=None):
    """(command, where it was found), or (None, why not). The command is a list to start a process with.

    chosen is what the user entered: the engine program, or the folder of the app. Left empty, the
    environment is asked (MMM_ENGINE, or MMM_ENGINE_PYTHON with MMM_ENGINE_SCRIPT for a development
    copy: the names the app itself reads), then the note the installing app left (noted_engine), then the
    installed app is looked for."""
    env = os.environ if env is None else env
    chosen = (chosen or "").strip().strip('"')
    if chosen:
        for path in (chosen, os.path.join(chosen, "engine", ENGINE_EXE), os.path.join(chosen, ENGINE_EXE),
                     os.path.join(chosen, "Contents", "Resources", "engine", ENGINE_EXE)):
            if _is_program(path):
                return [path], path
        return None, f"{chosen} isn't the engine program ({ENGINE_EXE}) or the folder of the {APP_NAME} app."
    if _is_program(env.get("MMM_ENGINE")):
        return [env["MMM_ENGINE"]], env["MMM_ENGINE"]
    python, script = env.get("MMM_ENGINE_PYTHON"), env.get("MMM_ENGINE_SCRIPT")
    if python and script and os.path.isfile(script):
        return [python, script], f"{python} {script}"
    command = noted_engine(note or os.path.join(os.path.dirname(os.path.abspath(__file__)), ENGINE_NOTE))
    if command:
        return command, command[0]
    for folder in (app_folders(env) if folders is None else folders):
        path = os.path.join(folder, "engine", ENGINE_EXE)
        if _is_program(path):
            return [path], path
    return None, (f"The {APP_NAME} app wasn't found on this computer. The add-on uses the app's conversion engine: "
                  f"install the app from {RELEASES} , or choose its engine ({ENGINE_EXE}) under Options.")


def parse_version(text):
    """(3, 0, 1) from "3.0.1" (or from "3.0.1-beta2": only the leading numbers count); None if there are none."""
    parts = []
    for piece in text.strip().split("."):
        digits = ""
        for ch in piece:
            if not ch.isdigit():
                break
            digits += ch
        if not digits:
            break
        parts.append(int(digits))
    return tuple(parts) if parts else None


def clean_env(temp=None, env=None):
    """The environment the engine runs in: FreeCAD's own Python settings would point a development copy's
    Python at FreeCAD's libraries, and the engine's scratch files go under temp, since a stopped
    conversion can't tidy up after itself. On Linux FreeCAD may itself be an AppImage: its libraries and its
    own AppImage names would reach the engine, which brings everything it needs."""
    env = dict(os.environ if env is None else env)
    for name in ("PYTHONHOME", "PYTHONPATH", "PYTHONSTARTUP"):
        env.pop(name, None)
    if sys.platform.startswith("linux"):
        for name in ("LD_LIBRARY_PATH", "LD_PRELOAD", "QT_PLUGIN_PATH", "APPIMAGE", "APPDIR", "ARGV0", "OWD"):
            env.pop(name, None)
    # (as the app does: each of the engine's processes takes memory for every thread it may use, and with 32 processors and 4 GB it ended before it had begun)
    env.setdefault("OMP_NUM_THREADS", "4")
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    if temp:
        env["TMP"] = env["TEMP"] = env["TMPDIR"] = temp
    return env


OUT_OF_MEMORY = f"There isn't enough free memory for this part. Close other programs and try again, or convert it in the {APP_NAME} app."


def out_of_memory(errors):
    """Whether the engine's error output says that it ended for want of memory: a library of its ends the whole program, in its own words, before the engine can
    say so itself, and Windows refuses to load one (1455; of a Python module it gives the sentence alone, in the computer's own language: here the English one)."""
    return any(words in errors for words in ("OpenBLAS error: Memory allocation", "MemoryError", "[WinError 1455]", "paging file is too small"))


def engine_version(command, env=None):
    """(version text, "") as the engine reports it, or (None, why it couldn't be asked)."""
    try:
        r = subprocess.run(list(command) + ["version"], capture_output=True, text=True, timeout=VERSION_WAIT,
                           env=clean_env(env=env), stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
    except (OSError, subprocess.SubprocessError) as e:
        return None, str(e)
    lines = [s.strip() for s in r.stdout.splitlines() if s.strip()]
    if r.returncode == 0 and lines and parse_version(lines[-1]):
        return lines[-1], ""
    if out_of_memory(r.stderr):
        return None, OUT_OF_MEMORY
    said = [s for s in (r.stderr or r.stdout).splitlines() if s.strip()]
    return None, said[-1] if said else f"exit code {r.returncode}"


def too_old(version):
    """A sentence saying the engine is older than the add-on needs ('' if it isn't)."""
    v = parse_version(version or "")
    if v is None or v >= MIN_VERSION:
        return ""
    need = ".".join(str(n) for n in MIN_VERSION)
    return f"This is {APP_NAME} {version}; the add-on needs {need} or later. Update the app from {RELEASES} ."


def known_preset(stored):
    """The preset to start with: the one used last, where it is still offered ("auto" was, before 5.0.0)."""
    return stored if stored in [p for p, _ in PRESETS] else PRESETS[0][0]


def convert_args(mesh, step, preset="cad", quality=None, unit="mm"):
    """The engine's arguments for one conversion. quality (0 fastest to 1 best) is left to the engine,
    which sets it by the mesh's size, unless given. unit: what one unit of the mesh file is (a mesh from a
    document is always in mm). The STEP file says the same unit, and FreeCAD reads it at its true size."""
    if preset not in [p for p, _ in PRESETS]:
        raise ValueError(f"unknown method {preset!r}")
    if unit not in [u for u, _ in UNITS]:
        raise ValueError(f"unknown unit {unit!r}")
    args = ["convert", mesh, "-o", step, "--preset", preset, "--unit", unit, "--json"]
    if quality is not None:
        args += ["--quality", f"{min(1.0, max(0.0, float(quality))):.2f}"]
    return args


class Events:
    """Turns the engine's output, as it arrives in pieces, into its events (dicts): a piece can end in
    the middle of a line, or of a character."""

    def __init__(self):
        self.pending = b""

    def feed(self, data, last=False):
        self.pending += bytes(data)
        cut = len(self.pending) if last else self.pending.rfind(b"\n") + 1
        lines, self.pending = self.pending[:cut], self.pending[cut:]
        events = []
        for raw in lines.splitlines():
            raw = raw.strip()
            if not raw:
                continue
            try:
                obj = json.loads(raw.decode("utf-8", "replace"))
            except ValueError:
                continue      # not the engine's own line (a library's chatter)
            if isinstance(obj, dict) and obj.get("event"):
                events.append(obj)
        return events


def _length(x):
    return f"{x:.3f}".rstrip("0").rstrip(".") if x < 10 else f"{x:.1f}"


def summary(result, unit="mm"):
    """(good, lines): whether the saved solid is sound and follows the mesh (as the engine's own command
    line judges it: engine/mms2c/merged.py), and what to tell the user about it. unit: the mesh file's, which the
    engine's lengths are in."""
    fit = result.get("fidelity") or {}
    lines = []
    faces = result.get("faces")
    solids = result.get("solids") or 0
    what = "1 solid" if solids == 1 else f"{solids} solids"
    if faces is not None:
        what += f", {faces} faces"
    if result.get("seconds") is not None:
        s = int(round(result["seconds"]))
        what += f", in {s // 60}:{s % 60:02d}" if s >= 60 else f", in {s} s"
    lines.append(what + ".")
    problems = []
    if result.get("valid") is False:
        problems.append("the solid isn't valid (a CAD program may refuse to edit it)")
    elif result.get("sound") is False:
        problems.append("the saved file doesn't read back as a sound solid")
    if fit.get("ok") is False:
        problems.append("it doesn't follow the mesh closely enough everywhere")
    if fit.get("p99") is not None and fit.get("max") is not None:
        text = f"Distance to the mesh: 99% of it within {_length(fit['p99'])} {unit}, farthest {_length(fit['max'])} {unit}"
        if fit.get("tolerance") is not None:
            text += f" (the limit for this part is {_length(fit['tolerance'])} {unit})"
        lines.append(text + ".")
    for word in fit.get("face_words") or []:
        lines.append(str(word))
    if result.get("code_errors"):
        lines.append("A fault in the converter got in the way of part of the work; the best result it had was saved.")
    good = not problems
    if problems:
        lines.append("Check this one: " + "; ".join(problems) + ".")
    return good, lines


def error_text(event):
    """What an error event says, for the log."""
    text = event.get("message") or "Something went wrong while converting."
    if text.startswith("Ran out of memory"):        # (the engine goes on to speak of the app's own settings)
        return OUT_OF_MEMORY
    if event.get("reason"):
        text += " " + event["reason"]
    return text
