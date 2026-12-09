"""Generate the synthetic evaluation data (deterministic, seeds fixed).

  dev pool  : data/generated/dev      (N=600, seed 2026)  -> train / val / test split (60/20/20, stratified)
  control   : data/generated/control  (N=200, seed 7, SHIFTED distribution: unseen estimate template,
              +20 % price level, more subtle fraud). Never used to tune anything.
  images    : data/generated/images   (N=400 SVG variants with ground truth, seed 99)
"""
from __future__ import annotations

import json
import random
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vericlaim.synth.claims import GenConfig, assign_splits, generate  # noqa: E402
from vericlaim.synth.svg_variants import random_variant, truth_dict  # noqa: E402

OUT = ROOT / "data" / "generated"


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    dev = generate(OUT / "dev", GenConfig(n=600, seed=2026))
    split = assign_splits(dev)
    (OUT / "dev" / "splits.json").write_text(json.dumps(split, indent=1), encoding="utf-8")
    ctl = generate(OUT / "control", GenConfig(n=200, seed=7, control=True))
    rng = random.Random(99)
    img_dir = OUT / "images"
    img_dir.mkdir(parents=True)
    truths = [truth_dict(random_variant(rng, img_dir / f"var-{i:04d}.svg")) for i in range(400)]
    (img_dir / "truth.json").write_text(json.dumps(truths, indent=1), encoding="utf-8")
    from collections import Counter
    print("dev scenarios:", dict(Counter(l["scenario"] for l in dev)))
    print("splits:", dict(Counter(split.values())))
    print("control scenarios:", dict(Counter(l["scenario"] for l in ctl)))
    print("images:", len(truths), dict(Counter(t["quality"] for t in truths)))


if __name__ == "__main__":
    main()
