"""Same-update comparison of a constraint-only EZKL gate and the Halo2 secret-noise gate.

For every seed the Halo2 binary proves one four-dimensional update with q_clipped fixed to
[1, -1, 0, 1] and publishes q_noisy. The implied noise q_noisy - q_clipped is then given to an EZKL
circuit that checks only the squared norm and the additive relation, so the acceptance results are
about the same numbers. The order of the two provers alternates by seed to balance background load:
on odd-indexed seeds the Halo2 timing comes from a second proof whose noise differs. The Halo2 secret,
salt and challenge come from OsRng, so a seed does not reproduce q_noisy.

The EZKL gate also receives four dishonest submissions, each judged from a real proof. They are not
sent to the Halo2 gate; the matching Halo2 evidence is the probe record of the committed multi-round run and the circuit test suite.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import ezkl
import torch
from scipy.stats import t as student_t

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from proof_gated_round import ezkl_roles as roles  # noqa: E402
from proof_gated_round.gate import decode_public_statement  # noqa: E402

DIM = 4
CLIP_SQ = 4
Q_CLIPPED = [1, -1, 0, 1]
OVERSIZED = [10**6, -(10**6), 10**6, -(10**6)]


class ConstraintOnly(torch.nn.Module):
    def forward(self, packed):
        clipped, noise, noisy = packed[:, :DIM], packed[:, DIM:2 * DIM], packed[:, 2 * DIM:]
        clip = torch.sum(clipped * clipped, dim=1, keepdim=True)
        gap = torch.sum((noisy - (clipped + noise)) ** 2, dim=1, keepdim=True)
        return torch.cat([clip, gap], dim=1), noisy


def artifact(clipped, noise):
    noisy = [a + b for a, b in zip(clipped, noise)]
    return {"witness": {"q_clipped": clipped, "q_noise": noise, "q_noisy": noisy}}


def prove(server, case, out):
    return roles.prove(server / "network.ezkl", server / "pk.key", server / "kzg.srs", case, out)["prove_seconds"]


def judge(server, proof_path, submitted):
    check = roles.verify(server, proof_path)
    settings = json.loads((server / "settings.json").read_text(encoding="utf-8"))
    proof = json.loads(proof_path.read_text(encoding="utf-8"))
    statement = decode_public_statement(proof, settings)
    clip, gap, noisy = statement.clip_sum_sq, statement.relation_sum_sq, list(statement.q_noisy)
    accepted = check["verified"] and clip <= CLIP_SQ and gap == 0 and noisy == list(submitted)
    return bool(accepted), check["verify_seconds"], len(bytes.fromhex(proof["hex_proof"].removeprefix("0x")))


def interval(values):
    half = student_t.ppf(0.975, len(values) - 1) * statistics.stdev(values) / len(values) ** 0.5
    return {"mean": statistics.fmean(values), "ci95_half_width": half, "min": min(values), "max": max(values)}


def halo2_evidence(test_log):
    probes = {}
    for path in sorted((ROOT / "actual_multiround_halo2" / "results_committed").glob("seed_*/run.json")):
        for probe in json.loads(path.read_text(encoding="utf-8"))["probes"]:
            entry = probes.setdefault(probe["attack"], {"submitted": 0, "accepted": 0})
            entry["submitted"] += 1
            entry["accepted"] += probe["gate"] == "accepted"
    tests = dict(re.findall(r"^test (\S+) \.\.\. (\w+)$", test_log.read_text(encoding="utf-8"), re.M))
    if not probes or not tests or set(tests.values()) != {"ok"}:
        raise ValueError("missing probe records, or the test log is empty or has failures")
    return {"multi_round_probes": probes, "circuit_tests": tests}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--halo2-binary", type=Path, required=True)
    parser.add_argument("--halo2-test-log", type=Path, required=True, help="output of cargo test --release")
    parser.add_argument("--seeds", type=int, nargs="+", default=list(range(42, 52)))
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "results" / "summary.json")
    args = parser.parse_args()
    evidence = halo2_evidence(args.halo2_test_log)
    rows, cases = [], {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        roles.PACKED_DIM = 3 * DIM
        started = time.perf_counter()
        roles.build_setup(ConstraintOnly(), tmp / "server")
        ezkl_setup = time.perf_counter() - started
        server = tmp / "server"
        previous = None
        for index, seed in enumerate(args.seeds):
            def run_halo2(repeat):
                out = tmp / f"halo2_{seed}_{repeat}.json"
                subprocess.run([str(args.halo2_binary), str(out), str(seed)], check=True, capture_output=True)
                report = json.loads(out.read_text(encoding="utf-8"))
                assert report["proof_verified"] and report["dimension"] == DIM
                return report

            # EZKL needs the published q_noisy, so on odd seeds a second Halo2 proof runs after EZKL.
            source = run_halo2(0)
            noise = [a - b for a, b in zip(source["q_noisy"], Q_CLIPPED)]
            honest = artifact(Q_CLIPPED, noise)
            out = tmp / f"ezkl_{seed}"
            ezkl_prove = prove(server, honest, out)
            accepted, ezkl_verify, ezkl_bytes = judge(server, out / "proof.json", source["q_noisy"])
            halo2 = source if index % 2 == 0 else run_halo2(1)
            submissions = {"honest": accepted}
            swapped = [source["q_noisy"][0] + 1, *source["q_noisy"][1:]]
            submissions["proof_kept_vector_replaced"] = judge(server, out / "proof.json", swapped)[0]
            for name, clipped, bad_noise in (
                ("no_noise_added", Q_CLIPPED, [0] * DIM),
                ("oversized_noise", [0] * DIM, OVERSIZED),
            ):
                bad = artifact(clipped, bad_noise)
                prove(server, bad, tmp / f"{name}_{seed}")
                submissions[name] = judge(server, tmp / f"{name}_{seed}" / "proof.json", bad["witness"]["q_noisy"])[0]
            if previous:
                submissions["earlier_submission_resent"] = judge(server, *previous)[0]
            previous = (out / "proof.json", source["q_noisy"])
            for name, result in submissions.items():
                entry = cases.setdefault(name, {"submitted": 0, "accepted": 0})
                entry["submitted"] += 1
                entry["accepted"] += result
            rows.append({
                "seed": seed, "q_noisy": source["q_noisy"], "halo2_timed_after_ezkl": index % 2 == 1,
                "ezkl_prove_seconds": ezkl_prove, "ezkl_verify_seconds": ezkl_verify, "ezkl_proof_bytes": ezkl_bytes,
                "halo2_prove_seconds": halo2["prove_seconds"], "halo2_verify_seconds": halo2["verify_seconds"],
                "halo2_proof_bytes": halo2["proof_bytes"], "halo2_keygen_seconds": halo2["keygen_seconds"],
                "submissions": submissions,
            })
            print(f"seed={seed} ezkl={ezkl_prove:.3f}s halo2={halo2['prove_seconds']:.3f}s {submissions}", flush=True)
        settings = json.loads((server / "settings.json").read_text(encoding="utf-8"))
    metrics = {key: interval([row[key] for row in rows]) for key in (
        "ezkl_prove_seconds", "ezkl_verify_seconds", "halo2_prove_seconds", "halo2_verify_seconds", "halo2_keygen_seconds")}
    metrics["prove_ratio_halo2_over_ezkl"] = interval([r["halo2_prove_seconds"] / r["ezkl_prove_seconds"] for r in rows])
    summary = {
        "dimension": DIM, "q_clipped": Q_CLIPPED, "seeds": args.seeds,
        "scope": "honest submissions use the same four-dimensional numbers in both circuits; dishonest submissions were sent to the EZKL gate only; "
                 "halo2_timed_after_ezkl rows take their Halo2 timing from a second proof with different noise; q_noisy is not reproducible from the seed; "
                 "different proof systems (EZKL KZG, Zcash Halo2 IPA); not a reproduction of any published system",
        "environment": {"platform": platform.platform(), "cpu_count": os.cpu_count(), "ezkl": ezkl.__version__,
                        "torch": torch.__version__},
        "ezkl_setup_seconds_including_onnx_export": ezkl_setup, "ezkl_rows": settings["num_rows"],
        "ezkl_logrows": settings["run_args"]["logrows"], "halo2_circuit_k": source["circuit_k"],
        "metrics": metrics, "ezkl_gate_submissions": cases, "halo2_gate_evidence": evidence, "rows": rows,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"metrics": metrics, "ezkl": cases, "probes": evidence["multi_round_probes"]}, indent=1))


if __name__ == "__main__":
    main()
