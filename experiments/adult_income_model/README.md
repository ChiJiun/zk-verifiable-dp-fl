# Adult Income model - UCI 資料集 + 自己的模型

## 目標
✅ UCI Adult Income 資料處理  
✅ 切分成 `K=3` clients，作為後續 FL baseline 輸入  
✅ 訓練線性模型  
✅ 匯出 ONNX  
✅ gen-settings → compile → setup → prove → verify

## 執行步驟

### 1. 資料準備
從專案根目錄：

```bash
python experiments/adult_income_model/data_preprocessing.py
```

或先進入資料夾：

```bash
conda activate zkml
cd experiments/adult_income_model
python data_preprocessing.py
```

這一步除了完成前處理，也建議同步輸出後續聯邦學習需要的 client split。

### 2. 訓練模型
從專案根目錄：

```bash
python experiments/adult_income_model/train_model_simple.py
```

或先進入資料夾：

```bash
python train_model_simple.py
```

### 3. EZKL Pipeline
從專案根目錄：

```bash
python experiments/adult_income_model/ezkl_pipeline.py
```

或先進入資料夾：

```bash
python ezkl_pipeline.py
```

## 預期輸出

- `data/processed/` - 處理後的訓練/測試資料
- `data/clients/` - 切分後的 `K=3` client 資料
- `models/adult_income_model.onnx` - 匯出的模型
- `results/pk.key` / `vk.key` - 密鑰
- `results/proof.json` - 證明

## 成果記錄

- [x] 資料集大小: **45,222 筆** (UCI Adult Income 48,842 筆，移除缺值後)
- [x] 特徵數: **9** (age, education_num, capital_gain, capital_loss, hours_per_week, 以及 workclass、marital-status、occupation、sex 的編碼)
- [x] 模型準確率: **81.58%** (測試集；多數類比例 75.21%)
- [x] Proof 大小: **11.84 KB**
- [x] 驗證結果: ✅ **通過**

## 證明的意義

### 🔐 技術成就
這個 11.84 KB 的證明檔案 ([proof.json](results/proof.json)) 代表：
1. **單筆推論**: 證明對一筆測試資料的線性模型推論依電路計算；不證明模型的訓練過程、訓練資料或準確率
2. **輸入可見性**: 輸入與模型參數為 private，只公開輸出
3. **防篡改**: 修改證明或其公開值會導致驗證失敗
4. **驗證所需檔案**: 驗證需要產生該證明時的驗證金鑰、settings 與 SRS，不需要重新訓練。`*.key` 與 `*.srs` 不納入版控，因此已提交的 `proof.json` 不能只靠 repo 驗證；重跑 `ezkl_pipeline.py` 會產生新的金鑰與證明
5. **SRS 來源**: 以 `ezkl.gen_srs`（logrows 17）在單機產生的測試用 SRS，不是公開儀式的結果，不可用於正式部署

### 🎯 研究價值
本週實驗建立了 VDP-FL 計畫的技術基礎：
- ✅ 證明 EZKL 可以處理真實資料集（非 demo 數據）
- ✅ 驗證線性模型在 ZKML 框架下的可行性
- ✅ 為 FedAvg baseline 的 FL 模擬器預先準備 `K=3` client split 規格
- ✅ 為 the quantization and baseline-visualization modules 的 scale parameter 實驗建立 baseline
- ✅ 為後續聯邦學習整合提供可驗證性基礎

### 📊 向教授報告重點
- **從 demo 到實戰**: minimal EZKL demo 使用範例模型，Adult Income model 完成真實資料集處理
- **證明範圍**: 以約 45K 筆資料訓練的線性模型，對單筆推論產生 ZK 證明
- **下一步明確**: quantization scale sweep 將測試不同 scale parameters，研究準確率與證明時間的權衡

## 關鍵學習

### ⚠️ EZKL 模型限制
- EZKL 10.2.7 **不支援** Sigmoid/ReLU 等激活函數
- 必須使用純 Linear 模型 (無激活函數)
- 訓練時使用 BCEWithLogitsLoss (內含 sigmoid)，但匯出時只含線性層

### 🛠️ API 參數修正
- `input.json` 格式: 單一樣本包裝為 `{"input_data": [單個數據列表]}`
- `gen_witness()` 使用 keyword 參數: `data=`, `model=`, `output=`
- `prove()` 需指定 `proof_type="single"`
- SRS 檔案可跨專案共用

### 📁 檔案結構
```
adult_income_model/
├── data/
│   ├── raw/
│   │   └── adult_raw.csv           # 原始 UCI 資料
│   ├── clients/
│   │   ├── client_0_X.npy
│   │   ├── client_0_y.npy
│   │   ├── client_1_X.npy
│   │   ├── client_1_y.npy
│   │   ├── client_2_X.npy
│   │   ├── client_2_y.npy
│   │   └── metadata.json           # client 資料分配摘要
│   └── processed/
│       ├── X_train.npy (36,177筆)
│       ├── X_test.npy (9,045筆)
│       ├── y_train.npy
│       └── y_test.npy
├── models/
│   └── adult_income_model.onnx     # 訓練完成模型
├── src/
│   ├── settings.json               # EZKL 設定
│   ├── network.ezkl                # 編譯後電路
│   └── kzg.srs                     # KZG commitment 參數
├── results/
│   ├── proof.json (11.84 KB)       # 零知識證明
│   ├── vk.key                      # 驗證金鑰
│   └── pk.key                      # 證明金鑰
├── data_preprocessing.py
├── train_model_simple.py           # 最終可用版本
└── ezkl_pipeline.py                # 自動化 EZKL 流程
```
