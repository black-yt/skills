"""Run offline calibration cases. Optional argument: original SRI #492 WebP."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
import pymupdf as pdf

from replay import evaluate
from tables import mean_check, paired


def cli(name, *args):
    subprocess.run([sys.executable, Path(__file__).with_name(name), *args], check=True)


def scatter(seed):
    generator = np.random.RandomState(seed)
    x = 0.05 + 0.9 * generator.rand(184)
    y = 0.3 - 1.2 * x + 0.25 * generator.randn(184)
    return np.column_stack((x, y))


def raster(path):
    from PIL import Image
    from scipy.ndimage import distance_transform_edt
    from scipy.stats import spearmanr

    print("WebP SHA256", hashlib.sha256(path.read_bytes()).hexdigest())
    with Image.open(path) as im:
        if im.size != (1548, 818):
            raise ValueError("Recalibrate pixel coordinates for this version")
        r, g, b = np.asarray(im.convert("RGB"), dtype=float).transpose(2, 0, 1)
    # Only the left panel has the unannotated orange series.
    distances = distance_transform_edt(~((r-g > 32) & (g-b > 12) & (r > 150)))
    for seed in [2027, 2026, 42]:
        x, y = scatter(seed).T
        px = np.rint(190 + 535*x).astype(int)
        py = np.rint(360 - 255*y).astype(int)
        valid = (py >= 152) & (py < 716) & (px > 163) & (px < 752)
        d = distances[py[valid], px[valid]]
        print("seed, rho, in-frame, within 3px, total", seed,
              spearmanr(x, y).statistic, len(d), sum(d <= 3), len(x))


def self_test(root):
    data = scatter(2027)
    spec = dict(train=110, tolerance=[1e-8, 1e-8],
                fixed=dict(mode="scatter", x_dist="uniform", trend="linear"),
                grid=dict(rng=["legacy", "modern"], seed=[42, 2026, 2027]))
    np.savetxt(root / "xy", data, delimiter=",")
    (root / "spec").write_text(json.dumps(spec))
    cli("replay.py", root / "xy", root / "spec", root / "result")
    stats = json.loads((root / "result/internal.json").read_text())
    assert not stats["outside_rows"] and stats["parameters"]["seed"] == 2027
    np.testing.assert_allclose(stats["coefficients"]["y"], [0.3, -1.2, 0.25])
    data[-1, 1] += 0.01
    assert evaluate(data, spec)[0]["outside_rows"] == [183]
    assert evaluate(scatter(99), spec)[0]["outside_rows"]
    t = np.arange(100.)
    rng = np.random.default_rng(12)
    rng.random(10)
    y = 2 - 3*np.exp(-t/18) + 0.2*rng.standard_normal(100)
    for i in range(1, len(y)):
        y[i] = .85*y[i-1] + .15*y[i]
    cfg = dict(train=65, tolerance=[1e-8]*2,
               fixed=dict(mode="curve", rng="modern", prefix=[["uniform", 10]],
                          trend="exp", filter="ema", filter_target="all"),
               grid=dict(tau=[16, 18], seed=[11, 12, 13], weight=[.8, .85]))
    fit, _ = evaluate(np.column_stack((t, y)), cfg)
    assert not fit["outside_rows"] and fit["parameters"]["tau"] == 18
    copy, _ = evaluate(np.column_stack((t, y*13/11, y)),
                       dict(train=60, tolerance=[1e-8]*2, fixed=dict(mode="copy")))
    assert not copy["outside_rows"]
    np.testing.assert_allclose(copy["coefficients"]["y"], [0, 13/11], atol=1e-10)

    assert mean_check(dict(cells=["1.0", "1.1"], mean="1.1"))["gap"] == "0"
    assert mean_check(dict(cells=["1.0", "3.0"], weights=["1", "3"], mean="2.5"))["gap"] == "0"
    example = [dict(op="mean", id="A", cells=["1.00", "3.00"], mean="2.50")]
    (root / "input").write_text(json.dumps(example))
    cli("tables.py", root / "input", root / "out")
    assert json.loads((root / "out").read_text())["results"][0]["gap"] == "49/100"
    pair = paired(dict(source=["70.0", "63.0"], observed=["50.0", "43.0"],
                       keys=["a", "b"], direction="max", ours=["55.0", "42.9"]))
    assert pair["compatible_offset"] and [c["strict_flip"] for c in pair["cells"]] == [True, False]

    doc = pdf.open()
    page = doc.new_page()
    page.draw_polyline([(10, 20), (30, 40), (50, 25)])
    page.draw_circle((70, 90), 4)
    doc.save(root / "probe.pdf")
    doc.close()
    cli("extract.py", root / "probe.pdf", "1", root / "probe")
    with (root / "probe/points.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert [float(r["x"]) for r in rows if r["kind"] == "line"] == [10, 30, 50]
    assert any(r["kind"] == "bbox" and abs(float(r["y"])-90) < .001 for r in rows)
    print("Offline checks passed")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    with tempfile.TemporaryDirectory() as directory:
        self_test(Path(directory))
    if len(sys.argv) == 2:
        raster(Path(sys.argv[1]))
