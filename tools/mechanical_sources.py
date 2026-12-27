"""Reproduce the fixed IC04 holdout and download verified STEP files outside Git."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import quote, unquote
from urllib.request import urlopen

STUDY = Path(__file__).resolve().parents[1] / "results" / "mechanical-holdout"
PROTOCOL = json.loads((STUDY / "protocol.json").read_text())


def select(tree, category, excluded):
    paths = [
        item
        for item in tree
        if item["path"].startswith(category + "/")
        and item["path"].lower().endswith((".stp", ".step"))
        and item["size"] <= PROTOCOL["max_bytes"]
        and item["path"] not in excluded
    ]
    return sorted(paths, key=lambda item: hashlib.sha256(item["path"].encode()).hexdigest())


def obtain(root, tree):
    if tree["sha"] != PROTOCOL["tree"] or tree.get("truncated", False):
        raise ValueError("Unexpected upstream tree")
    archive = json.loads((STUDY.parent / "assembly-corpus" / "manifest.json").read_text())
    excluded = {unquote(r["source"].split(PROTOCOL["tree"] + "/")[-1]) for r in archive}
    prior = subprocess.check_output(
        ["git", "grep", "-Eoh", "[0-9a-f]{64}", PROTOCOL["exclude_benchmarks_through"], "--", "results"],
        text=True,
        cwd=STUDY.parents[1],
    )
    seen = set(re.findall("[0-9a-f]{64}", prior))
    rows = []
    for category in PROTOCOL["categories"]:
        n = 0
        for item in select(tree["tree"], category, excluded):
            path = item["path"]
            target = root / path
            if not target.resolve().is_relative_to(root.resolve()):
                raise ValueError("Outside root")
            if not target.exists():
                url = f"https://raw.githubusercontent.com/{PROTOCOL['source']}/{PROTOCOL['tree']}/{quote(path)}"
                with urlopen(url, timeout=30) as resp:
                    data = resp.read()
            else:
                data = target.read_bytes()
            if hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != item["sha"]:
                raise ValueError(f"Incorrect Git blob for {path}")
            digest = hashlib.sha256(data).hexdigest()
            if digest in seen:
                continue
            seen.add(digest)
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                target.write_bytes(data)
            rows.append({"path": path, "sha256": digest, "blob": item["sha"], "bytes": len(data)})
            n += 1
            if n == PROTOCOL["per_category"]:
                break
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--tree", type=Path)
    args = parser.parse_args()
    if args.tree:
        tree = json.loads(args.tree.read_text())
    else:
        with urlopen(
            f"https://api.github.com/repos/{PROTOCOL['source']}/git/trees/{PROTOCOL['tree']}?recursive=1", timeout=30
        ) as response:
            tree = json.load(response)
    rows = obtain(args.root, tree)
    with args.manifest.open("x") as stream:
        print(json.dumps(rows, indent=2), file=stream)
