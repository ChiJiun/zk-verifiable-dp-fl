# Actual multi-round Halo2 experiment

This closes the gap between a fixed-vector standalone proof and an actual proof
for every update in a small, explicitly bounded FL trajectory.

## Protocol and predeclared experiment

- Five seeds: 42, 52, 62, 72, 82; three clients; ten synchronous rounds.
- Public synthetic binary data: 64 records/client and 512 test records. Three
  features and one bias give exactly four coordinates. Client feature shifts
  introduce heterogeneity, not a natural-client benchmark.
- Two full-batch local logistic steps, learning rate 0.5. Update divided by 0.1,
  rounded and clipped coordinatewise to {-1,0,1}, satisfying C²=4. This is a
  deliberately restricted quantizer, not full-precision FedAvg.
- Setup-time OS-random secret per client; fresh OS-random salt/challenge per
  update. Update commitment precedes challenge generation. Context binds client,
  round, canonical model digest, nonce, challenge and update commitment.
- One key setup per trajectory. Every update gets an actual IPA proof and
  verification; only accepted updates enter uniform aggregation.
- Control A trains without noise on the same data/initialization. Control B
  aggregates exactly the same noisy vectors without the gate. Control B is an
  arithmetic equivalence check, not independently timed training or an attack trial.
- Seven probes/update: duplicate, client/round/model substitution, noisy-vector
  tamper, corrupted proof and retry after failure. Duplicate uses the consumed
  live ticket. Other probes use isolated ticket copies, not seven independently
  poisoned training trajectories. No claim of adaptive attack defense.
- One release per (client, round). After each accepted update the run asks once
  more for a challenge and once more for a client commitment for the same round;
  both must be refused, and `audit_report` requires one refusal of each kind per
  update. Both parties are simulated in one process.
- Every proof and public statement is saved. A separate invocation regenerates
  the verification key from the witness-free circuit, verifies all saved proofs,
  checks setup commitments/model context, and reconstructs the model chain.
  Three negative saved-artifact tests must fail.

## Run

Use a new output directory. The runner refuses overwrites and partial restarts.
Fresh secrets mean new proofs and noisy accuracy on repeated runs: seeds determine
data, not keys. Resume requires identical source hashes/configuration and complete
seed artifacts.

```powershell
python -m unittest discover -s experiments/actual_multiround_halo2 -p "test*.py" -v
python experiments/actual_multiround_halo2/run_experiment.py --output-dir experiments/actual_multiround_halo2/my-run
python experiments/actual_multiround_halo2/privacy_boundary.py --output-dir experiments/actual_multiround_halo2/my-privacy
python experiments/actual_multiround_halo2/build_report.py --results-dir experiments/actual_multiround_halo2/my-run
python experiments/actual_multiround_halo2/verify_artifacts.py --results-dir experiments/actual_multiround_halo2/my-run
```

`build_report.py` also rewrites `hackmd_update.md`. To write only the hash manifest:

```powershell
python experiments/actual_multiround_halo2/build_report.py --results-dir experiments/actual_multiround_halo2/my-run --manifest-only
```

Standalone disk verification (repository root):

```powershell
cargo run --release --manifest-path experiments/halo2_verifiable_randomness/Cargo.toml -- --verify-federated experiments/actual_multiround_halo2/my-run/seed_42/run.json
```

CI runs a 2-client/2-round instance on Windows and Linux. A configured workflow
is not successful execution evidence until its actual run completes.

## Privacy interpretation

`privacy_boundary.py` evaluates ideal independent binomial mechanisms, using
exact rational support mismatch and conservative scalar basic composition. It
enumerates both allowed scalar shifts, with 70-digit Decimal evaluation and a
positive margin; this is not a verified interval-arithmetic numerical library.

The earlier PLD epsilon=28.840669 is retained as the existing accountant's
fixed-profile result. Basic composition is a looser bound, not increased measured
leakage or a replacement assertion about that PLD calculation. Justifying its
tight bound for adaptive training needs a reviewed dominating-pair argument.

Timing, clean-control accuracy and commitments are research diagnostics. This
experiment does not certify DP for their complete joint transcript. That requires
review of commitment hiding, PRF/ZK simulation and advantage accounting,
adaptivity, finite-field bias transfer and timing side channels. Local-training
provenance, selective-abort and collusion guarantees are absent.

The hypothetical 385/1,991-dimensional extensions retain coordinate range +/-1
and k=16 with independent noise. Their support floors are not privacy budgets
for production_scaling models, which use different ranges/noise units.

Composition reference: Dwork and Roth, *The Algorithmic Foundations of
Differential Privacy*, §3.5 and Appendix B:
https://www.cis.upenn.edu/~aaroth/Papers/privacybook.pdf

## Results and failure history

`results/seed_42` is the initial pilot: 30 live proofs passed, but disk model-chain
reconstruction initially failed because default JSON float parsing changed one
ULP. It is excluded from the successful matrix. After enabling serde_json
`float_roundtrip`, all 30 pilot proofs and the model chain independently passed.
`results_roundtrip` is a fresh five-seed matrix after that fix. The regression
checks bit-for-bit serialization; no approximate model-hash tolerance was added.

`results_committed` repeats the five-seed matrix from committed code. Its
`hardware_manifest.json` records `git_head` `811accf` and an empty
`git_status_at_start`. The runner creates its output directory before it reads
the Git status, so the run wrote to a directory outside the repository and the
result was copied in afterwards. The run adds the one-release checks: 150 repeat
challenge requests and 150 repeat client commitments, all refused. All 150 proofs
verify and re-verify from disk, and all 1,050 probes are rejected. Secrets, salts
and challenges are fresh, so proofs and noisy accuracy differ from
`results_roundtrip` (noisy final accuracy 0.7457 ± 0.1404 here, 0.8309 ± 0.0989
there; the noise-free control is 0.9441 ± 0.0148 in both).

Do not use this run's timings as cost figures. The machine was running other work:
mean proving time fell from 17.2 s for the first seed to 5.0 s for the last. The
report's table, figure and cost numbers still use `results_roundtrip`.

The recorded source hashes of `src/main.rs`, `src/federated.rs` and
`run_experiment.py` equal the SHA-256 of their Git blobs at `811accf`. `Cargo.toml`
and `Cargo.lock` were CRLF checkouts; their hashes equal the blobs after removing
carriage returns. `artifact_sha256.json` was written with
`build_report.py --manifest-only`.

Evidence includes proofs, run.json, disk-verification logs, negative-check logs,
seed-level metrics, hardware/binary/source hashes and, for `results_roundtrip`, a plot. CIs use complete
seeded trajectories as independent units. Five-seed accuracy is descriptive and
does not establish population utility or production readiness.

Result directories use `-text` Git attributes so JSON/Markdown newline conversion
does not break their artifact hashes on another OS. Source hashes in each run
describe the working-copy bytes at execution time; Git HEAD/dirty state is also
recorded. For `results_roundtrip`, the proof/circuit code was first checked in at
commit `f2ca1cf`; the run began before that source commit, so source hashes are
that run's primary code provenance, not the base HEAD value alone.

Known provenance gap (found in the 2026-11-16 review): of the five source hashes in
`results_roundtrip/config.json`, `src/main.rs`, `src/federated.rs`, `Cargo.lock` and
`run_experiment.py` match the files as checked in up to commit `a7ecb46`, but
`Cargo.toml` does not. Commit `811accf` later changed `src/main.rs`,
`src/federated.rs` and `run_experiment.py` (dishonest-prover tests and the
one-release rule); the hashes of those versions are in
`results_committed/config.json`.
`hardware_manifest.json` records `Cargo.toml` as modified and uncommitted when the run
started (`git_status_at_start`). The only committed change to `Cargo.toml` between
`dfa4428` and `f2ca1cf` is enabling serde_json `float_roundtrip`, which this run
requires; neither committed version (LF or CRLF) reproduces the recorded hash, so the
exact bytes used at run time cannot be recovered. Because `Cargo.lock` matches, the
resolved dependency versions are the same, but the feature flags and release-profile
settings used at run time cannot be confirmed from the recorded hashes. The recorded hashes are left unchanged.
