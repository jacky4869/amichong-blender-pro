# 靜態資產檢查與交付

沿用 [整合入口](integration.md) 的 `api`。所有範例的物件、解析度、門檻及路徑都要換成本案資料。使用 Object Mode，檢查範圍限單一資產。每件獨立模型分開驗收。用戶新建或重做外型需要先確認該版素模，交付與維護測試均不能作為核准。共用網格先複製成獨立工作件，保留原件。

## 1–2　UV0 保護和 Lightmap

只有專案需要時才補 Lightmap。材質 UV0 可因平鋪、鏡像或 Trim Sheet 刻意超出 0–1 或重疊，光照 UV 則獨立檢查。指定既有成品只補光照 UV 可用 delivery。已核准的精模可在 detail 內使用相同呼叫。

比對 UV 重疊率時，EL4CTEO 的 `uv_overlap_pct` 以已占用的取樣像素為分母，Scenario 的 `overlap_px_pct` 以受檢圖塊的全部取樣像素為分母。若圖塊只用了一半，已用區域又完全重疊，兩者可能分別顯示 100% 和 50%。先核對 UV 層、評估網格、圖塊及解析度，再判斷重疊是否符合用途。

```python
names = ["SM_Window_Copy"]
with api["session"]("delivery", targets=names) as s:
    before = s.uv0_snapshot(names)
    lm = s.el("uv_pack", objects=names, method="lightmap", res=256, margin_px=2)
    proof = s.verify_uv0(before)
    qa = s.lightmap_qa(names[0], res=256, margin_px=2, index=1)
```

- 使用單一使用者的交付副本。具有現有同名 `UVMap_Lightmap` 時會重排該層，先確認該層用途。UV0 不得與該名稱衝突。若有其他 UV 層，以實際通道序號為準，另核對 UE5 Light Map Coordinate Index。
- 先在暫存網格排指定層，再檢查範圍、三角形退化及交疊、島距、邊界距離。寫回後逐一比對 UV0 每個面角座標和層名。沒有 UV0、資料共用、檢查失敗時先處理原因。刻意修改表面 UV 要另行指定，不得用 lightmap=True 代替獨立模式。
- 讀取 `state`、`errors`、`review` 和 `index`。島距採像素取樣，分析解析度最高 2048，最低島距的「大於」值代表搜尋範圍下限。面積小或精確交疊檢查超出工作量時需複查。目標解析度大於取樣解析度時另在交付解析度檢視。UV0 保護以面角順序固定為前提，涉及拓撲變化時不能沿用此證據。

## 3–6、8　Modifier、法線、連接、面數、材質

```python
with api["session"]("inspect") as s:
    checks = {"SM_Wall": {"slots": ["M_Wall"]}, "SM_Bracket": {}, "SM_Sign": {}}
    r = s.report(checks, main="SM_Wall", contact_mm=0.2, tol_mm=0.1,
                 hard_surface=True, texture=2048,
                 lightmaps={"SM_Wall": {"res": 256, "margin_px": 2, "index": 1}})
```

- 僅在 detail 對工作副本做 `s.el("apply_stack", objects=names, apply=True)`。檢查 `ok`、`state`、`skipped` 和每件物件的 `applied`、`stack`。若有先前的修改器或 Shape Keys 使套用略過，保留堆疊、回報原因，在解決前不要當成已套用。report 的 skipped_modifiers 只記錄本工作階段，跨階段保存結果。
- `mirror_normals` 列出負縮放軸、世界變換的鏡像、有向體積非正的封閉殼、繞序衝突。開放面沒有封閉體積證據，內壁、Face Orientation、銳邊及自訂法線配合視圖核對。kit_check 的 fix 會改 Transform 和 Pivot，只在指定的獨立副本上使用。
- 如果由一個主體與配件構成，指定 `main` 和實際接觸容許值 `contact_mm`。檢查 `contacts.disconnected`、EL4CTEO 的 floating / enclosed 及 Scenario 報告。主體可間接連到配件。面相交或頂點貼近表面只表示有接觸線索，穿插、近乎平行的邊與實際支承另看剖面。單體可省略 main，未給 contact_mm 時主體檢查使用 tol_mm，其他工具保留本身預設。
- `mesh_stats` 在指定範圍內計入修改器，對照本機三角數和 `count_mismatch`。暫時解除物件層級的隱藏後還原。Collection 不可評估時停止該項，不採用原始面數。LOD 與碰撞件分開核算，渲染及視窗的修改器開關不同要複驗。
- `materials.shared` 表示目標間重用，`users` 是資料塊引用數。`duplicate_candidates` 只列同一名稱系列的候選，`repeated_slots` 列同物件重複引用。逐項對照貼圖、節點、UE5 材質實例及槽順序。禁止按名稱自動合併、刪除或覆寫共用材質。
- 狀態優先順序為 FAIL、REVIEW、CHECKED。缺少要求的證據標未驗證，其他工具通過不能抵銷失敗。inspect 禁止套用修改器、生成 Lightmap 或自動修復。

## 7　靜態 FBX 交付

匯出前記錄已存交付副本的物件及材質槽，僅指定要交付的 Mesh，排除輔助件和不需要的子件。delivery 會拒絕非 Mesh 的匯出成員、未列入 objects 的隱含子件及回讀時夾帶的非 Mesh。需要保留階層的 detail 回讀須另查 non_mesh，不能只讀 pass。分檔匯出時用每個檔案各自的 expected_meshes，它包含批次根物件歸零後的預期 Pivot。保留結果到本次專案，例如以 JSON 傳給獨立程序。

```python
with api["session"]("delivery", targets=names) as s:
    result = s.el("export_asset", objects=names, preset="unreal", no_anim=True, out=fbx_path)
    if not result["ok"]:
        raise RuntimeError(result)
    record = result["files"][0]
```

下段只能在可丟棄的獨立背景 Blender 執行。check_export 會重設整個場景，每個檔案各做一次。若另給 source_objects，需先載入對應的已存副本。幾何為 Curve 時先在交付副本轉網格，再做逐物件驗收。

```python
expected = record["expected_meshes"]
with api["session"]("delivery", targets=list(expected)) as s:
    readback = s.el("check_export", file=record["file"], expected_meshes=expected, tol_mm=0.1)
    if not readback["pass"]:
        raise RuntimeError(readback["errors"])
```

檢查 `round_trip` 每件 Mesh 的世界外框尺寸、Pivot、槽名及順序、各槽與整體三角面數。另查未預期的物件和缺件、方向、碰撞、UV 通道及必要貼圖。FBX 在 Blender 的回讀結果與 UE5 實機匯入結果分列。

### 需要把最新貼圖內嵌到靜態 FBX 時

僅在要求內嵌時，於 delivery 或核准後的 detail 使用 `record = s.export_with_images(names, fbx_path)`。使用 Scenario skills-v0.65.0 的 Unreal 預設，以明列、可見且可選取的靜態 Mesh 副本和新檔名輸出。這個入口不收集子件，不接受額外匯出參數。一般靜態 FBX 流程維持不變。

匯出前記錄目標材質和貼圖的可辨識像素或參考圖。讀取 `record["packed_unsaved_images"]`，再以上述獨立程序回讀 `record["file"]` 及 `record["expected_meshes"]`。幾何檢查的 pass 不證明影像內容相同。另查匯入材質實際連結的圖片與像素。若是自訂節點、外部連結或圖片尚未比對，該項保留未驗證。

## 9–10　烘焙與 LOD

- 只在有烘焙需求時，以 `s.el("bake_maps", low=low_name, high=high_names, out=folder, ...)` 指定專案目錄。已有目錄時在下方保留新版本子資料夾，使用回傳的 output_dir、maps 和 warnings，勿猜檔名。delivery 的 targets 列入所有高低模及 cage。這項保護適用於整合入口的 bake_maps，另用其他烘焙器前也要選全新目錄。
- detail 使用 `s.el("make_lods", objects=names, ratios=[0.5,0.25])` 時讀取 chains。既有 LOD 用 inspect 的 `s.lod_audit("SM_Window", levels=2)`，levels 表示 LOD0 以下預期有幾級。檢查 missing、empty、non_decreasing、stale 和 duplicates。只回報殘留，保留舊檔。除面數外，仍須比較輪廓、UV 及材質槽。
