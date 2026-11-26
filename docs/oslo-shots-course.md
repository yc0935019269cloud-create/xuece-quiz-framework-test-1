# OSLO 課程（oslo-u1～u6）需要的實機截圖與短片清單

狀態（2026-11-25）：本課程目前所有圖都是**講義截圖裁切**（img/oslo/*.png，來源寫在每張卡的 img_source），**沒有任何一張是本工作線自己拍的 OSLO 實機截圖**。

- 工頭開工時（約 13:15）檢查 `C:\Program Files\Lambda Research Corporation`：不存在 → 依派工卡跳過實機截圖。
- 13:26 之後 OSLO EDU 26.10 被安裝（不是本工作線安裝的），而且同專案的「期末上機考」工作線（ox-live）被指定**獨占** OSLO 操作、負責 `img/oslo/live/` 與 `docs/oslo-shots.md`。為了不搶同一個 OSLO 視窗，本工作線沒有操作 OSLO，也不寫 `docs/oslo-shots.md`，改寫這份清單。
- ox-live 的工作說明也要求它實做講義平凸透鏡（EFL 應與講義第 23 頁一致）＋EFL 100／慧差 0 優化；它產出後，可直接拿下表的圖替換。

## 要換成實機圖的位置（檔名建議放 img/oslo/live/）

| 課程位置 | 目前圖 | 要拍的 OSLO 畫面（只截 OSLO 視窗本身） | 要核對的數字 |
|---|---|---|---|
| u1 l1「第一次打開」 | first-start、startup-option | 啟動後 Tip of the Day＋Get_startup_option | — |
| u1 l2「打開範例」 | database | Browse the lens library 清單＋點 Demo Triplet 後的 GW | Demo Triplet Efl 50.000541 |
| u1 l2「Tile Windows」「三大視窗」 | tile-windows、layout | Window → Tile Windows 之後整個版面 | — |
| u2 l2 步驟 1 | file-new | File → New Lens 對話框（Custom lens、3 個面） | — |
| u2 l2 步驟 2 | ebr-field | Ent beam radius 5、Field angle 20 填完 | — |
| u2 l2 步驟 3 | surf1-bk7 | 第 1 列 50／4／BK7＋Autodraw | Efl 96.749205 |
| u2 l2 步驟 4 | aperture-stop | 第 3 列孔徑選單 Aperture Stop (A) | 孔徑 10.290581／9.050250／4.346913 |
| u2 l2 步驟 5 | solve-menu | Solves → Axial ray height 選單與 Enter solve value 視窗（**Efl 要是正的**，講義原圖是 −96.75 的錯誤狀態） | AST 厚 84.112075 |
| u2 l2 步驟 6 | surface-control | Special → Surface Control → General → Drawn | — |
| u2 l2 步驟 7 | efl-check | 完成的 Surface Data 全表 | Efl 96.749205、IMS 35.213831 |
| u3 l1 | drawing-conditions、draw-image-srf | Lens Drawing Conditions（Image space rays = Image srf）＋畫到像面的 Autodraw | — |
| u3 l3 | slider-wheel | Slider-Wheel Design 設定＋Slider Window（Surf 2、Surf 4 的 CV） | — |
| u4 l1 | gen-error-fn、ocm-table | Generate Error Function → Aberration Operands 的 21 列 | — |
| u4 l2 | efl-variable、iterate-efl | Variables Data Editor（CV −0.1～0.1）、Iterate 對話框、TW 優化前後 | R₁ 51.680011、MIN ERROR 起點 3.250795 |
| u4 l3 | cma3-setup、iterate-both | OP10 CMA3＋第 2 面 TH 變數、Iterate 後 TW Seidel | 光欄 9.135802、AST 厚 88.227067、CMA3 ≈ 0 |
| u5 l1／l2 | ray-analysis、wavefront、spot、psf、mtf-freq、mtf-focus | **同一顆**優化後平凸透鏡的 Report Graphic、Wavefront、Spot、PSF、MTF（目前講義圖是另一顆 EFL 79.9 的鏡頭） | — |

標準答案數字都由 `tools/oslo-qa/verify_lecture.cjs` 算過、與講義截圖逐位一致；實機拍到的若不同，以實機為準並回報。

## 短片（2～4 段，無聲、各 < 3 MB）

課程目前沒有影片步驟，操作過程改由互動 HTML 呈現（Surface Data 練習器、優化遊樂場）。若之後要加影片，建議：
1. 平凸透鏡建模（File → New 到 Efl 96.749205，約 40 秒）
2. Solve 示範：改 R₁ 50 → 51.68，看 AST 厚度 84.11 → 87.36 自動跟著變（約 15 秒）
3. 優化：設 operands／變數 → Iterate → TW 結果（約 40 秒）
4. Slider-wheel：拖像面曲率，看軸外光斑變化（約 20 秒）

做法：ffmpeg 由連續 PrintWindow 截圖合成（`-c:v libx264 -crf 30 -an`），只截 OSLO 自己的視窗。
