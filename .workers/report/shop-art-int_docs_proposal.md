# CLAUDE.md 修改提案（shop-art-int）

位置：CLAUDE.md「## 背景商店與營地布置、彈珠模式要登入（2026-10-30，v163）」那一節的最後（「- QA：`tools/decor-qa/check.cjs`…」這一條之後）新增一條。

原文：（無，新增）

新文：

- **第二批新圖（2026-12-06，v215）**：背景商店新增 8 個場景（金稻梯田、紅樹林水道、赭岩峽谷、河畔水磨坊、雨後溫室、蘆葦湖畔各商店 300；極光石陣 SR 商店 500；曜日熔金宮 SSR 商店 800，**不放卡池，既有三個卡池機率不變**）、8 件物件（依系列自動進卡池；N／R 的木屋森林學院可直購）、寵物小屋 8 隻手繪新夥伴（葉葉、泡泡、粉粉、栗栗 N；小紅、圍圍 R；翠翠 SR；曜曜 SSR，解鎖 80～240 魂晶，能力沿用既有夥伴：`C.PETS` 的 `ability`＋`C.petAbility`，`Run.petIs` 依能力判斷）。新夥伴的原色＝手繪圖（`pet.img`），不能換色、不能戴配件。
  - 素材：Codex 高解析原稿在 `.workers/shop-art/raw/`（約 36 MB，不進 git），`python tools/shop-art/convert.py` 轉成既有像素規格（物件 4×、≤24 色、留 2 格；場景 512×128 邏輯 3×、≤128 色、四時段由同一張圖調色；寵物 60×60 邏輯 4×、≤32 色，idle1／blink／sleep 由待機圖程式衍生，眼睛位置人工標在 `EYES`）→ `python tools/shop-art/register.py` → `python tools/decor_text.py && python tools/decor_data.py`。中文名稱介紹正本仍在 `tools/decor_text.py`。逐張規範檢查 `python tools/shop-art/spec_check.py` → `.workers/shop-art/spec_check.md`。
  - 動畫（純 CSS，`css/decor.css`「第二批動畫」）：manifest 場景 `fx`（motes／mist／dust／drops／aurora／sun）＝營地與商店縮圖的特效層（`DECOR.sceneFx`），有 fx 的場景背景慢速推鏡漂移；物件 `anim`（sway／bob／sparkle）；抽獎結果所有獎品浮動、SR 紫光掃過、SSR 金色光芒旋轉＋星星；手繪新夥伴呼吸＋既有換格眨眼與跳動、SR／SSR 閃光光暈。`prefers-reduced-motion` 全部關閉。
  - QA：`tools/shop-art/shots.cjs`（file://、1100／390px，25 項，截圖 `.workers/shop-art/shots/`）。`tools/decor-qa/check.cjs` 的場景數量斷言已改成 16／17；390px 的「布置營地被公告視窗擋住」失敗在 d7d5500 原版就存在。
