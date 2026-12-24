"""R4: run every experiment again with one command.

    pip install -e ".[dev]"
    python experiments/run_all.py          # all of them (tens of minutes)
    python experiments/run_all.py --list   # show the commands only

Scripts that need the SNAP files are skipped, with a message, when data/raw/snap/ lacks them.
coauthor_vn.py downloads from OpenAlex the first time and reuses data/raw/ afterwards.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAP = HERE.parent / "data" / "raw" / "snap"

# Order matters only for linkpred_coauthor.py, which reads what coauthor_vn.py writes.
STEPS: list[list[str]] = [
    ["karate_check.py"],
    ["benchmark_centrality.py"],
    ["benchmark_community.py"],
    ["benchmark_snap.py", "amazon"],
    ["benchmark_snap.py", "dblp"],
    ["benchmark_snap_centrality.py", "amazon"],
    ["benchmark_snap_centrality.py", "dblp"],
    ["modularity_bounds.py"],
    ["resolution_limit.py"],
    ["disconnected_louvain.py"],
    ["coauthor_vn.py"],
    ["linkpred_coauthor.py"],
    ["mutation_pagerank.py"],
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--list", action="store_true", help="print the commands and exit")
    only_list = parser.parse_args().list
    failed = []
    for script, *arguments in STEPS:
        command = " ".join(["python", f"experiments/{script}", *arguments])
        if only_list:
            print(command)
            continue
        if script.startswith("benchmark_snap") and not (
            SNAP / f"com-{arguments[0]}.ungraph.txt.gz"
        ).exists():
            print(f"SKIP {command}: SNAP files not in {SNAP}")
            continue
        print(f"== {command}", flush=True)
        if subprocess.run([sys.executable, str(HERE / script), *arguments]).returncode != 0:
            failed.append(command)
    if failed:
        sys.exit("failed: " + "; ".join(failed))


if __name__ == "__main__":
    main()
