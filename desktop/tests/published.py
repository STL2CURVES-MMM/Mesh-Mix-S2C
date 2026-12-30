"""What the update tests need to start from the version that is published now (--from FILE), the step every user takes.

The new build is offered to it under the number it will be released with: a test build, 3.1.0-test.1, as 3.1.0, since
no app takes a number with an ending for an update. Where that isn't newer than the published version (a build made
after the release), it is offered as 9.9.9.
"""
import os
import re

NEWEST = "9.9.9"


def version_of(path):
    """The version in the name of a release file, "3.1.0-test.1" of MeshMix-S2C-3.1.0-test.1-Windows-x64-Setup.exe."""
    m = re.fullmatch(r"MeshMix-S2C-(\d+(?:\.\d+)+(?:-[\w.]+)?)-(?:Windows-x64-Setup\.exe|Linux-x86_64\.AppImage)",
                     os.path.basename(path))
    if not m:
        raise SystemExit(f"{os.path.basename(path)} isn't named like a release file")
    return m.group(1)


def offered_as(new, old=None):
    """The version number the build new is offered under, to the published file old."""
    if old is None:
        return NEWEST
    number = version_of(new).split("-")[0]
    key = [[int(n) for n in v.split("-")[0].split(".")] for v in (number, version_of(old))]
    return number if key[0] > key[1] else NEWEST


def from_argument(argv):
    """The file after --from, or None."""
    return os.path.abspath(argv[argv.index("--from") + 1]) if "--from" in argv else None
