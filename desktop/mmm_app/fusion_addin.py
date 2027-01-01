"""The Mesh Mix-S2C add-in for Autodesk Fusion (fusion_addin/MeshMixS2C in the repository, MIT-licensed), bundled
beside the app at fusion_addin/MeshMixS2C.

Installing copies that folder into the user's Fusion add-ins folder, where Fusion finds it at its next start (or at once
from Utilities > Add-Ins > Scripts and Add-Ins). Nothing happens unless the user presses Install, Update or Remove in
Advanced: it is the user's Fusion. The same rules as the Mac app's (app/Sources/FusionAddin.swift): a
MeshMixS2C folder is replaced or deleted only when its manifest shows it is ours, and a new copy is put beside the old one
and swapped in, so a failed copy leaves the old one working."""
import json
import os
import shutil
import sys
import uuid

from .freecad_addon import same_files

FOLDER = "MeshMixS2C"
MANIFEST = "MeshMixS2C.manifest"

FUSION_NOT_FOUND, NOT_INSTALLED, INSTALLED, UPDATE_AVAILABLE, NOT_BUNDLED = (
    "fusion-not-found", "not-installed", "installed", "update-available", "not-bundled")


def candidate_data_folders(env=None, home=None):
    """Where Fusion keeps its per-user data, likeliest first. Windows: %APPDATA%\\Autodesk\\Autodesk Fusion 360 (and
    "Autodesk Fusion", as newer help pages write it); macOS as the Mac app. Fusion doesn't run on Linux: none."""
    env = os.environ if env is None else env
    home = home or os.path.expanduser("~")
    names = ("Autodesk Fusion 360", "Autodesk Fusion")
    if sys.platform == "win32":
        base = env.get("APPDATA") or os.path.join(home, "AppData", "Roaming")
        return [os.path.join(base, "Autodesk", n) for n in names]
    if sys.platform == "darwin":
        sup = os.path.join(home, "Library", "Application Support", "Autodesk")
        mas = os.path.join(home, "Library", "Containers", "com.autodesk.mas.fusion360", "Data", "Library",
                           "Application Support", "Autodesk")
        return [os.path.join(b, n) for b in (sup, mas) for n in names]
    return []


def find_addins_folder(env=None, home=None):
    """The add-ins folder (API/AddIns) of the first Fusion found: one whose data folder has an API folder (Fusion makes it
    at its first start), preferring one that already has AddIns. None when Fusion isn't found."""
    found = [os.path.join(d, "API") for d in candidate_data_folders(env, home) if os.path.isdir(os.path.join(d, "API"))]
    api = next((a for a in found if os.path.isdir(os.path.join(a, "AddIns"))), found[0] if found else None)
    return os.path.join(api, "AddIns") if api else None


def bundled_folder():
    """The add-in folder that comes with the app: beside the built app's program, or the repository's when the app runs
    from source. None when this build has none."""
    if getattr(sys, "frozen", False):
        base = os.path.dirname(os.path.abspath(sys.executable))
        cands = [os.path.join(base, "fusion_addin", FOLDER)]
    else:
        root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
        cands = [os.path.join(root, "fusion_addin", FOLDER)]
    return next((c for c in cands if os.path.isfile(os.path.join(c, MANIFEST))), None)


def _manifest(folder):
    try:
        with open(os.path.join(folder, MANIFEST), encoding="utf-8") as fh:
            got = json.load(fh)
        return got if isinstance(got, dict) else None
    except (OSError, ValueError):
        return None


def version_of(folder):
    m = _manifest(folder)
    v = m.get("version") if m else None
    return v if isinstance(v, str) else None


def is_older(a, b):
    """Whether version a is older than b (3.0.0 < 3.0.1 < 3.1; "3.0.1-beta2" counts as 3.0.1)."""
    def nums(s):
        out = []
        for piece in s.split("."):
            digits = ""
            for ch in piece:
                if not ch.isdigit():
                    break
                digits += ch
            if not digits:
                break
            out.append(int(digits))
        return out
    x, y = nums(a), nums(b)
    n = max(len(x), len(y))
    x, y = x + [0] * (n - len(x)), y + [0] * (n - len(y))
    return x < y


class NotOurs(Exception):
    pass


class FusionAddin:
    def __init__(self, addins_folder, bundled):
        self.addins_folder = addins_folder
        self.bundled = bundled

    @classmethod
    def current(cls):
        # (MMM_FUSION_ADDINS points at a stand-in folder: tests, never the real one)
        stand_in = os.environ.get("MMM_FUSION_ADDINS")
        return cls(stand_in or find_addins_folder(), bundled_folder())

    @property
    def installed_folder(self):
        return os.path.join(self.addins_folder, FOLDER) if self.addins_folder else None

    def status(self):
        """(state, installed version, bundled version)."""
        if not self.addins_folder:
            return FUSION_NOT_FOUND, None, None
        if not self.bundled:
            return NOT_BUNDLED, None, None
        ours = version_of(self.bundled) or "unknown"
        if not os.path.isfile(os.path.join(self.installed_folder, MANIFEST)):
            return NOT_INSTALLED, None, ours
        have = version_of(self.installed_folder)
        # (the same number over other files: a test build's add-in has the number of the release it is a test of. Its manifest is left out, as Fusion writes in it:
        # whether it starts the add-in by itself)
        if have is None or is_older(have, ours) or have == ours and not same_files(self.bundled, self.installed_folder, (MANIFEST,)):
            return UPDATE_AVAILABLE, have or "unknown", ours
        return INSTALLED, have, ours

    def _check_ours(self, folder):
        """Only a folder whose manifest's id is readable and is our add-in's id may be replaced or deleted."""
        theirs, ours = _manifest(folder), _manifest(self.bundled) if self.bundled else None
        if not theirs or not ours or not theirs.get("id") or theirs.get("id") != ours.get("id"):
            raise NotOurs(f"{folder} isn't the Mesh Mix-S2C add-in, so it was left alone.")

    def install(self):
        """Install, or replace an installed copy (Install and Update)."""
        if not self.addins_folder:
            raise OSError("Fusion's add-ins folder wasn't found.")
        if not self.bundled:
            raise OSError("This build of the app doesn't include the Fusion add-in.")
        target = self.installed_folder
        os.makedirs(self.addins_folder, exist_ok=True)
        tag = uuid.uuid4().hex[:12]
        staging = os.path.join(self.addins_folder, f".{FOLDER}-installing-{tag}")
        old = os.path.join(self.addins_folder, f".{FOLDER}-old-{tag}")
        shutil.copytree(self.bundled, staging)
        try:
            if os.path.exists(target):
                self._check_ours(target)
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
        """Deletes our MeshMixS2C folder only, nothing else in the add-ins folder."""
        if not self.addins_folder:
            raise OSError("Fusion's add-ins folder wasn't found.")
        target = self.installed_folder
        if not os.path.exists(target):
            return
        self._check_ours(target)
        shutil.rmtree(target)


def self_test(bundled):
    """Install, update and remove into a temporary folder standing in for Fusion's add-ins folder (never the real one):
    the self-test report entry ("ok", "steps", "problems", "bundled_version"), the same steps as the Mac app's."""
    import tempfile
    steps, problems = {}, []

    def check(name, ok, detail=""):
        steps[name] = bool(ok)
        if not ok:
            problems.append(f"{name} {detail}")
    if not bundled:
        return {"ok": False, "steps": {}, "problems": ["the app has no bundled add-in (fusion_addin)"]}
    ours = version_of(bundled) or ""
    root = tempfile.mkdtemp(prefix="mmm-fusion-selftest-")
    try:
        addins = os.path.join(root, "API", "AddIns")
        a = FusionAddin(addins, bundled)
        check("not-found", FusionAddin(None, bundled).status()[0] == FUSION_NOT_FOUND)
        check("not-installed", a.status()[0] == NOT_INSTALLED, str(a.status()))
        other = os.path.join(addins, "SomeoneElse")
        os.makedirs(other)
        with open(os.path.join(other, "SomeoneElse.manifest"), "w", encoding="utf-8") as fh:
            fh.write("{}")
        a.install()
        check("installed", a.status() == (INSTALLED, ours, ours), str(a.status()))
        files = set(os.listdir(a.installed_folder))
        check("files", {"MeshMixS2C.manifest", "MeshMixS2C.py", "s2c_engine.py", "LICENSE", "resources"} <= files,
              str(sorted(files)))
        manifest = os.path.join(a.installed_folder, MANIFEST)
        with open(manifest, encoding="utf-8") as fh:
            text = fh.read()
        with open(manifest, "w", encoding="utf-8") as fh:
            fh.write(text.replace(f'"version": "{ours}"', '"version": "0.0.1"'))
        check("update-available", a.status() == (UPDATE_AVAILABLE, "0.0.1", ours), str(a.status()))
        a.install()
        check("updated", a.status() == (INSTALLED, ours, ours), str(a.status()))
        check("no-leftovers", sorted(os.listdir(addins)) == [FOLDER, "SomeoneElse"], str(sorted(os.listdir(addins))))
        a.remove()
        check("removed", a.status()[0] == NOT_INSTALLED and not os.path.exists(a.installed_folder), str(a.status()))
        check("others-kept", os.path.isfile(os.path.join(other, "SomeoneElse.manifest")))
        os.makedirs(a.installed_folder)
        with open(manifest, "w", encoding="utf-8") as fh:
            fh.write('{"id": "not-ours", "version": "9.9.9"}')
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
        problems.append(f"error: {e}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return {"ok": not problems, "steps": steps, "problems": problems, "bundled_version": ours}
