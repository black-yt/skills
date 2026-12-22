"""Bounded discovery and frozen holdout replay for one series or ordered scatter."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path

import numpy as np
from scipy.special import expit


def smooth(v, p):
    mode = p.get("filter", "none")
    if mode == "none":
        return v
    if mode in ("ema", "ar"):
        weight = float(p["weight"])
        if abs(weight) >= 1:
            raise ValueError("unstable filter")
        out = v.copy()
        for i in range(1, len(v)):
            gain = 1 - weight if mode == "ema" else 1
            out[i] = weight * out[i - 1] + gain * v[i]
        return out
    w = p["window"]
    if not 1 <= w <= len(v):
        raise ValueError("window")
    if mode == "rolling":
        return np.convolve(v, np.ones(w), "full")[:len(v)] / np.minimum(np.arange(len(v)) + 1, w)
    if mode == "same":
        return np.convolve(v, np.ones(w) / w, "same")
    raise ValueError(mode)


def trend(x, p):
    kind = p.get("trend", "constant")
    columns = [np.ones(len(x))]
    if kind == "linear":
        columns.append(x)
    elif kind == "exp":
        columns.append(np.exp(-x / p["tau"]))
    elif kind == "logistic":
        columns.append(expit((x - p["center"]) / p["tau"]))
    elif kind == "weibull":
        columns.append(np.exp(-(x / p["tau"]) ** p["shape"]))
    elif kind == "knots":
        columns.append(np.interp(x, p["knots"], p["levels"]))
    elif kind != "constant":
        raise ValueError(kind)
    if "period" in p:
        angle = x * 2 * np.pi / p["period"]
        columns.extend([np.sin(angle), np.cos(angle)])
    if "events" in p:
        columns.append(sum(np.exp(-0.5 * ((x - c) / p["width"]) ** 2) for c in p["events"]))
    return columns


def fit(columns, y, train):
    design = np.column_stack(columns)
    if not np.isfinite(design).all() or train < 3 * design.shape[1]:
        raise ValueError("invalid design or too few training points")
    coef, _, rank, singular = np.linalg.lstsq(design[:train], y[:train], rcond=None)
    if rank < len(columns) or singular[0] / singular[-1] > 1e10:
        raise ValueError("collinear design")
    return design @ coef, coef.tolist()


def draws(rng, kind, count):
    if kind == "normal":
        return rng.standard_normal(count)
    if kind == "uniform":
        return rng.random(count)
    raise ValueError(kind)


def check_parameters(p, columns):
    mode = p["mode"]
    if mode == "copy":
        if set(p) != {"mode"} or columns != 3:
            raise ValueError("copy needs x,y,source_y with no generation parameters")
        return
    if mode not in {"curve", "scatter"} or columns != 2:
        raise ValueError("curve and scatter require exactly x,y")
    allowed = {"mode", "rng", "seed", "prefix", "trend", "noise", "filter", "filter_target"}
    if mode == "scatter":
        allowed.add("x_dist")
    else:
        allowed.add("decay")
    allowed.update({"exp": ["tau"], "logistic": ["tau", "center"],
                    "weibull": ["tau", "shape"], "knots": ["knots", "levels"]
                    }.get(p.get("trend"), []))
    if "period" in p:
        allowed.add("period")
    if "events" in p:
        allowed.update(["events", "width"])
    if p.get("filter") in ("ema", "ar"):
        allowed.add("weight")
    if p.get("filter") in ("rolling", "same"):
        allowed.add("window")
    if set(p) - allowed:
        raise ValueError(f"unused parameters: {sorted(set(p) - allowed)}")
    if p.get("filter_target", "noise") not in ("noise", "all"):
        raise ValueError("unknown filter target")
    for key in ("tau", "width", "decay", "shape", "period"):
        if key in p and not p[key] > 0:
            raise ValueError(f"expected positive {key}")
    for kind, count in p.get("prefix", []):
        if not isinstance(count, int) or not 0 <= count <= 1000000:
            raise ValueError("invalid prefix length")


def predict(data, p, train):
    check_parameters(p, data.shape[1])
    x, y = data[:, 0], data[:, 1]
    n = len(y)
    coefficients = {}
    predicted_x = x
    if p["mode"] == "copy":
        predicted_y, coefficients["y"] = fit([np.ones(n), data[:, 2]], y, train)
    else:
        rng = {"legacy": np.random.RandomState, "modern": np.random.default_rng}[p["rng"]](p["seed"])
        for kind, count in p.get("prefix", []):
            draws(rng, kind, count)
        if p["mode"] == "scatter":
            log_x = p["x_dist"] == "lognormal"
            ux = draws(rng, "normal" if log_x else p["x_dist"], n)
            predicted_x, coefficients["x"] = fit([np.ones(n), ux], np.log(x) if log_x else x, train)
            if log_x:
                predicted_x = np.exp(predicted_x)
            noise = draws(rng, p.get("noise", "normal"), n)
            # Never condition validation predictions on the observed holdout abscissae.
            basis = trend(predicted_x, p)
        elif p["mode"] == "curve":
            noise = draws(rng, p.get("noise", "normal"), n)
            basis = trend(x, p)
        else:
            raise ValueError("unknown mode")
        if "decay" in p:
            noise *= np.exp(-x / p["decay"])
        if p.get("filter_target", "noise") == "all":
            basis = [smooth(v, p) for v in basis]
        predicted_y, coefficients["y"] = fit([*basis, smooth(noise, p)], y, train)
    return np.column_stack([predicted_x, predicted_y]), coefficients


def evaluate(data, spec):
    if data.ndim != 2 or data.shape[1] not in (2, 3) or not np.isfinite(data).all():
        raise ValueError("expected finite numeric rows")
    train = spec["train"]
    if not 12 <= train <= len(data) - 10:
        raise ValueError("need >=12 fit rows and >=10 frozen rows")
    tolerance = np.array(spec["tolerance"], float)
    if tolerance.shape != (2,) or not np.all(np.isfinite(tolerance) & (tolerance > 0)):
        raise ValueError("two positive absolute tolerances required")
    fixed = spec["fixed"]
    grid = spec.get("grid", {})
    if set(fixed) & set(grid):
        raise ValueError("duplicate parameters")
    if "mode" in grid:
        raise ValueError("compare one mode per run")
    if fixed["mode"] == "scatter" and ("decay" in fixed or "decay" in grid):
        raise ValueError("decay is defined for a fixed time grid only")
    scores = []
    for values in itertools.product(*grid.values()):
        p = {**fixed, **dict(zip(grid, values))}
        if len(scores) >= 50000:
            raise ValueError("narrow the search space")
        pred, _ = predict(data, p, train)
        error = (pred[:train] - data[:train, :2]) / tolerance
        score = float(np.sqrt(np.mean(error ** 2)))
        if not np.isfinite(score):
            raise ValueError("nonfinite score")
        scores.append((score, p))
    if not scores:
        raise ValueError("empty search")
    scores.sort(key=lambda pair: pair[0])
    best_score, best = scores[0]
    pred, coef = predict(data, best, train)
    error = pred - data[:, :2]
    test = error[train:]
    summary = dict(internal_only=True, train=train, trials=len(scores), parameters=best,
                   coefficients=coef, train_scaled_rms=best_score,
                   runners_up=scores[1:4], test_n=len(test),
                   test_rms=np.sqrt(np.mean(test ** 2, axis=0)).tolist(),
                   test_max=np.max(np.abs(test), axis=0).tolist(),
                   outside_rows=np.flatnonzero(np.any(abs(error) > tolerance, axis=1)).tolist(),
                   numpy=np.__version__)
    return summary, pred


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("spec", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    data = np.loadtxt(args.csv, delimiter=",", ndmin=2)
    spec = json.loads(args.spec.read_text())
    stats, pred = evaluate(data, spec)
    stats["sha256"] = [hashlib.sha256(f.read_bytes()).hexdigest() for f in (args.csv, args.spec)]
    payload = json.dumps(stats, indent=2, allow_nan=False)
    args.dest.mkdir(parents=True, exist_ok=False)
    np.savetxt(args.dest / "residuals.csv", np.column_stack([data[:, :2], pred, pred-data[:, :2]]),
               delimiter=",", header="x,y,fit_x,fit_y,dx,dy")
    (args.dest / "internal.json").write_text(payload)


if __name__ == "__main__":
    main()
