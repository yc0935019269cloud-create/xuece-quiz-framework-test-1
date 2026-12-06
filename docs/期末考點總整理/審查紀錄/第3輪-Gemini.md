結論：未發現錯誤

## 第 2 輪 3 筆修正與後續小修確認

1. **紅綠測試表與 109 生特 10 詳解（`tools/final-exam-qa/src/31-u11.json`，l5 第 11、12 步）**：已改為「紅綠中間的參考焦點偏前／偏後」，與同課第 13 步、`lab/physopt/final-b.html` s3（步驟、例題 1 與例題 2）及 `60-cram.json` 一致。
2. **干涉 recap 條件（`tools/final-exam-qa/src/21-u6.json`，l2 第 17 步）**：已補「（Δφ 為總相位差；起初同相且無反射反轉時 Δφ ＝ 2πΔL/λ）」，與同課第 10 步及 `60-cram.json` 第 4 步、recap 一致。
3. **K12-4 出處（`tools/final-exam-qa/src/41-u12.json`，l6 第 18 步）**：已精簡為「出處：考試資訊報告 單元十二名詞清單」，不再引用唯一來源未列的兩個額外時間戳，與 `考點清單.md` K12-4、`final-c.html` s2 一致。
4. **其他小修**：`31-u11.json`、`51-geo.json`、`60-cram.json`、`lab/physopt/final-b.html`、`lab/physopt/final-d.html` 全部 25 處 `δ ≈ (n − 1)A` 均統一標明薄稜鏡近似；`10-info.json` G5 單位鐵則已清楚區分距離用公尺、算出結果為 D。

## 我實際核對過的範圍

- **文字課原稿 8 份**：`10-info.json`、`21-u6.json`、`22-u7u8.json`、`23-u9.json`、`31-u11.json`、`41-u12.json`、`51-geo.json`、`60-cram.json`（共 59 道例題、51 道檢核題、35 個實戰 `qids`），JSON 解析與全部檢核題答案索引／字母／數值皆無誤。
- **3D 互動頁 4 份**：`lab/physopt/final-a.html`、`final-b.html`、`final-c.html`、`final-d.html`（共 19 格、38 道例題、19 個 `compute` 函式與 `data-set` 參數），文字、公式、必背表與算式皆一致。
- **考點覆蓋與逐字稿出處**：比對 `.workers/review/考試資訊.md` 全文與 12 個檔案的全部逐字稿時間戳（異常時間戳 0 筆），未發現遺漏會考點、誤標不考項目或缺乏依據的老師引述。
- **題庫原題一致性與實戰題號**：以 Python 比對全部 97 道例題（文字 59＋HTML 38）及 35 個實戰 `qids` 與 `content/bank/physopt/`（1,474 題），缺題 0 筆、答案字母不符 0 筆、選項文字差異 0 筆。
- **獨立驗算**：以 Python 重新驗算全部計算題、檢核題與必背表數值（涵蓋單元六～十二與幾何光學 52 組獨立算式斷言），全數通過。

## 沒核對到的部分

- 未以瀏覽器實際開啟 3D 頁面或檢查 `LAB-CSS`／`LAB-CORE` 共用程式與繪圖外觀。
- 未回聽原始課堂錄音，亦未查外部國考原卷 PDF（官方答案以專案 `content/bank/physopt/` 為準）。
