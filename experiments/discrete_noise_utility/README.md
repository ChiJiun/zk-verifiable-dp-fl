# 較小隱私預算下的準確率（模擬）

以 `actual_multiround_halo2` 的 4 維訓練規則，模擬不同雜訊參數 `k` 與客戶端數的最終準確率。

- 訓練規則、資料分布、量化單位與中心化二項式雜訊沿用 `halo2_verifiable_randomness/src/federated.rs`；亂數產生器不同，因此個別軌跡不能和證明實驗逐一對照。
- `epsilon` 由 `discrete_noise_accounting` 的 PLD 會計器計算（10 輪、`delta = 1e-5`、客戶端層級替換相鄰）。驗證者看得到每一份含噪更新，所以 `epsilon` 不隨客戶端數改變。
- 每個設定 50 組種子。

```bash
python experiments/discrete_noise_utility/run_utility_sweep.py
```

## 限制

- 只模擬理想機制，不產生證明；資料為合成資料。
- 目前的電路只支援 `k = 16`。每座標需要 `2k` 個位元，`k >= 128` 超過單一 255 位元域元素，需要修改電路；`k = 128`、`256` 的 `epsilon` 也因此未計入域低位元的取樣偏差。
- 適用非適應性組合，與報告的隱私會計相同。
