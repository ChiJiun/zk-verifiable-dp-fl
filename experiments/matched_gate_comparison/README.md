# 相同誠實更新上的證明閘比較

以同一組誠實的 4 維數值比較兩種證明閘：只驗證範數與加性關係的 EZKL 電路，以及驗證秘密雜訊生成的 Halo2 電路。

- Halo2 執行檔以固定的 `q_clipped = [1, -1, 0, 1]` 產生證明並公開 `q_noisy`；程式由兩者相減得到雜訊，再把同一組數值交給 EZKL 電路。
- 誠實提交的接受判定在兩邊用同一組數值。Halo2 端的 10/10 指證明通過驗證，沒有經過伺服器的 ticket 檢查。計時則交錯執行：偶數序的種子先跑 Halo2，奇數序的種子在 EZKL 之後再跑一次 Halo2 並採用該次時間；那一份證明的雜訊已不同。
- Halo2 的秘密、鹽值與挑戰取自作業系統亂數，種子只影響 nonce，因此用相同種子重跑不會得到相同的 `q_noisy`。
- EZKL 端的五種提交（誠實、保留證明但替換向量、未加雜訊、每座標 ±10^6 的雜訊、重送先前的提交）都由實際證明判定。未加雜訊與 ±10^6 兩種提交每次的數值都相同，10 次是同一案例的重複證明，不是 10 個獨立案例。
- Halo2 端沒有重送上述不誠實提交，對應的證據來自別處：
  - 替換向量與重送：`actual_multiround_halo2/results_committed` 的探測紀錄（各 150 次，更新內容不同）。
  - 未加雜訊：`cargo test --release` 的電路測試；7 類探測不含這一項。
  - 每座標 ±10^6：沒有直接測試，由電路的取樣範圍（雜訊絕對值不超過 16）推得。

## 執行方式

```bash
cargo build --release --locked --manifest-path experiments/halo2_verifiable_randomness/Cargo.toml
cargo test --release --locked --manifest-path experiments/halo2_verifiable_randomness/Cargo.toml > halo2_tests.log
python experiments/matched_gate_comparison/run_matched_comparison.py --halo2-binary <執行檔路徑> --halo2-test-log halo2_tests.log
```

## 限制

- 兩者的證明系統不同（EZKL 用 KZG，Halo2 線用 IPA），證明大小的差異不能只歸因於電路內容。
- 執行時同一台電腦另有其他工作，`results/summary.json` 的時間只供檢查，不作為成本數字。兩者的計時範圍也不同：EZKL 的證明時間不含 witness 產生，Halo2 則包含電路 synthesis。
- EZKL 電路代表「只檢查範數與加性關係」的做法，不是任何已發表系統的重現。
- 重送的差異不是電路本身造成的。Halo2 線重送的證明在密碼學上仍然有效，是由伺服器的一次性 ticket 拒絕；EZKL 閘沒有配置這種狀態。EZKL 閘若另外記錄已收過的證明，也能擋下原樣重送；但它的公開陳述不含輪次與挑戰，無法辨識以相同數值重新產生的證明。
