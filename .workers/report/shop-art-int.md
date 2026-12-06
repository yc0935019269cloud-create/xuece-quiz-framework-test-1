結果：三區各新增 8（背景商店場景 8、抽獎物件 8、寵物小屋夥伴 8），24 張全部轉成現有規範（24/24 符合，不需 Codex 重畫），CSS 動畫上線，已 commit 到 shop-art-batch2（v215，未 push／未合併）。
證據：遊戲內 QA tools/shop-art/shots.cjs 25/25；decor-qa 170 過 1 敗（390px 公告視窗擋點擊，d7d5500 原版同樣失敗）；layer 39/39；pet-skins 24/24；check_decor_assets 0 錯；build --strict exit 0。截圖 .workers/shop-art/shots/（shop-scenes、gacha-reveal、pet-house、camp-sunpalace、camp-aurora，各含 -390）。
未驗：實機 iPad／手機、真人目測動畫手感、雲端同步往返（依卡片不碰）；AI-Brain 索引未跑（在 worktree 外）。

- 規範出處與逐張檢查表：.workers/shop-art/spec_check.md（出處：docs/背景商店設計.md、tools/check_decor_assets.py、tools/decor_scene_assets.py、docs/寵物造型.md、assets/pets/manifest.json、CLAUDE.md）。
- 修正方式（tools/shop-art/convert.py，原稿備份 .workers/shop-art/raw/ 36 MB 未進 git）：裁內容、縮成邏輯像素、二值透明、減色、整數倍放大；場景 3:1→4:1、四時段用調色產生；場景 id 去底線（scene_rice_terraces→scene_terraces、aurora_ruins→aurora、sun_palace→sunpalace）；寵物 idle1／blink／sleep 由待機圖衍生（眼睛人工標點）。
- 註冊：manifest＋decor_text＋設計文件表（register.py）；物件依系列自動進三個卡池（機率規則不變，SSR 平分多一件）；新夥伴能力沿用既有（C.petAbility），存檔格式不變（只多新 id 鍵）。
- 動畫：場景特效層（光塵／霧／風沙／水珠／SR 極光／SSR 金光）＋背景漂移；物件搖／浮／閃光；抽獎浮動＋SR 光掃＋SSR 光芒星星；夥伴呼吸＋眨眼換格＋跳動，SR／SSR 閃光光暈。
- 順手修：新夥伴衣櫃開啟當機（skinInfo 空值）、舊 decor.js 相容（DECOR.sceneFx 檢查）。
- 測試改動：decor-qa 三個寫死的場景數 8／9 改成 16／17（其餘斷言未動），改前輸出 .workers/shop-art/qa/decor-check.before.txt、原版基準 decor-check.baseline-HEAD.txt。
- 需使用者決定：①曜日熔金宮 SSR 我放商店直購 800、不進卡池（避免動既有卡池機率），要改成抽獎限定嗎？②新夥伴解鎖價 80～240 與能力對應（例：曜曜＝烈烈火焰傷害）是否 OK？③四時段為調色非重畫，是否要 Codex 重畫？
- CLAUDE.md 修改提案：.workers/report/shop-art-int_docs_proposal.md。
