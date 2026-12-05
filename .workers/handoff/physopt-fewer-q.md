# 生理光學抽題上限交接

分支 `physopt-fewer-q`，以 `main` 的 `961dc90` 為基準，worktree 位於 `E:\NEWTEST\physopt-fewer-q-wt`。

- 已完成 u1～u12。每個單元的 `content/learn/physopt/*.json` 設 `practiceLimit: 8`。u6～u12 的既有「國考重點總複習」在課程層覆寫為 15。u1～u5 沒有同名複習課。
- `js/learn.js` 首次進實戰時，依原 `qids`、`pick.n`、`checks` 建立各段候選題。整課共用上限、同一題號至多一次，抽到的題維持所在段落。候選不足則全出。抽題存在當輪進度，重載繼續，重開重抽。已開始的舊存檔保留當輪抽題與位置，下一輪套用上限。沒設定上限的課沿用原流程。
- 戰鬥段落用實抽數量計算精英血量與增援，結算沿用實際作答數。全對實測可通關。
- `tools/build.py` 驗證上限為正整數。已重建 `data/learn.js`，並在 `index.html` 更新兩支相關腳本的快取版本至 211。題庫 5,598 題及候選題 ID 完整保留。
- 嚴格建置、既有跳頁／戰鬥條／彈珠學習導覽均通過。Edge 離線實測 u8 實戰 8 題、u12 國考總複習 15 題，全對皆 S、三星。其他科抽驗 31 題維持原數。證據在 `.workers/report/physopt-fewer-q.md`，重跑入口為 `.workers/physopt-fewer-q-qa.cjs`。
- 下一步由 Claude 驗收分支。未做逐課瀏覽器通關、實機 iPad 或 3D 動畫測試。
