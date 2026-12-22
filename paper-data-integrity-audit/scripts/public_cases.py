"""Replicate SRI public evidence panels. Results are calibration only."""
import argparse
import hashlib
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

from tables import mean_check
from verify_examples import raster


def curve_check(image, dest):
    with Image.open(image) as im:
        if im.size != (2412, 820):
            raise ValueError("Recalibrate axes for this source version")
        rgb = np.asarray(im.convert("RGB"), dtype=float)
    print("Curve source SHA256", hashlib.sha256(image.read_bytes()).hexdigest())
    r, g, b = rgb.transpose(2, 0, 1)
    # Independent axis calibration using ticks 0,2000 and 10,50 in the left crop.
    step = np.arange(41) * 50
    px = np.rint(188.5 + 954 * step / 2000).astype(int)
    gray = (np.ptp(rgb, axis=2) < 15) & (r > 115) & (r < 185)
    blue = (b-r > 70) & (g-r > 45) & (b > 180)
    green = (g-r > 65) & (g-b > 15) & (r < 95)
    orange = (r-g > 75) & (g-b > 35) & (b < 100)
    recipes = [(gray, 14, 620), (blue, 21, 500), (green, 18, 540), (orange, 32.6, 260)]
    for seed, (mask, amplitude, tau) in enumerate(recipes, 1):
        mask[:, 1190:] = False
        if not mask.any():
            raise ValueError("colour mask empty")
        distance = distance_transform_edt(~mask)
        baseline = 12 + amplitude * (-np.expm1(-step/tau))
        columns = [step, px]
        for trial in (seed, seed + 4):
            predicted = baseline + 0.3 * np.random.RandomState(trial).standard_normal(len(step))
            py = np.rint(670 - (predicted - 10) * 516 / 40).astype(int)
            error = distance[py, px]
            print("series, seed, median pixel distance, <=2px, total",
                  seed, trial, round(float(np.median(error)), 3), sum(error <= 2), len(step))
            columns.extend([predicted, py, error])
        np.savetxt(dest / f"reconstruction-{seed}.csv", np.column_stack(columns),
                   delimiter=",", header="step,px,y,py,distance,control_y,control_py,control_distance")


def table_check():
    # Manual transcription of the final three complete rows in the SRI Table 2 crop.
    rows = [
        ("EvolveR", "43.5 63.4 44.6 38.2 42.0 15.6 54.4", "43.1"),
        ("SkillRL", "45.9 61.2 45.9 43.9 39.9 17.2 45.6", "45.5"),
        ("SAPO", "48.4 62.9 46.7 45.0 45.2 18.3 46.4", "47.8"),
    ]
    for name, raw, reported in rows:
        values = raw.split()
        bounds = mean_check(dict(cells=values, mean=reported))
        print(name, "printed", reported, "mean", np.mean(list(map(float, values))), bounds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("curve_webp", type=Path)
    parser.add_argument("scatter_webp", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    args.dest.mkdir(parents=True, exist_ok=False)
    curve_check(args.curve_webp, args.dest)
    raster(args.scatter_webp)
    table_check()
