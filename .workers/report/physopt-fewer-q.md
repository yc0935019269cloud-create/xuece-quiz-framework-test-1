# 生理光學學習模式抽題驗證

基準為主專案 `main` 的 `961dc90`。實作與驗證都在 `physopt-fewer-q` 的獨立 worktree。

| 驗證 | 結果 |
| --- | --- |
| `python tools/build.py --strict`、`python tools/build.py --check --strict` | 皆 exit 0。791 個題本、5,598 題、163 個單元，失敗 0。仍有既有眼解剖生理學覆蓋提醒。 |
| 生成資料與基準比對 | 5,598 題逐欄一致。163 個單元移除本次新增的 `practiceLimit` 後逐欄一致。u1～u12 均有 8 題設定，7 堂國考總複習覆寫為 15。 |
| Edge／Playwright `file://`，第八單元 l1 | 實戰 8 題。從課頭全答對，檢核與實戰合計 13/13，魔王作答 2 題並通關，結算 S、三星。 |
| Edge／Playwright `file://`，第十二單元 l9 國考總複習 | 同一輪兩段抽 5＋10 題，共 15 題且無重複。從課頭全答對，檢核與實戰合計 21/21，魔王作答 2 題並通關，結算 S、三星。 |
| 分段、短題池、續玩 | 第六單元 l5 兩段合計 3＋5＝8 題。第七單元 l1 題池僅 4 題，3 題題庫題與 1 題自編題全出。第八單元另抽 7 次，每次 8 題且觀察到不同題組。重載保留當次抽題。舊存檔續玩仍在第 5／10 題。 |
| 非生理光學 | 眼解剖生理學 `retina-histo-physio/l4` 的實戰 31 題，題號與順序符合原教材。 |
| 既有回歸 | 跳頁 20/20，戰鬥條 30 項及 2 次攻擊，彈珠學習導覽 23/23。40 支正式 JS 通過語法檢查，`git diff --check` 通過。 |

可重跑 `node .workers/physopt-fewer-q-qa.cjs`。需要 Playwright 與本機 Edge，這次使用 `NODE_PATH=E:\NEWTEST\skull-atlas-3d\node_modules`。獨立瀏覽器 context 已還原 localStorage，新抽題的瀏覽器測試未出現頁面錯誤。既有測試輸出暫時導向工作目錄內的專用路徑。

未做所有生理光學課逐課瀏覽器通關、實機 iPad 或 3D 動畫測試。
