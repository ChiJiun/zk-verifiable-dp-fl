# canonical-witness analysis Canonical Witness Summary

- Honest canonical relations exact: 9/9
- Tampered canonical relations rejected: 9/9
- Honest clipping checks exact without slack: 7/9
- Honest clipping checks covered with observed slack: 9/9
- Max clipping slack needed: 7637
- Max clipping slack needed (ppm): 592.0
- Max gap between canonical integer witness and float-then-quantize witness: 1

Per-scale view:
- scale=100: clip_without_slack=3/3, max_slack=0, max_slack_ppm=0.0, canonical_float_gap=1
- scale=1000: clip_without_slack=2/3, max_slack=592, max_slack_ppm=592.0, canonical_float_gap=1
- scale=10000: clip_without_slack=2/3, max_slack=7637, max_slack_ppm=76.37, canonical_float_gap=1

Interpretation:
- Canonical quantized witnesses make the additive noise relation exact by construction.
- Tampered integer witnesses are still easy to reject with a single-coordinate perturbation.
- Clipping still needs a small explicit slack for borderline cases, but the observed relative slack shrinks as scale increases.