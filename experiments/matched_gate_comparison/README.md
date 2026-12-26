# 同一批更新上的證明閘比較

在同一組 4 維數值上比較兩種證明閘：只驗證範數與加性關係的 EZKL 電路，以及驗證秘密雜訊生成的 Halo2 電路。

- Halo2 執行檔以固定的 `q_clipped = [1, -1, 0, 1]` 產生證明並公開 `q_noisy`；程式由兩者相減得到雜訊，再把同一組數值交給 EZKL 電路。
- 兩種證明交錯執行：偶數序的種子先跑 Halo2，奇數序的種子在 EZKL 之後再跑一次 Halo2 並採用該次時間。
- EZKL 端的五種提交（誠實、保留證明但替換向量、未加雜訊、每座標 ±10^6 的雜訊、重送先前的提交）都由實際證明判定。
- Halo2 端的對應證據取自 `actual_multiround_halo2/results_committed` 的探測紀錄，以及 `cargo test --release` 的測試結果。

## 執行方式

```bash
cargo build --release --locked --manifest-path experiments/halo2_verifiable_randomness/Cargo.toml
cargo test --release --locked --manifest-path experiments/halo2_verifiable_randomness/Cargo.toml > halo2_tests.log
python experiments/matched_gate_comparison/run_matched_comparison.py --halo2-binary <執行檔路徑> --halo2-test-log halo2_tests.log
```

## 限制

- 兩者的證明系統不同（EZKL 用 KZG，Halo2 線用 IPA），證明大小的差異不能只歸因於電路內容。
- 執行時同一台電腦另有其他工作，`results/summary.json` 的時間只供檢查，不作為成本數字。
- EZKL 電路代表「只檢查範數與加性關係」的做法，不是任何已發表系統的重現。
- EZKL 閘接受重送，是因為它的公開陳述不含輪次與挑戰；若伺服器另外記錄已收過的證明，可擋下原樣重送，但無法擋下以相同數值重新產生的證明。
