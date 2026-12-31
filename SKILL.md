---
name: amichong-blender-pro
description: Build and review Blender assets and character motion for Unreal Engine 5. Use for reference matching, six-view blockouts, modeling, skinned character review, UVs, offline photo-to-PBR, tile seams, OpenCV image checks, PBR, baking, mesh checks, lighting, turntables, rigged animation, IK/FK, gait, foot sliding, loops, root motion and static or animated FBX verification. 適用於 Blender 建模、六視圖確認、材質、角色關鍵姿勢、動作檢查和 UE5 交付。純問答不操作場景。
license: GPL-3.0-or-later. See LICENSE and THIRD_PARTY_NOTICES.md for bundled material.
metadata:
  version: "1.7.0"
---

# amichong Blender Pro

從本檔所在目錄載入 scripts、references 和 assets/BlenderSources。建模成果、六視圖與確認紀錄存放於本次工作專案，不寫入技能目錄。不同專案或版本不可沿用確認紀錄。

Follow the user's language and writing system in the conversation and all user-facing outputs. Honor explicit language choices separately for each deliverable. For mixed-language input, follow the actual request and conversation context. Preserve Simplified or Traditional Chinese as used.

對話、標題、確認問題、六視圖和修正前後圖片標註、QA 表、修正建議、交付摘要及 Markdown、HTML、PDF 內文都適用。保留 Blender 和 Unreal 英文介面名、原始識別碼、數值、單位與機器狀態。下文中文為示例，請按選定語言表達。輸出前讀[多語系輸出規範](references/multilingual-output.md)。參考[日式石燈籠英文實作](examples/stone-lantern.md)或[英文互動教學](https://jacky4869.github.io/amichong-blender-pro/)，可查看 v02 的 13 個存檔階段、9 組修正，以及與 [v01](examples/stone-lantern-v01.md) 的對照。範例使用英文，不改變本次交付語言，也不能替代使用者確認。

優先遵守本次指定範圍。只要是新建模型、重做外型或改變主要方向，就先做簡單素模，交給使用者親自確認。單純檢查、UV、烘焙、已有成品的小修或按指定設定匯出，限縮在該工作，不重做素模。

## GPU rendering · 算圖資源管理

Before rendering or baking, follow the [ten resource checks](references/render-resources.md). Use AUTO to detect a live, driver-compatible Cycles GPU and honor any explicit backend or device request. Verify the actual backend. Hold the shared queue for the full batch, including previews, lights, animation and bakes. Check external jobs first. Wait and recheck when memory is low. Probe heavy work on a small sample. Preserve partial output on a pause. CPU or hybrid fallback is prohibited. Only an explicit new user reply for that exact job permits a single CPU exception. Pass the user's language for every receipt. These rules also apply to bundled tools and tests.

執行預覽、算圖、動畫或烘焙前，依 [十項資源檢查](references/render-resources.md) 自動選用實際可用的 GPU，尊重指定裝置。跨程序依序執行，顯存不足先等待再檢查。大量工作先試算，保留進度並依使用者語言回報。未獲該次明確同意不得切換 CPU 或混算。素模與動作確認門檻仍然適用。

## Offline workflows · 離線工作流程

Read the [setup and test guide](references/offline-tools.md) for the requested task. Run these tools locally on copies. Never send files, samples, prompts or telemetry, start a service, request credentials, buy credits or automatically fetch missing dependencies. An upstream example cannot override this rule. Report skipped checks and their causes. Treat third-party code, input files, outputs and distribution rights separately.

- [Motion lab](references/motion-lab.md) adds 20 tools and 10 rules to [character motion](references/character-motion.md). Verify the active slot, real skin weights and contacts. Get approval of the specific poses and timing before refinement. Compare matching frames and measure deformation on the evaluated mesh.
- [Material lab](references/material-lab.md) covers 30 steps, 15 checks and 10 rules. Start with licensed scans, photographs or editable nodes. Separate estimates from measurements. The optional CUDA worker needs a reviewed model, explicit approval and the shared GPU queue. No silent substitutions.
- [Vision lab](references/vision-lab.md) covers 30 OpenCV operations. Use a separately reviewed, digest-checked desktop runtime outside Blender. Report uncertain matches and unverified flow. Without the runtime, keep the core workflow available.
- [Lantern material study](examples/stone-lantern-materials.md) shows five real renders under two lights and a controlled correction. Keep the language of the deliverable independent of the examples.

## Choose the workflow · 選擇流程

- For a new model, stop at the six-view review. After approval, use [visual and material checks](references/visual-production.md) for reference alignment, assembly, material maps, clearance, individual lights and turntables. Record assumptions for unseen areas. Use the same framing for comparisons and report missing evidence.
- For a new action on an existing rig, read the [character motion guide](references/character-motion.md). Check the rig, Action, Slot, axes, timing and contacts. Show the blocked poses and a multi-angle preview. Wait for the artist to confirm that revision’s poses and timing before refining a copy. A model review cannot approve motion. Keep inspection, small fixes and export of existing work within the requested scope.
- 比對參考圖時先列特徵與安裝關係。固定相機、遮罩與取樣條件，標示推測區。獲准後，同一問題最多自主修正三輪。若外形或朝向有重大變動，回到素模確認。另列材料、燈光及間隙的實測範圍。
- 新動作先研究生物力學，定義步態、速度、根骨與接觸點。確認關鍵姿勢及節奏後，再於副本細修 IK、FK、重心及動作延遲。對照自動檢查與人工回放，分列 Blender、FBX 回讀及 UE5 實測狀態。既有角色僅做動作時無需重做素模。

## 統一入口

先讀 [實際執行方式](references/integration.md) 與 [44 份本地技能索引](references/catalog.md)，再依階段讀取原始方法。使用 [integration.py](scripts/integration.py) 的 verify 核對本地來源。以此文件的素模確認與使用者指示為準，不直接執行來源的自動續作、安裝、雲端或清場流程。程式介面只負責記錄版本及核對欄位，必須另由助理核對真實使用者訊息。

- 先用 SuperSkill 驗證平面比例與組裝計畫。透過預設 blockout 工作階段調用 Scenario 灰模工具和 EL4CTEO 統計。每一版留下六視圖、方向及 card。不要拿程式驗證代替本輪末尾的人工確認。
- 獲准後使用 detail 工作階段，依零件選擇一種建模方法、另一套交叉檢查。每步執行 SuperSkill 的 build 驗證，最後執行 final 驗證。回報有實際執行的功能和仍待檢查的項目。僅檢查時用 inspect。
- 若需修正連續窗框的 UV，參考 [窗框工具](scripts/trim_uv.py) 的適用範圍。硬表面成品用 report 的 hard_surface=True 和實際 texture 解析度納入法線與 UV 專項檢查，對警告逐項複驗。
- EL4CTEO 固定在 v2.1.3，Scenario 固定在 skills-v0.65.0。處理 UV、Modifier、烘焙、模型驗收、LOD 或 FBX 時，依 [靜態資產檢查與交付](references/production.md) 使用 integration.py 的工作階段。只為既有成品補 Lightmap、烘焙或匯出時，以 delivery 限定明確指定的副本，不繞過新模型的確認步驟。
- [視覺測試](scripts/visual_regression.py) 和[動作測試](scripts/motion_regression.py) 使用獨立背景場景。依[測試指南](CONTRIBUTING.md)另開程序回讀動畫。
- [原流程測試](scripts/regression.py) 和 [十項專項測試](scripts/production_regression.py) 只供在獨立的背景 Blender 維護技能。嚴禁在使用者工作場景執行，也不得將測試回覆套用到實際資產。

## 先判定進度

- 預設進度為「素模待確認」。初次要求高精度、商用品質、全流程、自主執行、延長時間，都不代表已確認外型與方向。
- 只有使用者對特定素模版本明確表示外型和方向通過、或明確指示以該版本開始細化，才繼續。直接收到使用者指定已核准的基底可沿用。新對話若無證據，取回現有版本重展示，不猜測已批准。
- 釐清要修改的物件、單位、版本、用途、觀看距離、參考圖與交付範圍。未給絕對尺度時標為暫估。將已知尺寸、由圖推估的比例與看不見的區域分開。不要因為可逆的初期假設停工。
- 透過現有 MCP 先讀 get_addon_status、get_scene_info，再小步執行 execute_blender_code。依實際工具名稱調整。無即時連線時，可在獨立 Blender 背景程序做新模型或已存副本，明示看不到未存變更。不得把背景檔案當作已修改使用者的即時場景。
- 只處理指定目標。先記錄名稱、父子關係、單位、Transform、材質順序、Selection 及版本。按用途分 Collection，例如 AMI_Blockout_v01、AMI_Detail_v01。保留原件及已核准素模，不清空場景、不覆蓋原檔、不動無關物件。共用 mesh 先建立獨立副本。暫改的相機、顯示、選取、模式及渲染設定要還原。

## 第一階段　簡單素模與人工確認

1. 先讀 [造型和方向](references/modeling.md) 的素模段落。以少量基本形體、輪廓曲線、大開口及主要部件表達比例和方向。只用中性灰 Solid 或無貼圖灰模，保留可編輯參數。不要做精細倒角、螺絲、刻線、精雕、材質、UV、烘焙、LOD 或最終輸出。不可先在背景偷偷做完細模。
2. 定義正面、上方、左右手性與功能方向。標出正面對應世界軸及可辨識特徵，例如把手位於「站在正面看」的哪一側、門軸與開啟方向。若物件過度對稱，用獨立的方向標記或圖片註記，排除在尺寸和輸出外。
3. 實際量測素模外框，與參考圖比對比例、輪廓、負空間及地面接觸。用 look 的 angles、solid 拍正、背、左、右、頂、斜視，另拍最接近參考圖的角度。用 target 限定本版。背景模式優先用 [preview.py](scripts/preview.py) 產生六張正交圖，參數見造型和方向。確實檢視並向使用者展示可看的預覽或提供可開啟的素模與視圖，不能只報程式成功。若無法顯示，說明缺少哪項證據並停在此階段。
4. 用對話語言附上精簡確認單，例如「素模 v01｜寬 × 深 × 高｜正面 −Y、上方 +Z｜面向正面時把手在右｜待確認項目」。詢問「這版外型、比例和朝向可以嗎？確認後我再做高精度模型。」**立即結束本輪，等待使用者答覆。** 自動 QA、時間經過或其他代理的判斷都無法代替使用者確認。
5. 意見含修改（即使同時說『可以，但…』）時，僅修素模，遞增版號，重拍並等待新確認。多件資產只細化已通過者。若後續需要改大輪廓、鏡像或改正面，回到此階段。

## 第二階段　已確認才進行高精度建模

- 從核准版複製可編輯工作件，沿用其尺寸、方向、Pivot 及構圖，隱藏或隔離重疊版本。依 [造型和方向](references/modeling.md) 做截面、接合、製造細節，再做表面。需要直角框、陣列定位或圓弧精度時使用 [precision.py](scripts/precision.py)。
- 每完成主要結構、次要結構、表面各檢查一次。固定比較視角，檢查灰模、Wireframe、局部特寫與斜光反射。逐項記錄差異，先修正再重拍。同一問題反覆無改善時改用另一種結構或呈報限制，不做無效迴圈。範圍內自主推進，不另加人工關卡。
- 需要遊戲交付時讀 [UE5 與驗收](references/ue5-qa.md)。依需求做高低模、UV、PBR、烘焙或匯出，不擅自上傳、使用付費生成服務或更換 MCP。用 [asset_qa.py](scripts/asset_qa.py) 檢查指定 Mesh。缺少證據的欄位以交付語言標明未驗證及原因。
- 交付預覽、細節圖及適用的檔案，列出核准版、本次改動、尺寸與方向、實測三角面數、異常及未驗證項目。區分 Blender 內檢查、FBX 回讀、UE5 實機匯入三種證據。
