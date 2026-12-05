# 生理光學抽題上限交接

分支 `physopt-fewer-q` 在 `E:\NEWTEST\physopt-fewer-q-wt`。原始基準 `main` 為 `961dc90`，前一版實作為 `e31f32e`。使用者已更正範圍，本版只對 u6～u12 限題。

- 正本在 `content/learn/physopt/*.json`。u1～u5 已移除前一版新增的設定，五個 JSON 與 main 無差異，沿用原題數。u6～u12 的單元設定 `practiceLimit: 8`，七堂既有「國考重點總複習」在課程層覆寫為 15。
- `js/learn.js` 沿用前一版的做法。首次進實戰時依原 `qids`、`pick.n`、`checks` 建立各段候選題，同課共用上限。抽到的題維持來源段落，候選不足則全出。當輪重載沿用抽題，重開才重抽。已開始的舊存檔保留題單與位置，下一輪套用上限。戰鬥與結算採實抽與實答題數。
- `tools/build.py` 驗證上限為正整數。已重建 `data/learn.js`，並在 `index.html` 將該資料腳本的快取版本更新至 212。題庫 5,598 題與既有候選題 ID 完整保留。
- 嚴格建置與 73 項既有回歸均通過。Edge 離線實測 u5 l1 為 3 題，等於 main 的 2 題抽題加 1 題自編題。u8 l1 實戰 8 題、u12 l9 國考總複習 15 題，全對均為 S、三星。證據在 `.workers/report/physopt-fewer-q.md`，可用 `.workers/physopt-fewer-q-qa.cjs` 重跑。
- 下一步由 Claude 驗收分支。未逐課做瀏覽器通關，未測實機 iPad 與 3D 動畫。
