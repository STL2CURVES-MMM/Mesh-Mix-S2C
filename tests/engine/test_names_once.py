# SPDX-License-Identifier: AGPL-3.0-or-later
"""A name defined twice in one module or class silently replaces the first, and what called the first breaks far away. 2026-12-24:
a new cad._circle_holds took the place of the one the crossing curves call, and every crossing of two simple surfaces failed with a
TypeError the engine caught as a fault of geometry, with the new switch off too."""
import ast
import os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.join(HERE, "..", "..", "engine")
FILES = sorted(os.path.relpath(os.path.join(r, f), ENGINE) for r, _, fs in os.walk(ENGINE) for f in fs if f.endswith(".py"))


def twice(body, where=""):
    """the functions, classes and methods defined more than once in one body (a definition under a decorator, as a property's
    setter, or in an if or try of its own is a choice, not a clash)"""
    seen, out = {}, []
    for node in body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if node.name in seen and node.name != "_" and not node.decorator_list:
            out.append(f"{where}{node.name}: lines {seen[node.name]} and {node.lineno}")
        seen[node.name] = node.lineno
        if isinstance(node, ast.ClassDef):
            out += twice(node.body, f"{where}{node.name}.")
    return out


@pytest.mark.parametrize("name", FILES)
def test_no_name_is_defined_twice(name):
    with open(os.path.join(ENGINE, name), encoding="utf-8") as f:
        assert not twice(ast.parse(f.read()).body)


def test_the_check_sees_a_clash():
    clash = "def a():\n    pass\n\n\nclass B:\n    def c(self):\n        pass\n\n    def c(self):\n        pass\n\n\ndef a(x):\n    pass\n"
    assert twice(ast.parse(clash).body) == ["B.c: lines 6 and 9", "a: lines 1 and 13"]
