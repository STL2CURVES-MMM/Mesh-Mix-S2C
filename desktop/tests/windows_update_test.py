"""End-to-end test of the Windows installer and self-update (run on Windows).

    python windows_update_test.py path/to/MeshMix-S2C-X-Windows-x64-Setup.exe [--from path/to/the published Setup.exe]

1. Installs silently for the current user and checks the files and the
   "Open with" registration.
2. Publishes a fake "version 9.9.9" release (the same installer) on a local
   web server, starts the installed app with MMM_SELFTEST_INSTALL_UPDATE and
   checks that it downloaded the installer, ran it silently and started
   again.
3. Starts the app and uninstalls silently: nothing may be gone while it is open.
4. Closes it, uninstalls silently and checks that the app is gone.

With --from, the published version is installed first and updates itself to the new build, as it will on every user's
computer: the new engine must answer afterwards, and the user's settings must still be there.

It replaces, stops and removes the Mesh Mix-S2C installed for the current user, so it runs on a build machine only
(CI is set there), or with --on-this-computer from someone who means it.
"""
import csv
import ctypes
import functools
import hashlib
import http.server
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import winreg

from published import from_argument, offered_as, version_of

APP = os.path.join(os.environ["LOCALAPPDATA"], "Programs", "Mesh Mix-S2C")
EXE = os.path.join(APP, "ManifoldMeshMix.exe")
SETTINGS = r"Software\ManifoldMeshMix\Manifold Mesh Mix"      # (where the app keeps them: mmm_app/settings.py)
KEPT = {"unit": "in", "subfolderName": "Update test"}       # of a user who changed something: must outlive the update
PLANTED = dict(KEPT, preset="auto")                         # (and a preset that 5.0.0 no longer has: the new app must start with it)


def processes():
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq ManifoldMeshMix.exe", "/FO", "CSV", "/NH"],
                         capture_output=True, text=True).stdout
    return [int(row[1]) for row in csv.reader(io.StringIO(out)) if len(row) > 1 and row[0].lower() == "manifoldmeshmix.exe"]


def kill_all():
    subprocess.run(["taskkill", "/F", "/IM", "ManifoldMeshMix.exe"], capture_output=True)


def app_is_open():
    """Whether the app holds the mark that installing and removing look for (mmm_app/updater.py hold_windows_mutex)."""
    k32 = ctypes.WinDLL("kernel32")
    k32.OpenMutexW.restype = ctypes.c_void_p
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    h = k32.OpenMutexW(0x00100000, False, "ManifoldMeshMixRunning")     # (SYNCHRONIZE: enough to see that it is there)
    if h:
        k32.CloseHandle(h)
    return bool(h)


def installed_files():
    """Every file of the installed app with its size."""
    return {os.path.relpath(os.path.join(d, f), APP): os.path.getsize(os.path.join(d, f)) for d, _, names in os.walk(APP) for f in names}


def in_windows_list():
    """Whether Windows lists the app among the programs that can be removed."""
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Uninstall") as k:
        return any(winreg.EnumKey(k, i).startswith("{6B7D3C2A-4E1F-4C8B-9A5E-2F0D8C1B7E43}") for i in range(winreg.QueryInfoKey(k)[0]))


def uninstall():
    return subprocess.run([os.path.join(APP, "unins000.exe"), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], timeout=600).returncode


def remove_while_open(problems):
    """The app is open and is removed: the files in use stayed behind, the others were gone, and so was the way to remove the rest."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("MMM_")}
    # (the planted unit isn't millimeters: the app asks about it after the update, and that window would lie over this one. Here it is answered)
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, SETTINGS) as k:
        winreg.SetValueEx(k, "unitIsMeant", 0, winreg.REG_SZ, "true")
    p = subprocess.Popen([EXE], env=dict(env, MMM_UPDATE_URL="http://127.0.0.1:9/latest"))
    end = time.time() + 120
    while not app_is_open() and p.poll() is None and time.time() < end:
        time.sleep(0.5)
    if not app_is_open():
        problems.append(f"the app didn't open for the test of removing it (exit {p.poll()})")
        return
    before, started = installed_files(), time.time()
    code = uninstall()
    # (it waits a minute for the app to close; should the program started here end before the copy of itself that does the work, wait as long)
    time.sleep(max(0.0, 75 - (time.time() - started)))
    now = installed_files()
    gone = sorted(f for f in before if f not in now)
    print("removed while open: exit code", code, "|", len(gone), "of", len(before), "files gone | the app is open:", app_is_open(), "| in Windows' list:", in_windows_list())
    if gone:
        problems.append(f"removing the app while it was open took {len(gone)} of its {len(before)} files: {gone[:5]}")
    if not in_windows_list():
        problems.append("removing the app while it was open took it out of Windows' list")
    if p.poll() is not None or not app_is_open():
        problems.append("removing the app while it was open ended it")


def engine_version():
    r = subprocess.run([os.path.join(APP, "engine", "mmm-engine.exe"), "version"], capture_output=True, text=True)
    return r.stdout.strip()


def read_settings():
    found = {}
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, SETTINGS) as k:
            for name in KEPT:
                found[name] = winreg.QueryValueEx(k, name)[0]
    except OSError:
        pass
    return found


def main():
    if not os.environ.get("CI") and "--on-this-computer" not in sys.argv:
        sys.exit("This test installs over the Mesh Mix-S2C on this computer, stops it and removes it. It is for the build "
                 "machine. To run it here all the same, add --on-this-computer.")
    setup = os.path.abspath(sys.argv[1])
    published = from_argument(sys.argv)
    problems = []
    work = tempfile.mkdtemp(prefix="mmm-update-test-")

    # 1. install
    log = os.path.join(work, "install.log")
    r = subprocess.run([published or setup, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/LOG={log}"], timeout=900)
    print("installer exit code", r.returncode)
    if r.returncode != 0 or not os.path.exists(EXE):
        problems.append(f"install failed (exit {r.returncode}); log:\n" + open(log, errors="replace").read()[-3000:])
        report(problems)
    for p in ("engine\\mmm-engine.exe", "LICENSE", "THIRD_PARTY_NOTICES.md", "unins000.exe"):
        if not os.path.exists(os.path.join(APP, p)):
            problems.append(f"missing after install: {p}")
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Classes\.stl\OpenWithProgids") as k:
            winreg.QueryValueEx(k, "ManifoldMeshMix.Mesh")
        print("'Open with' is registered for .stl")
    except OSError:
        problems.append("'Open with' isn't registered for .stl files")
    print("installed engine:", engine_version())
    if published:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, SETTINGS) as k:
            for key, value in PLANTED.items():
                winreg.SetValueEx(k, key, 0, winreg.REG_SZ, value)

    # 2. self-update
    site = os.path.join(work, "site")
    os.makedirs(site)
    number = offered_as(setup, published)
    name = f"MeshMix-S2C-{number}-Windows-x64-Setup.exe"
    shutil.copy2(setup, os.path.join(site, name))
    with open(os.path.join(setup), "rb") as fh:
        digest = hashlib.sha256(fh.read()).hexdigest()
    with open(os.path.join(site, "SHA256SUMS.txt"), "w") as fh:
        fh.write(f"{digest}  {name}\n")
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=site)
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    base = f"http://127.0.0.1:{httpd.server_port}"
    with open(os.path.join(site, "latest"), "w") as fh:
        json.dump({"tag_name": f"v{number}", "body": "Test release", "html_url": base,
                   "assets": [{"name": name, "browser_download_url": f"{base}/{name}", "size": os.path.getsize(setup)},
                              {"name": "SHA256SUMS.txt", "browser_download_url": f"{base}/SHA256SUMS.txt"}]}, fh)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    # the update replaces the program's library folder completely, so a file
    # put there now must be gone afterwards (file dates can't tell: Inno
    # Setup keeps each file's build date)
    marker = os.path.join(APP, "_internal", "update-test-marker.txt")
    with open(marker, "w") as fh:
        fh.write("old version")
    report_dir = os.path.join(work, "selftest")
    update_log = os.path.join(work, "update.log")
    env = dict(os.environ, MMM_SELFTEST=report_dir, MMM_SELFTEST_CONVERT_ONLY="1", MMM_SELFTEST_FILES="",
               MMM_UPDATE_URL=f"{base}/latest", MMM_SELFTEST_INSTALL_UPDATE="1", MMM_INSTALLER_LOG=update_log)
    kill_all()
    started = time.time()
    p = subprocess.Popen([EXE], env=env)
    p.wait(timeout=600)
    print("first run exited with", p.returncode, "after", round(time.time() - started), "s")
    events = {}
    try:
        with open(os.path.join(report_dir, "report.json"), encoding="utf-8") as fh:
            events = {e["event"]: e for e in json.load(fh)}
    except OSError as e:
        problems.append(f"no self-test report: {e}")
    check = events.get("update-check", {})
    print("update check:", check)
    if check.get("state") != "available" or check.get("version") != number or check.get("can_install") != [True, ""]:
        problems.append(f"the update wasn't offered: {check}")
    if "update-install-started" not in events:
        problems.append("the install didn't start")
    if events.get("errors", {}).get("count"):
        problems.append(f"errors: {events['errors']}")
    # the installer runs, replaces the files and starts the app again
    relaunched = []
    end = time.time() + 300
    while time.time() < end:
        relaunched = processes()
        if relaunched and os.path.exists(update_log) and "Installation process succeeded" in open(update_log, errors="replace").read():
            break
        time.sleep(1)
    if os.path.exists(update_log):
        text = open(update_log, errors="replace").read()
        if "Installation process succeeded" not in text:
            problems.append("the update installer didn't finish:\n" + text[-3000:])
        else:
            print("the update installer finished")
    else:
        problems.append("the update installer never ran (no log)")
    if os.path.exists(marker):
        problems.append("the program files weren't replaced")
    elif not os.path.exists(os.path.join(APP, "_internal", "base_library.zip")):
        problems.append("the program files are missing after the update")
    else:
        print("the program files were replaced")
    if relaunched:
        print("the app started again after the update (pid", relaunched[0], ")")
    else:
        problems.append("the app didn't start again after the update")
    kill_all()
    httpd.shutdown()
    if published:
        have = engine_version()
        print("engine after the update:", have)
        if have != version_of(setup):
            problems.append(f"the engine after the update says {have!r}, not {version_of(setup)!r}")
        if read_settings() != KEPT:
            problems.append(f"the user's settings changed: {KEPT} became {read_settings()}")
        else:
            print("the user's settings are still there")

    # 3. uninstall while the app is open
    time.sleep(2)
    remove_while_open(problems)
    kill_all()

    # 4. uninstall
    time.sleep(2)
    print("uninstaller exit code", uninstall())
    end = time.time() + 60
    while os.path.exists(EXE) and time.time() < end:
        time.sleep(1)  # the uninstaller finishes in a copy of itself
    if os.path.exists(EXE):
        problems.append("the app is still there after uninstalling")
    elif in_windows_list():
        problems.append("Windows still lists the app after uninstalling")
    else:
        print("uninstalled; files left behind:", len(installed_files()))
    report(problems)


def report(problems):
    if problems:
        print("\n".join("FAIL: " + x for x in problems))
        sys.exit(1)
    print("Windows install / update / uninstall test OK")
    sys.exit(0)


if __name__ == "__main__":
    main()
