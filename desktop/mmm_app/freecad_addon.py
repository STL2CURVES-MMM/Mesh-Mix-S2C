"""The Mesh Mix-S2C add-on for FreeCAD (freecad_addon/MeshMixS2C in the repository), bundled beside the app at
freecad_addon/MeshMixS2C.

Installing copies that folder into the user's FreeCAD add-ons folder (Mod), where FreeCAD finds it at its next start. Nothing
happens unless the user presses Install, Update or Remove under Advanced: it is the user's FreeCAD. A MeshMixS2C folder
is replaced or deleted only when its package.xml shows it is ours.

Three things are FreeCAD's own (read in its source, src/App/ApplicationDirectories.cpp and src/App/FreeCADInit.py):
- Since 1.1 its data folder has a folder for each version (v1-1). It uses the newest one that isn't newer than itself, and the
  data folder itself, as 1.0 does, where there is none.
- It loads every folder it finds in Mod, hidden ones too. So a new copy is put together outside Mod and moved in whole; a copy
  left in Mod by a failure would be loaded as a second add-on.
- An add-on the user has switched off holds a file ADDON_DISABLED. An update keeps it.

The add-on runs this app's engine. It finds an installed Windows or Mac app by itself, but a Linux app is one AppImage file that
can lie anywhere, so the app that installs the add-on leaves a note in it (engine.json): how its engine is started."""
import json
import os
import re
import shutil
import sys
import uuid
import xml.etree.ElementTree as ET

FOLDER = "MeshMixS2C"
MANIFEST = "package.xml"
NAME = "Mesh Mix-S2C"             # the name in our package.xml: what tells our folder from another's
ENGINE_NOTE = "engine.json"
SWITCHED_OFF = "ADDON_DISABLED"   # FreeCAD's own marker

FREECAD_NOT_FOUND, NOT_INSTALLED, INSTALLED, UPDATE_AVAILABLE, NOT_BUNDLED = (
    "freecad-not-found", "not-installed", "installed", "update-available", "not-bundled")


def data_folder(env=None, home=None):
    """The folder FreeCAD keeps its user data in, made at its first start: %APPDATA%\\FreeCAD on Windows, ~/Library/Application
    Support/FreeCAD on a Mac, $XDG_DATA_HOME/FreeCAD or ~/.local/share/FreeCAD on Linux; in it the newest version's folder,
    where there is one. None when FreeCAD isn't found. (A Flatpak or Snap FreeCAD keeps its data elsewhere and is walled off
    from other programs, so it isn't looked for.)"""
    env = os.environ if env is None else env
    home = home or os.path.expanduser("~")
    # (FreeCAD takes these as they are, without a version's folder, and passes over one that doesn't exist)
    for name in ("FREECAD_USER_DATA", "FREECAD_USER_HOME"):
        if env.get(name) and os.path.isdir(env[name]):
            return env[name]
    if sys.platform == "win32":
        base = env.get("APPDATA") or os.path.join(home, "AppData", "Roaming")
    elif sys.platform == "darwin":
        base = os.path.join(home, "Library", "Application Support")
    else:
        base = env.get("XDG_DATA_HOME") or os.path.join(home, ".local", "share")
    base = os.path.join(base, "FreeCAD")
    if not os.path.isdir(base):
        return None
    versions = [(int(m[1]), int(m[2]), d) for d in os.listdir(base)
                for m in [re.fullmatch(r"v(\d+)-(\d+)", d)] if m and os.path.isdir(os.path.join(base, d))]
    return os.path.join(base, max(versions)[2]) if versions else base


def find_mod_folder(env=None, home=None):
    """FreeCAD's add-ons folder (it may not exist yet), or None when FreeCAD isn't found."""
    data = data_folder(env, home)
    return os.path.join(data, "Mod") if data else None


def bundled_folder():
    """The add-on's folder that comes with the app: beside the built app's program, or the repository's when the app runs
    from source. None when this build has none."""
    if getattr(sys, "frozen", False):
        base = os.path.dirname(os.path.abspath(sys.executable))
    else:
        base = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    folder = os.path.join(base, "freecad_addon", FOLDER)
    return folder if os.path.isfile(os.path.join(folder, MANIFEST)) else None


def _manifest(folder):
    """{"name", "version"} from a folder's package.xml, or None when there is none that can be read."""
    try:
        root = ET.parse(os.path.join(folder, MANIFEST)).getroot()
    except (OSError, ET.ParseError, ValueError):
        return None
    got = {el.tag.rsplit("}", 1)[-1]: (el.text or "").strip() for el in root}
    return {"name": got.get("name"), "version": got.get("version")}


def version_of(folder):
    m = _manifest(folder)
    return (m or {}).get("version") or None


def is_older(a, b):
    """Whether version a is older than b (3.0.0 < 3.0.1 < 3.1; "3.0.1-beta2" counts as 3.0.1)."""
    def nums(s):
        out = []
        for piece in s.split("."):
            m = re.match(r"\d+", piece)
            if not m:
                break
            out.append(int(m[0]))
        return out
    x, y = nums(a), nums(b)
    n = max(len(x), len(y))
    return x + [0] * (n - len(x)) < y + [0] * (n - len(y))


def how_to_start_the_engine():
    """The command the add-on starts this app's engine with, or None. The AppImage is asked for it by name (app.py --engine):
    what it holds lies in a folder that is gone when the app is closed."""
    if os.environ.get("APPIMAGE") and getattr(sys, "frozen", False):
        return [os.environ["APPIMAGE"], "--engine"]
    from .engine import engine_command
    return engine_command()


def same_files(bundled, installed, leave_out=()):
    """Whether an installed copy holds every file of the bundled one, unchanged; but for those to leave out."""
    for folder, subfolders, names in os.walk(bundled):
        subfolders[:] = [d for d in subfolders if d != "__pycache__"]
        for name in names:
            if name in leave_out:
                continue
            path = os.path.join(folder, name)
            try:
                with open(path, "rb") as a, open(os.path.join(installed, os.path.relpath(path, bundled)), "rb") as b:
                    if a.read() != b.read():
                        return False
            except OSError:
                return False
    return True


class NotOurs(Exception):
    pass


class FreecadAddon:
    def __init__(self, mod_folder, bundled, engine=None):
        self.mod_folder, self.bundled, self.engine = mod_folder, bundled, engine

    @classmethod
    def current(cls):
        # (MMM_FREECAD_MOD points at a stand-in folder: tests, never the real one)
        return cls(os.environ.get("MMM_FREECAD_MOD") or find_mod_folder(), bundled_folder(), how_to_start_the_engine())

    @property
    def installed_folder(self):
        return os.path.join(self.mod_folder, FOLDER) if self.mod_folder else None

    def status(self):
        """(state, installed version, bundled version)."""
        if not self.mod_folder:
            return FREECAD_NOT_FOUND, None, None
        if not self.bundled:
            return NOT_BUNDLED, None, None
        ours = version_of(self.bundled) or "unknown"
        if not os.path.isfile(os.path.join(self.installed_folder, MANIFEST)):
            return NOT_INSTALLED, None, ours
        have = version_of(self.installed_folder)
        # (the same number over other files: a test build's add-on has the number of the release it is a test of)
        if have is None or is_older(have, ours) or have == ours and not same_files(self.bundled, self.installed_folder):
            return UPDATE_AVAILABLE, have or "unknown", ours
        return INSTALLED, have, ours

    def _check_ours(self, folder):
        """Only a real folder (no link to one elsewhere) whose package.xml can be read and bears our name may be replaced or
        deleted."""
        m = _manifest(folder)
        if os.path.islink(folder) or not m or m["name"] != NAME:
            raise NotOurs(f"{folder} isn't the Mesh Mix-S2C add-on, so it was left alone.")

    def install(self):
        """Install, or replace an installed copy (Install and Update)."""
        if not self.mod_folder:
            raise OSError("FreeCAD's add-ons folder wasn't found.")
        if not self.bundled:
            raise OSError("This build of the app doesn't include the FreeCAD add-on.")
        target = self.installed_folder
        if os.path.lexists(target):
            self._check_ours(target)
        os.makedirs(self.mod_folder, exist_ok=True)
        # (beside the folder Mod really is, so on the same drive: a move there is one step)
        beside = os.path.dirname(os.path.realpath(self.mod_folder))
        tag = uuid.uuid4().hex[:12]
        staging, old = (os.path.join(beside, f".{FOLDER}-{what}-{tag}") for what in ("installing", "old"))
        try:
            shutil.copytree(self.bundled, staging, ignore=shutil.ignore_patterns("__pycache__", ENGINE_NOTE))
            if self.engine:
                with open(os.path.join(staging, ENGINE_NOTE), "w", encoding="utf-8") as fh:
                    json.dump({"command": list(self.engine)}, fh, ensure_ascii=False)
            if os.path.lexists(target):
                if os.path.exists(os.path.join(target, SWITCHED_OFF)):
                    shutil.copy2(os.path.join(target, SWITCHED_OFF), staging)
                # (Windows can't rename a folder onto an existing one: the old one steps aside first, and comes back if
                # the new one can't be moved in)
                os.rename(target, old)
                try:
                    os.rename(staging, target)
                except OSError:
                    os.rename(old, target)
                    raise
                shutil.rmtree(old, ignore_errors=True)
            else:
                os.rename(staging, target)
        finally:
            shutil.rmtree(staging, ignore_errors=True)

    def remove(self):
        """Deletes our MeshMixS2C folder only, nothing else in Mod."""
        if not self.mod_folder:
            raise OSError("FreeCAD's add-ons folder wasn't found.")
        target = self.installed_folder
        if not os.path.lexists(target):
            return
        self._check_ours(target)
        shutil.rmtree(target)


def self_test(bundled):
    """Install, update and remove into a temporary folder standing in for FreeCAD's (never the real one): the self-test report
    entry ("ok", "steps", "problems", "bundled_version"), in the same form as the Fusion add-in's."""
    import tempfile
    steps, problems = {}, []

    def check(name, ok, detail=""):
        steps[name] = bool(ok)
        if not ok:
            problems.append(f"{name} {detail}")
    if not bundled:
        return {"ok": False, "steps": {}, "problems": ["the app has no bundled add-on (freecad_addon)"]}
    ours = version_of(bundled) or ""
    root = tempfile.mkdtemp(prefix="mmm-freecad-selftest-")
    try:
        data = os.path.join(root, "FreeCAD", "v1-1")
        mod = os.path.join(data, "Mod")
        a = FreecadAddon(mod, bundled, [sys.executable, "engine"])
        check("not-found", FreecadAddon(None, bundled).status()[0] == FREECAD_NOT_FOUND)
        check("not-installed", a.status()[0] == NOT_INSTALLED, str(a.status()))
        other = os.path.join(mod, "SomeoneElse")
        os.makedirs(other)
        with open(os.path.join(other, MANIFEST), "w", encoding="utf-8") as fh:
            fh.write("<package><name>Someone else</name></package>")
        a.install()
        check("installed", a.status() == (INSTALLED, ours, ours), str(a.status()))
        files = set(os.listdir(a.installed_folder))
        check("files", {MANIFEST, "InitGui.py", "meshmix_freecad.py", "s2c_engine.py", "LICENSE", "Resources", ENGINE_NOTE} <= files,
              str(sorted(files)))
        manifest = os.path.join(a.installed_folder, MANIFEST)
        with open(manifest, encoding="utf-8") as fh:
            text = fh.read()
        with open(manifest, "w", encoding="utf-8") as fh:
            fh.write(text.replace(f"<version>{ours}</version>", "<version>0.0.1</version>"))
        with open(os.path.join(a.installed_folder, SWITCHED_OFF), "w", encoding="utf-8"):
            pass
        check("update-available", a.status() == (UPDATE_AVAILABLE, "0.0.1", ours), str(a.status()))
        a.install()
        check("updated", a.status() == (INSTALLED, ours, ours), str(a.status()))
        check("stays-switched-off", os.path.isfile(os.path.join(a.installed_folder, SWITCHED_OFF)))
        check("no-leftovers", sorted(os.listdir(mod)) == [FOLDER, "SomeoneElse"] and os.listdir(data) == ["Mod"],
              str((sorted(os.listdir(mod)), sorted(os.listdir(data)))))
        a.remove()
        check("removed", a.status()[0] == NOT_INSTALLED and not os.path.exists(a.installed_folder), str(a.status()))
        check("others-kept", os.path.isfile(os.path.join(other, MANIFEST)))
        os.makedirs(a.installed_folder)
        with open(manifest, "w", encoding="utf-8") as fh:
            fh.write("<package><name>Not ours</name><version>9.9.9</version></package>")
        for name, act in (("foreign-install-refused", a.install), ("foreign-remove-refused", a.remove)):
            try:
                act()
                check(name, False, "it went ahead")
            except NotOurs:
                check(name, os.path.isfile(manifest))
        os.remove(manifest)
        stray = os.path.join(a.installed_folder, "notes.txt")
        with open(stray, "w", encoding="utf-8") as fh:
            fh.write("someone's file")
        for name, act in (("unmarked-install-refused", a.install), ("unmarked-remove-refused", a.remove)):
            try:
                act()
                check(name, False, "it went ahead")
            except NotOurs:
                check(name, os.path.isfile(stray))
        check("versions", is_older("3.0.0", "3.0.1") and is_older("3.0.9", "3.1") and not is_older("3.0.1-beta2", "3.0.1")
              and not is_older("3.1", "3.0.9"))
    except Exception as e:  # noqa: BLE001  (a self-test reports what failed)
        problems.append(f"error: {type(e).__name__}: {e}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return {"ok": not problems, "steps": steps, "problems": problems, "bundled_version": ours}
