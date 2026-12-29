"""Redraw the four result figures of the final report from saved experiment results.

No experiment is re-run: every value is read from the result files under
``experiments/``. Labels use the terms defined in the report.

Usage (from the repository root):
    python docs/nstc/final-report/figures/make_figures.py
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import t

FIG_DIR = Path(__file__).resolve().parent
REPO = FIG_DIR.parents[3]
EXP = REPO / "experiments"

plt.rcParams.update(
    {
        "font.size": 10,
        "axes.titlesize": 10.5,
        "axes.labelsize": 9.5,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "legend.fontsize": 8.5,
        "savefig.dpi": 300,
    }
)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def save(fig: plt.Figure, name: str) -> None:
    fig.savefig(FIG_DIR / name, bbox_inches="tight")
    plt.close(fig)


def privacy_utility_frontier() -> None:
    base = EXP / "gaussian_privacy_accounting" / "results"
    summary = read_csv(base / "privacy_utility_summary.csv")
    targets = [r for r in read_csv(base / "target_noise_requirements.csv") if r["adjacency"] == "replace_one"]
    fig, axes = plt.subplots(1, 3, figsize=(8.2, 2.7))
    for dataset in sorted({r["dataset"] for r in summary}):
        rows = sorted((r for r in summary if r["dataset"] == dataset), key=lambda r: float(r["conditional_replace_epsilon"]))
        label = dataset.capitalize()
        axes[0].plot([float(r["conditional_replace_epsilon"]) for r in rows], [float(r["dp_fl_retention"]) for r in rows], marker="o", markersize=3, label=label)
        axes[1].plot([float(r["noise_multiplier"]) for r in rows], [float(r["dp_final_mean"]) for r in rows], marker="o", markersize=3, label=label)
    axes[0].axhline(0.9, color="black", linestyle="--", linewidth=0.8, label="90% threshold")
    axes[0].set(xscale="log", title="Privacy-utility frontier", xlabel=r"$\varepsilon$ (client-level replacement)", ylabel="Accuracy retention")
    axes[1].set(xscale="log", title="Accuracy vs. noise multiplier", xlabel="Noise multiplier", ylabel="Final accuracy with noise")
    for rounds in sorted({int(r["rounds"]) for r in targets}):
        rows = sorted((r for r in targets if int(r["rounds"]) == rounds), key=lambda r: float(r["target_epsilon"]))
        axes[2].plot([float(r["target_epsilon"]) for r in rows], [float(r["required_raw_noise_multiplier"]) for r in rows], marker="o", markersize=3, label=f"{rounds} rounds")
    axes[2].set(xscale="log", yscale="log", title=r"Noise needed for target $\varepsilon$", xlabel=r"Target $\varepsilon$", ylabel="Required noise multiplier")
    for axis in axes:
        axis.grid(alpha=0.25)
        axis.legend()
    fig.tight_layout()
    save(fig, "privacy_utility_frontier.png")


def threat_matrix() -> None:
    rows = read_csv(EXP / "multiround_threat_matrix" / "results" / "threat_summary.csv")
    attacks = ["relation_tamper", "clip_bypass", "replay", "zero_noise", "bounded_sign_flip"]
    attack_labels = ["Relation\ntamper", "Clip\nbypass", "Replay", "Zero\nnoise", "Bounded\nsign flip"]
    policies = [
        ("ungated", "Ungated", "#757575"),
        ("current_vdp_gate", "Current gate", "#EF6C00"),
        ("strengthened_vdp_gate", "Strengthened gate (simulated)", "#2E7D32"),
    ]
    x = np.arange(len(attacks))
    width = 0.26
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.1))
    for index, (key, label, color) in enumerate(policies):
        selected = [next(r for r in rows if r["attack"] == a and r["policy"] == key) for a in attacks]
        offset = (index - 1) * width
        axes[0].bar(x + offset, [float(r["clean_retention_mean"]) for r in selected], width, label=label, color=color)
        axes[1].bar(x + offset, [float(r["attacker_acceptance_rate_mean"]) for r in selected], width, label=label, color=color)
    axes[0].axhline(0.9, linestyle="--", color="#C62828", linewidth=0.9, label="90% reference")
    axes[0].set(title="Clean retention", ylabel="Clean retention")
    axes[1].set(title="Malicious update acceptance", ylabel="Acceptance rate", ylim=(0, 1.05))
    for axis in axes:
        axis.set_xticks(x, attack_labels)
        axis.grid(axis="y", alpha=0.25)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.06))
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    save(fig, "threat_matrix.png")


def multiround_halo2() -> None:
    base = EXP / "actual_multiround_halo2" / "results_roundtrip"
    config = json.loads((base / "config.json").read_text(encoding="utf-8"))
    runs = [json.loads((base / f"seed_{seed}" / "run.json").read_text(encoding="utf-8")) for seed in config["seeds"]]
    measurements = json.loads((base / "seed_measurements.json").read_text(encoding="utf-8"))
    n = len(runs)
    rounds = np.arange(1, config["rounds"] + 1)
    fig, axes = plt.subplots(1, 3, figsize=(8.2, 2.8), gridspec_kw={"width_ratios": [1.15, 1, 1]})
    for field, label, color in [
        ("proof_gated_accuracy", "Proof-gated, with noise", "#2563eb"),
        ("quantized_no_noise_accuracy", "Quantized, no noise", "#475569"),
    ]:
        values = np.array([[r[field] for r in run["trajectory"]] for run in runs])
        mean = values.mean(axis=0)
        ci = t.ppf(0.975, n - 1) * values.std(axis=0, ddof=1) / np.sqrt(n)
        axes[0].plot(rounds, mean, label=label, color=color, marker="o", markersize=2.5)
        axes[0].fill_between(rounds, np.clip(mean - ci, 0, 1), np.clip(mean + ci, 0, 1), color=color, alpha=0.13)
    axes[0].set(xlabel="Round", ylabel="Test accuracy (synthetic data)", ylim=(0, 1), title="Training with actual proofs")
    axes[0].legend(loc="lower right")
    x = np.arange(n)
    axes[1].bar(x - 0.2, [r["prove_mean_seconds"] for r in measurements], width=0.4, label="Prove", color="#2563eb")
    axes[1].bar(x + 0.2, [r["verify_mean_seconds"] for r in measurements], width=0.4, label="Verify", color="#14b8a6")
    axes[1].set(xticks=x, xticklabels=config["seeds"], xlabel="Seed", ylabel="Seconds per update", title="Proving and verification time")
    axes[1].legend()
    probes = [
        ("duplicate_submission", "Replay"),
        ("client_swap", "Client swap"),
        ("round_swap", "Round swap"),
        ("model_swap", "Model swap"),
        ("noisy_update_tamper", "Noisy-update tamper"),
        ("corrupt_proof", "Corrupted proof"),
        ("retry_after_failure", "Retry after failure"),
    ]
    counts = [sum(p["attack"] == key and p["gate"] != "accepted" for run in runs for p in run["probes"]) for key, _ in probes]
    totals = [sum(p["attack"] == key for run in runs for p in run["probes"]) for key, _ in probes]
    axes[2].barh([label for _, label in probes], counts, color="#14b8a6")
    for i, (count, total) in enumerate(zip(counts, totals)):
        axes[2].text(count * 0.97, i, f"{count}/{total}", ha="right", va="center", fontsize=8.5, color="white")
    axes[2].invert_yaxis()
    axes[2].set(xlabel="Rejected probes", title="Negative probes rejected")
    for axis in axes:
        axis.spines[["top", "right"]].set_visible(False)
        axis.grid(axis="y", alpha=0.15)
        axis.set_axisbelow(True)
    fig.tight_layout()
    save(fig, "multiround_halo2.png")


def ci95(row: dict, std_key: str) -> float:
    n = int(row["runs"])
    return float(t.ppf(0.975, n - 1) * float(row[std_key]) / np.sqrt(n))


def zk_cost_scaling() -> None:
    rows = read_csv(EXP / "zk_cost_scaling" / "results" / "zk_cost_scaling_summary.csv")
    labels = [f"{r['dataset'].capitalize()}\n(d={r['vector_dim']})" for r in rows]
    positions = np.arange(len(rows))
    fig, axes = plt.subplots(1, 3, figsize=(8.2, 2.6))
    axes[0].errorbar(positions, [float(r["prove_sec_mean"]) for r in rows], yerr=[ci95(r, "prove_sec_std") for r in rows], marker="o", markersize=3, capsize=3, color="#1565C0")
    axes[0].set(title="EZKL proving time", ylabel="Seconds (mean ± 95% CI)")
    axes[1].errorbar(positions, [float(r["pipeline_peak_rss_mib_mean"]) for r in rows], yerr=[ci95(r, "pipeline_peak_rss_mib_std") for r in rows], marker="o", markersize=3, capsize=3, color="#D84315")
    axes[1].set(title="Peak RSS of the full run", ylabel="MiB (mean ± 95% CI)")
    width = 0.36
    axes[2].bar(positions - width / 2, [float(r["update_payload_bytes_mean"]) / 1024 for r in rows], width, label="Update only", color="#43A047")
    axes[2].bar(positions + width / 2, [float(r["s2_payload_bytes_mean"]) / 1024 for r in rows], width, label="Update + proof + audit data", color="#7E57C2")
    top = max(float(r["s2_payload_bytes_mean"]) for r in rows) / 1024
    axes[2].set(title="Communication payload", ylabel="KiB per client update", ylim=(0, top * 1.45))
    axes[2].legend(loc="upper left")
    for axis in axes:
        axis.set_xticks(positions, labels)
        axis.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    save(fig, "zk_cost_scaling.png")


def main() -> None:
    privacy_utility_frontier()
    threat_matrix()
    multiround_halo2()
    zk_cost_scaling()


if __name__ == "__main__":
    main()
