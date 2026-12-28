# amichong Blender Pro

**v1.1.0** · [English](README.md) · [窗框範例](examples/README.md) · [重跑測試](CONTRIBUTING.md) · [授權與出處](THIRD_PARTY_NOTICES.md)

這套 Codex 技能協助你在 Blender 製作及檢查 UE5 靜態模型。新模型先用六視圖確認輪廓、尺寸和左右方向，等你同意該版素模後才細化。已有成品可以直接指定檢查或交付範圍。

## 用 Blender 製作日式石燈籠

**[開啟日式石燈籠互動教學（英文）](https://jacky4869.github.io/amichong-blender-pro/)** · [閱讀圖文教學（英文）](examples/stone-lantern.md)

| 參考圖 | 已確認的素模 | 蓮瓣浮雕 | 棚拍燈光 |
|:---:|:---:|:---:|:---:|
| ![AI 生成的日式石燈籠參考圖](examples/stone-lantern/reference.png) | ![正面有方窗、右側有圓窗的灰色素模](examples/stone-lantern/03-blockout.png) | ![雕出蓮瓣並裝上窗格的石燈籠](examples/stone-lantern/06-relief.png) | ![花崗岩與青苔表面，窗紙透出暖光](examples/stone-lantern/12-master.png) |

從一張白底參考圖到 Blender 最終渲染，依序查看 12 個製作階段。你可以先看素模六視圖，再從 8 組對照圖中任選一組，拖曳滑桿比較差異。試試[燈光修正前後對比](https://jacky4869.github.io/amichong-blender-pro/#compare-light)，看看光線調柔後，窗紙的纖維如何重新顯現。

圖文教學附有提示詞和量測數據。建模專案檔另行保存，未收錄在技能套件中。

[圖說和報告](references/multilingual-output.md)沿用你的語言，也可以為不同交付物分別指定。

## 窗框檢查

| 素模檢視 · 扣件在正面哪一側？ | 獨立窗框測試 · 倒角與布線是否清楚？ |
|:---:|:---:|
| ![右側有扣件的窗框素模](examples/06_three_quarter.png) | ![窗框截面 MatCap 與線框檢查](examples/trim-review.png) |

[查看六視圖確認單與 FBX 回讀數據](examples/README.md)。兩個示例均由 Blender 生成，分別測試素模方向與截面精度。

## 為什麼要做這個專案？

AI 輔助建模可以做出令人驚豔的 3D 模型，但要把模型用在遊戲裡，光看外觀還不夠。

美術人員需要掌握模型的比例、朝向、拓撲、UV 配置和材質，也要確保匯出前後的結果一致。

amichong Blender Pro 將這些需求整合進 Codex 的建模流程，讓創作者在關鍵階段做決定。

我們希望獨立遊戲開發者、技術美術人員和小型工作室都能輕鬆上手，看得懂 AI 做了哪些修改，也能預期每個階段的成果。

### 這套流程有什麼不同？

- 先從六個角度檢視素模，等你確認外型、比例和朝向後才細化。
- 確認紀錄對應到特定版本，後續修改會保留原件。
- 提供十項針對靜態網格的製作檢查。
- 隨附測試可以在本機重跑，無須額外的 API 金鑰。
- 報告、圖說和操作紀錄支援多種語言。
- 將現有的開源 Blender 工具整合到同一套 Codex 工作流程中。

我們希望減少重複的技術工作，讓創作者保有美術決策權。

## 安裝與使用

1. 建議使用實測版本 **Blender 5.3.0**。搭配支援技能的代理工具，透過獨立背景 Blender 或已設定且信任的 Blender MCP 操作。背景測試不需要 MCP、API 金鑰或額外安裝外掛。
2. 將 `amichong-blender-pro-v1.1.0.zip` 解壓到新的短路徑，也可以使用 Git 取得的副本。確認 [SKILL.md](SKILL.md)、`agents/`、`assets/`、`references/` 和 `scripts/` 在同一層。如果下載的是 GitHub 自動產生的原始碼壓縮檔，可將外層目錄改名為 `amichong-blender-pro`。
3. 在該資料夾開啟終端機。電腦有獨立 Python 時，先執行下方離線校驗。也能直接用 Blender 內建 Python 跑[背景測試](CONTRIBUTING.md)。
4. 初次試用可直接請代理讀取根目錄的 `SKILL.md`。要讓 Codex 在專案內找到它，可將整個資料夾放到專案的 `.agents/skills/amichong-blender-pro/`。保留其他安裝版本，避免覆蓋。若工具同時列出內附的子技能，請明確指定 **$amichong-blender-pro** 作為整合入口。
5. 用已存檔的副本開始。將預覽、確認紀錄和交付檔保存在專案裡。獨立背景程序看不到即時場景中未儲存的變更。

```sh
python -IB scripts/integration.py
```

預期結果為 **269 個來源檔、44 份指南、45 個 EL 工具和 18 個 Scenario 模組**。若校驗失敗，請從乾淨副本重新解壓。使用 Git 時保留隨附的 `.gitattributes`，以免換行轉換改變原始檔。

## 可以這樣下指令

> 用 $amichong-blender-pro 依參考圖做窗框素模。先給我正、背、左、右、頂和斜視圖，標出尺寸及正面方向，等我確認後再繼續。

> 用 $amichong-blender-pro 只檢查已存副本中的 SM_Wall，回報 UV 重疊、鏡像法線、材質槽和算入修改器後的三角面數。不要修改模型。

| 工作階段 | 適用範圍 |
|---|---|
| `blockout` | 製作灰色素模、量測、辨認方向並展示六視圖，停下來等你確認。 |
| `detail` | 只細化你已核准版本的獨立副本。輪廓或方向大改時重新確認。 |
| `inspect` | 檢查指定物件，回報異常，保留原狀。 |
| `delivery` | 限定既有成品的指定副本，依要求處理光照 UV、烘焙或靜態 FBX。 |

確認紀錄會對應特定版本。代理仍須查核你的實際回覆，不能以程式校驗或測試結果視為同意。

## 整合內容

| 來源 | 分工 |
|---|---|
| EL4CTEO v2.1.3 · 28 份指南 | Blender 操作、網格統計、UV 排版和匯出 |
| Scenario skills-v0.65.0 · 15 份指南 | 素模、硬表面檢視、烘焙和內嵌貼圖匯出 |
| Blender-Superskill · 1 份指南 | 計畫、製作過程和最終檢查驗證 |
| amichong 整合層 | 統一入口、分版確認、原件保護、指定物件範圍和十項專項檢查 |

[十項專項檢查](references/production.md)涵蓋 UV0 保護、獨立光照 UV、修改器結果、鏡像法線、主體與配件接觸、實際三角面數、FBX 回讀、共用材質與材質槽、烘焙輸出保護及 LOD 階層。進階用法見[來源索引](references/catalog.md)和[整合介面](references/integration.md)。操作指南以繁體中文撰寫，代理會沿用使用者的語言。

## 相容性及隱私

- 已在 Windows x64、Blender 5.3.0 及 Python 3.13 的環境驗證。測試使用獨立場景。其他作業系統、Blender 版本、即時 MCP 和 Unreal Editor 匯入尚未實測。部分預覽需要可用的圖形環境。
- `check_export` 會重設整個場景，只能在可丟棄的獨立背景 Blender 使用。FBX 需要內嵌最新貼圖時，請對符合條件的靜態網格副本使用 `export_with_images`，另行比對回讀像素。幾何正常仍可能讀到舊圖。
- 隨附測試使用合成物件，無須下載檔案或呼叫雲端。上游文件另有外部服務或啟動器等選用說明，啟用前請先檢查。連接的代理工具及 MCP 伺服器另有各自的資料處理方式。
- 回報問題前，請依[貢獻指南](CONTRIBUTING.md)排除專案場景、本機路徑、使用者確認原文、原始日誌及憑證。

## 授權

自製整合層、說明及合成範例採 [GPL-3.0-or-later](LICENSE)。三個上游專案保留原始 MIT 聲明與個別檔案條款。固定版本、作者與外掛範本宣告見[第三方授權](THIRD_PARTY_NOTICES.md)。另見[版本紀錄](CHANGELOG.md)。
