"""Accuracy of the four-parameter FL prototype under smaller privacy budgets (simulation, no proofs).

The training rule, data distribution, quantization and centered-binomial noise follow
halo2_verifiable_randomness/src/federated.rs; the random generator differs, so individual
trajectories are not comparable with the proof runs. Epsilon comes from the PLD accountant for
replace-one adjacency at client level and does not depend on the number of clients, because the
verifier sees every individual noisy update.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

import numpy as np
from scipy.stats import t as student_t

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "discrete_noise_accounting"))
from centered_binomial_accountant import account  # noqa: E402

UNIT, ROUNDS, DIM, SAMPLES, TEST = 0.1, 10, 4, 64, 512


def dataset(rng, shifts, count):
    clients = len(shifts)
    x = np.concatenate([rng.uniform(-1, 1, (clients, count, 3)), np.ones((clients, count, 1))], axis=2)
    x[:, :, 0] += np.asarray(shifts)[:, None] * 0.35
    return x, (x[:, :, 0] - 0.8 * x[:, :, 1] + 0.5 * x[:, :, 2] > 0).astype(float)


def updates(model, x, y):
    local = np.repeat(model[None], len(x), axis=0)
    for _ in range(2):
        logit = np.clip(np.einsum("cni,ci->cn", x, local), -30, 30)
        local = local - 0.5 * np.einsum("cn,cni->ci", 1 / (1 + np.exp(-logit)) - y, x) / x.shape[1]
    return np.clip(np.round((local - model) / UNIT), -1, 1)


def final_accuracy(seed, clients, k):
    data_rng = np.random.default_rng([seed, 0])
    noise_rng = np.random.default_rng([seed, 1])
    x, y = dataset(data_rng, np.arange(clients) % 3 - 1, SAMPLES)
    x_test, y_test = dataset(data_rng, [0], TEST)  # the prototype tests on unshifted data
    model = np.zeros(DIM)
    for _ in range(ROUNDS):
        q = updates(model, x, y)
        if k:
            q = q + noise_rng.binomial(2 * k, 0.5, q.shape) - k
        model = model + UNIT * q.mean(axis=0)
    return float((((x_test @ model) > 0) == y_test).mean())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--k", type=int, nargs="+", default=[16, 32, 64, 128, 256])
    parser.add_argument("--clients", type=int, nargs="+", default=[3, 10, 30, 100, 300])
    parser.add_argument("--seeds", type=int, default=50)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "results" / "summary.json")
    args = parser.parse_args()
    budgets = {}
    for k in args.k:
        # 2k bits per coordinate no longer fit one 255-bit field element for k >= 128, so the field sampling bias
        # is only included up to k = 64; larger k is accounted for ideal bits.
        budgets[k] = account(k=k, integer_shift=2, dimension=DIM, rounds=ROUNDS, target_delta=1e-5,
                             grid_step=0.002, numerical_guard=1e-10).epsilon_upper if k <= 64 else ideal_epsilon(k)
    rows = []
    for clients in args.clients:
        for k in [0, *args.k]:
            values = [final_accuracy(seed, clients, k) for seed in range(args.seeds)]
            half = student_t.ppf(0.975, len(values) - 1) * statistics.stdev(values) / len(values) ** 0.5
            rows.append({"clients": clients, "k": k or None, "epsilon_upper": budgets.get(k), "seeds": args.seeds,
                         "accuracy_mean": statistics.fmean(values), "ci95_half_width": half,
                         "accuracy_min": min(values), "accuracy_max": max(values)})
            print(rows[-1], flush=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({
        "delta": 1e-5, "rounds": ROUNDS, "dimension": DIM, "quantization_unit": UNIT,
        "scope": "simulation of the ideal mechanism; no proofs; synthetic data; non-adaptive composition",
        "rows": rows}, indent=2) + "\n", encoding="utf-8")


def ideal_epsilon(k):
    from centered_binomial_accountant import ComposedPrivacyProfile
    return ComposedPrivacyProfile(k=k, shift=2, compositions=DIM * ROUNDS).epsilon_for_delta(1e-5)


if __name__ == "__main__":
    main()
