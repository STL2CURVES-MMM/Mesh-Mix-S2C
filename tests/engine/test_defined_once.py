"""A function is defined once in each module of the package, and a method once in each class.

Why: a second `def` of the same name silently replaces the first for every caller in the module. On 2026-12-19 a
redraw helper named `_pcurve_gap(e, face, n)` was added near the end of mmm/cad.py; it replaced the face builder's
`_pcurve_gap(edge, pc, swept, n=40)`, and every face built through `_bounded_face` raised a TypeError with the new
switch off too, which voided a whole gate run. The constants have their own test
(test_constants_once.py, after CROSS_POINTS on 2026-12-18).

Only definitions straight in a module's or a class's body count. A `def` inside an `if`/`try` (a fallback for a missing
import, a per-platform version) is deliberate and is not looked at. Property accessors (`@x.setter`, `@x.deleter`) and
`typing.overload` stubs share their name by design and are allowed. A duplicate that is meant goes in DELIBERATE, with
its reason; nothing is exempted silently."""
import ast
import pathlib

PACKAGE = pathlib.Path(__file__).resolve().parents[2] / "engine"

# "module path: Class.name" or "module path: name" -> why the second definition is meant. Empty: none known.
DELIBERATE = {}


def _shares_by_design(node):
    for d in node.decorator_list:
        if isinstance(d, ast.Attribute) and d.attr in ("setter", "deleter", "getter"):
            return True
        if (isinstance(d, ast.Name) and d.id == "overload") or (isinstance(d, ast.Attribute) and d.attr == "overload"):
            return True
    return False


def _twice_in(body, where, rel):
    seen, twice = {}, []
    for node in body:
        if isinstance(node, ast.ClassDef):
            twice += _twice_in(node.body, f"{where}{node.name}.", rel)
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) or _shares_by_design(node):
            continue
        key = f"{rel}: {where}{node.name}"
        if node.name in seen and key not in DELIBERATE:
            twice.append(f"{key} at lines {seen[node.name]} and {node.lineno}")
        seen.setdefault(node.name, node.lineno)
    return twice


def _twice(path):
    rel = path.relative_to(PACKAGE.parent).as_posix()
    return _twice_in(ast.parse(path.read_text(encoding="utf-8")).body, "", rel)


def test_definitions_once():
    found = [x for p in sorted(PACKAGE.rglob("*.py")) for x in _twice(p)]
    assert not found, "defined twice (the later one replaces the earlier for every caller):\n" + "\n".join(found)


def test_deliberate_entries_still_exist():
    """A DELIBERATE entry whose duplicate has gone is stale and is taken out."""
    present = set()
    for p in sorted(PACKAGE.rglob("*.py")):
        saved = dict(DELIBERATE)
        DELIBERATE.clear()
        try:
            present |= {x.split(" at lines ")[0] for x in _twice(p)}
        finally:
            DELIBERATE.update(saved)
    assert set(DELIBERATE) <= present, f"stale DELIBERATE entries: {sorted(set(DELIBERATE) - present)}"
