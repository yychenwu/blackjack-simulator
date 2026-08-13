# 21點策略模擬器

Basic Strategy 練習工具 + 投注系統 Monte Carlo 比較，用來驗證「投注系統能否改變期望值」這個問題（答案：不能，只能調整波動與破產風險）。

## 啟動方式

```bash
cd blackjack-simulator
streamlit run app.py
```

瀏覽器開啟 http://localhost:8501

## 功能

| Tab | 內容 |
|-----|------|
| 🎯 策略練習 | 隨機發一手 2 張牌 + 莊家明牌，選擇 Hit/Stand/Double/Split/Surrender，即時對照 Basic Strategy 正解，記錄正確率與最近 10 題 |
| 📊 投注系統比較 | 設定初始本金、基本注、模擬手數/場數後執行 Monte Carlo，比較 Flat / Martingale / Paroli / D'Alembert 的平均資金曲線、破產率、最大回撤 |

## 規則設定（v1 固定，未開放調整）

- 6 副牌牌靴，切牌深度 75%
- 莊家 Soft 17 停牌（S17）
- Blackjack 賠 3:2
- 允許 Double（含 Double After Split）
- 僅可分牌一次（不可重新分牌）
- 允許 Late Surrender（僅限未分牌的原始 2 張牌，輸一半下注額）

策略表為使用者提供版本（含 Surrender），與最常見公開版本相比，部分對子（如 9,9／8,8／A,A）與軟牌（如 A,7 vs 2、A,8 vs 6）的判定不同。

**Monte Carlo 驗證結果（1000 萬手，6 副牌/S17/DAS）：**
- 採用此表的投降規則：House Edge ≈ 0.461%
- 強制不投降（其餘規則不變）：House Edge ≈ 0.331%

投降本應是純選擇權（只會在比其他動作更差時才用），理論上不該讓 House Edge 上升。這代表表中部分投降格（Hard 12-16、(7,7)/(8,8) vs T/A 等）對這組規則（6 副牌/S17/DAS）並非真正最優，較可能是針對其他規則組合（如 H17 或單副牌）校準的版本。**此為已知特性，依使用者決定保留原表不調整。**

## 模組結構

- `cards.py` — 牌靴（Shoe）、手牌（Hand）邏輯
- `strategy.py` — Basic Strategy 表（硬牌／軟牌／對子）+ `get_action()`
- `betting_systems.py` — Flat / Martingale / Paroli / D'Alembert 投注系統
- `simulator.py` — 單手牌局流程 + Monte Carlo 模擬引擎
- `app.py` — Streamlit UI

## 已知範圍限制

- 策略練習目前只測試「起手決策」（2 張牌時的判斷），不含補牌後的後續決策
- 不含算牌（Card Counting）與規則變化比較（如 H17、牌副數對 House Edge 的影響），後續可擴充
- 投降只允許在原始（未分牌）2 張牌的第一個動作，分牌後的子手不可投降（符合多數賭場規則）
- 投注系統的輸/贏判定以單次下注的淨結果正負號簡化處理，分牌後多手的混合結果（一勝一負）視為淨額計算

## 安裝依賴

```bash
pip install -r requirements.txt
```
