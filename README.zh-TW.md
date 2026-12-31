# amichong Blender Pro

**v1.7.0** · [English](README.md) · [窗框範例](examples/README.md) · [重跑測試](CONTRIBUTING.md) · [授權與出處](THIRD_PARTY_NOTICES.md)

用 Codex 在 Blender 製作 UE5 資產，檢查模型與角色動作。新模型先看六視圖，新動作先看關鍵姿勢和節奏，由你決定何時細化。已有資產可以直接指定檢查或匯出範圍。

## 日式石燈籠 · 同一張參考圖的兩次實作

**[開啟英文互動教學](https://jacky4869.github.io/amichong-blender-pro/)** · [閱讀英文圖文教學](examples/stone-lantern.md) · [回看 v01](https://jacky4869.github.io/amichong-blender-pro/v01.html)

| 生成參考圖 | v02 核准素模 | v01 白棚成品 | v02 白棚成品 |
|:---:|:---:|:---:|:---:|
| ![白底石燈籠參考圖](examples/stone-lantern/reference.png) | ![正面方窗、右側圓窗的素模](examples/stone-lantern/v02/00-approved.png) | ![同機位重拍的舊版石燈籠](examples/stone-lantern/v02/v01-studio.png) | ![修正基座、蓮座及和紙透光的新成品](examples/stone-lantern/v02/11-master.png) |

輪廓分數最高的素模，底座兩軸卻不等長。創作者最後選了正八角底座。從[素模試作](https://jacky4869.github.io/amichong-blender-pro/#inspect-05)開始，沿著核准素模到藍調夜景的 **13 個存檔階段與 9 組修正**，拖曳比較[和紙透光](https://jacky4869.github.io/amichong-blender-pro/#repair-08)或[白棚與夜景](https://jacky4869.github.io/amichong-blender-pro/#edition-09)。

兩版成品對同一參考圖的輪廓重疊率從 **v01 的 92.18%** 提高到 **v02 的 95.47%**。比較時使用同一機位，各自保留原本的布光。分數只反映單一視角的外框。這件燈籠是棚拍研究，仍有網格待複核項目。UE5 匯出流程另用測試物件驗證。

下載包保留兩版圖文教學和離線圖片，另可查看 [v01 原始教學](examples/stone-lantern-v01.md)及[早期燈光比較](https://jacky4869.github.io/amichong-blender-pro/#compare-light)。套件未收錄 Blender 工程檔。

[圖說和報告](references/multilingual-output.md)沿用你的語言，也可以為不同交付物分別指定。

### 同一座燈籠，五種石材做法

[拖曳比較五種材質](https://jacky4869.github.io/amichong-blender-pro/materials/) · [查看實拍修正近照](https://jacky4869.github.io/amichong-blender-pro/materials/#correction) · [圖文與測量方式](examples/stone-lantern-materials.md)

| 原程序材質 | 掃描花崗岩 | 實拍轉 PBR | 本機生成底色 | 掃描與局部修補 |
|:---:|:---:|:---:|:---:|:---:|
| ![原程序石材](examples/stone-lantern/materials/A-studio.png) | ![掃描](examples/stone-lantern/materials/B-studio.png) | ![實拍](examples/stone-lantern/materials/C-studio.png) | ![本機生成](examples/stone-lantern/materials/D-studio.png) | ![混合](examples/stone-lantern/materials/E-studio.png) |

切換主光和斜光，觀察蓮座及柱身。實拍版只調整底色，低頻亮度變化由 16.4% 降至 6.4%，疑似重複區塊由 20 對降到 14 對。天然礦物也會出現相近紋理。解壓縮後，使用瀏覽器開啟 [英文互動教學](examples/stone-lantern/index.html) 即可離線查看。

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

## v1.7.0 新增的離線工具

| 版本 | 可以做什麼 |
|---|---|
| [v1.5 動作](references/motion-lab.md) | 20 項工具與 10 項規範。檢查蒙皮權重、步態、落腳、關節與變形，使用同時間軸的互動報告核對修正。 |
| [v1.6 材質](references/material-lab.md) | 30 項功能、15 項自動檢查與 10 項規範。從照片製作平鋪 PBR、建立本機索引，檢查接縫、法線方向和光照殘留。 |
| [v1.7 OpenCV](references/vision-lab.md) | 30 項影像工具。校正照片與相機、比對輪廓、找相似紋理，標記局部變化及待複核的動作循環。 |

[安裝條件與驗證指令](references/offline-tools.md)。這些流程不需要額外服務、付費 API 或帳號。照片工具使用獨立 Python、NumPy 和 Pillow。OpenCV 另需明確指定已審查的環境和摘要。選用的本機 SDXL 推論需事先取得相容 CUDA 環境、權重與使用許可。均不自動下載。原有 Blender 流程可單獨使用。

## v1.4.0 跨品牌 GPU 算圖

Cycles 自動偵測 OptiX、CUDA、HIP、oneAPI 和 Metal 的可用裝置，也能指定一張 GPU。預覽、烘焙、動畫共用排程，大量作業先以小圖試算。每次改用 CPU 算圖都必須取得你對該工作的明確同意。

[算圖指南](references/render-resources.md) 說明選卡、顯存檢查、多語系報告和離線測試。顯存讀值因平台而異，無法核實指定預算時會暫停。Windows 上的 NVIDIA OptiX 和 CUDA 經過實機測試，HIP、oneAPI 和 Metal 以模擬裝置驗證。

## v1.3.0 的建模與動畫功能

v1.3.0 合併收錄先前開發的視覺工具與角色動作流程。數據能協助定位問題，外形和動作仍由創作者判斷。

| 項目 | 可執行的工作 |
|---|---|
| [建模與材質](references/visual-production.md) · 15 項 | 對位相機、比較輪廓、標示不可見區域及追蹤修正。檢查裝配和運動間隙，製作可重用的 PBR 材質，回讀 ORM 與法線方向，分燈比較或輸出轉台影片。 |
| [角色動作](references/character-motion.md) · 15 項 | 設定步態與關節範圍，用 IK 固定支撐腳、FK 回收腿部。檢查滑腳、突跳、循環、重心、握點、穿插和根骨移動，另開 Blender 程序回讀動畫 FBX。 |
| [靜態模型](references/production.md) · 10 項 | 保護 UV0，檢查修改器結果、材質與烘焙輸出，比對靜態 FBX 匯出及回讀結果。 |

## 安裝與使用

1. 建議使用實測版本 **Blender 5.3.0**。搭配支援技能的代理工具，透過獨立背景 Blender 或已設定且信任的 Blender MCP 操作。背景測試不需要 MCP、API 金鑰或額外安裝外掛。
2. 將 `amichong-blender-pro-v1.7.0.zip` 解壓到新的短路徑，也可以使用 Git 取得的副本。確認 [SKILL.md](SKILL.md)、`agents/`、`assets/`、`references/` 和 `scripts/` 在同一層。如果下載的是 GitHub 自動產生的原始碼壓縮檔，可將外層目錄改名為 `amichong-blender-pro`。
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

> 用 $amichong-blender-pro 在既有骨架的副本做一輪走路的關鍵姿勢。從三個角度展示腳掌接觸與根骨位移，等我確認姿勢和節奏後再細化。

> 在相同燈光下比較乾燥和風化石材。顯示同一個局部視角，列出改過的參數並保留兩份存檔。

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

- 隨附動作測試使用合成骨架，取樣前先檢查目前的 Action Slot。實際角色的權重、節奏及重定向需分別複核。間隙抽樣可能漏掉幀與幀之間的碰撞。Blender 的 FBX 回讀不能證明 Unreal Engine 播放正確。
- 已在 Windows x64、Blender 5.3.0 及 Python 3.13 的環境驗證。測試使用獨立場景。其他作業系統、Blender 版本、即時 MCP 和 Unreal Editor 匯入尚未實測。部分預覽需要可用的圖形環境。
- `check_export` 會重設整個場景，只能在可丟棄的獨立背景 Blender 使用。FBX 需要內嵌最新貼圖時，請對符合條件的靜態網格副本使用 `export_with_images`，另行比對回讀像素。幾何正常仍可能讀到舊圖。
- 隨附測試使用合成物件，無須下載檔案或呼叫雲端。上游文件另有外部服務或啟動器等選用說明，啟用前請先檢查。連接的代理工具及 MCP 伺服器另有各自的資料處理方式。
- 回報問題前，請依[貢獻指南](CONTRIBUTING.md)排除專案場景、本機路徑、使用者確認原文、原始日誌及憑證。

## 授權

自製整合層、說明及合成範例採 [GPL-3.0-or-later](LICENSE)。材質範例另列 CC0 來源和選配模型的使用條件。三個上游專案保留原始 MIT 聲明與個別檔案條款。固定版本、作者與外掛範本宣告見[第三方授權](THIRD_PARTY_NOTICES.md)。另見[版本紀錄](CHANGELOG.md)。
