# 待貼到 CLAUDE.md 末尾的段落

（工頭要寫進 CLAUDE.md 時被「受保護的代理說明檔」審核擋下、無人回應，沒有寫入。使用者確認後把下面整段貼到 CLAUDE.md 最後即可。）

## 光學程式語言設計（OSLO EDU）（2026-11-25，v206）

- 新科目 `oslo`「光學程式語言設計」。單元 `content/learn/oslo/oslo-u1-start`～`u5-report` 與 `oslo-u6-project`（綜合實作）；題本 `content/bank/oslo/oslo-u1-q`～`u5-q`（72 題）。同資料夾的 `oslo-exam*`（期末上機考）是另一條工作線的，別混改。
- **不要直接改 `content/learn/oslo/oslo-u*.json`**：原稿在 `tools/oslo-qa/src/`，互動原稿在 `tools/oslo-qa/interactive/*.html`（共用光線追跡 `engine.js` 由 `/*ENGINE*/` 內嵌）。改完跑 `python tools/oslo-qa/assemble.py` 再 build；單檔互動另輸出 `tools/oslo-qa/dist/`。
- 圖：`python tools/oslo-qa/make_figs.py` 由 `E:\NEWTEST\oslo_work\pages`（講義渲染 PNG）裁切加紅框到 `img/oslo/`；intro-24 的最近檔案清單（含人名路徑）已裁掉。全是講義截圖，實機截圖待換（清單 `docs/oslo-shots-course.md`）。
- 驗算：`python tools/oslo-qa/verify_efl.py`（矩陣法／厚透鏡公式 vs engine.js）、`node tools/oslo-qa/verify_lecture.cjs`（講義 EFL、solve、孔徑、SA3、CMA3、優化後光欄 9.135802 逐位一致；BK7 要用 Sellmeier n_d=1.51680011 才會 6 位小數全對）。互動實測：`tools/oslo-qa/test_interactive.cjs`（含錯誤輸入，桌機＋390px）。
