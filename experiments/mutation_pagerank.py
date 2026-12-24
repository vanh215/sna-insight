"""R3: mutation testing of the PageRank module (mutmut needs fork, so it cannot run on Windows).

Each mutant changes one operator or constant; it is killed when tests/test_pagerank.py fails.

    python experiments/mutation_pagerank.py
"""

from __future__ import annotations

import ast
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from _common import ROOT, save

MODULE = Path("src/snainsight/pagerank.py")
TESTS = "tests/test_pagerank.py"
SWAPS: dict[type, type] = {
    ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult,
    ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt,
    ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.And: ast.Or, ast.Or: ast.And,
}  # fmt: skip


class Mutator(ast.NodeTransformer):
    """Apply the mutation number ``target``; ``count`` ends up as the number of sites."""

    def __init__(self, target: int) -> None:
        self.target, self.count, self.label = target, 0, ""

    def _hit(self, node: ast.AST, what: str) -> bool:
        self.count += 1
        if self.count - 1 != self.target:
            return False
        self.label = f"line {node.lineno}: {what}"  # type: ignore[attr-defined]
        return True

    def _swap(self, node: ast.AST, op: ast.AST) -> ast.AST:
        new = SWAPS.get(type(op))
        if new and self._hit(node, f"{type(op).__name__} -> {new.__name__}"):
            return new()
        return op

    def visit_BinOp(self, node: ast.BinOp) -> ast.AST:
        self.generic_visit(node)
        node.op = self._swap(node, node.op)  # type: ignore[assignment]
        return node

    def visit_AugAssign(self, node: ast.AugAssign) -> ast.AST:
        self.generic_visit(node)
        node.op = self._swap(node, node.op)  # type: ignore[assignment]
        return node

    def visit_BoolOp(self, node: ast.BoolOp) -> ast.AST:
        self.generic_visit(node)
        node.op = self._swap(node, node.op)  # type: ignore[assignment]
        return node

    def visit_Compare(self, node: ast.Compare) -> ast.AST:
        self.generic_visit(node)
        node.ops = [self._swap(node, op) for op in node.ops]  # type: ignore[misc]
        return node

    def visit_Constant(self, node: ast.Constant) -> ast.AST:
        if type(node.value) in (int, float) and self._hit(node, f"{node.value} -> +1"):
            return ast.copy_location(ast.Constant(node.value + 1), node)
        return node


def run_tests(work: Path) -> bool:
    """True when the test file passes against the code in ``work``."""
    try:
        done = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                TESTS,
                "-x",
                "-q",
                "--no-cov",
                "-p",
                "no:cacheprovider",
                "--basetemp",
                str(work / "tmp"),
            ],  # fmt: skip
            cwd=work,
            env={**os.environ, "PYTHONPATH": str(work / "src")},
            capture_output=True,
            timeout=90,
        )
    except subprocess.TimeoutExpired:
        return False  # a mutant that never terminates counts as detected
    return done.returncode == 0


def main() -> None:
    source = (ROOT / MODULE).read_text(encoding="utf-8")
    counter = Mutator(-1)
    counter.visit(ast.parse(source))
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        shutil.copytree(ROOT / "src", work / "src")
        shutil.copytree(ROOT / "tests", work / "tests")
        shutil.copy(ROOT / "pyproject.toml", work)
        target = work / MODULE
        assert run_tests(work), "the unmodified code must pass"
        target.write_text("raise RuntimeError('canary')\n", encoding="utf-8")
        assert not run_tests(work), "tests are not importing the mutated copy"
        survivors = []
        for i in range(counter.count):
            mutator = Mutator(i)
            tree = mutator.visit(ast.parse(source))
            target.write_text(ast.unparse(tree), encoding="utf-8")
            if run_tests(work):
                survivors.append(mutator.label)
            print(f"{i + 1}/{counter.count} {mutator.label}", flush=True)
    killed = counter.count - len(survivors)
    print(f"killed {killed}/{counter.count}; survived: {survivors}")
    save(
        "mutation_pagerank",
        {
            "module": str(MODULE).replace("\\", "/"),
            "tests": TESTS,
            "mutants": counter.count,
            "killed": killed,
            "score": killed / counter.count,
            "survivors": survivors,
        },
    )


if __name__ == "__main__":
    main()
