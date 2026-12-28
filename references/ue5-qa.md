# UE5 與驗收

整合檢查使用 [靜態資產檢查與交付](production.md)。下方 asset_qa.py 範例只檢查本地幾何與指定欄位，完整驗收另跑 report、需要的 Lightmap 和 LOD 檢查，以及隔離 FBX 回讀。

## 交付前

- 保留核准版、可編輯高模和可輸出的副本。只匯出指定物件，排除刀具、方向標示與測量件。沿用命名和 Pivot 約定。新資產可用 SM_、M_、MI_、T_。已在 UE5 場景使用的資產，先記錄現有原點、材質槽名稱與順序，避免破壞 Reimport 配對。
- 模組使用同一格距、基準角、離地高度與 UV 密度。以 1 m、2 m 牆相鄰和 90° 轉角實測，從正背、掠射角與縫隙內側看漏光、Z-fighting、法線及木紋。要無縫時以共用世界基準投射到 UV0，平移量按圖樣週期計算，使用棋盤格和實際材質各驗一次。
- UV0 按材質用途決定可否堆疊。獨立烘焙區與需要的 Lightmap UV 要檢查重疊及 padding。按最終解析度測試邊緣溢色。逐材質檢查貼圖引用的 UV 層，避免第二組 UV 誤用。若採用貼圖集，先記錄目標解析度與 texel density。
- 高低模比對剪影，固定低模三角化及切線基準，分組處理互相遮擋的零件。試烘焙後確認 cage 穿透、接縫、法線方向，再按需求輸出 Base Color、Normal、Roughness、Metallic、AO。確認 UE 端法線綠通道只轉換一次，色彩貼圖與資料貼圖的 sRGB 設定分開查。不要擅自把玻璃烘成不透明牆面。UE5.0 專案要單獨檢查半透明玻璃與 Nanite 的組合，必要時玻璃分件並停用其 Nanite。
- 如要求 FBX，在乾淨背景程序重新匯入副本，比對尺寸、朝向、材質索引和三角數，避免更動即時場景。UE5 內另量已知 100 cm 標尺，確認朝向、Pivot、碰撞、UV 通道和 Slot。未實際操作 UE5 時明列未驗證。

## 在 Blender 內執行唯讀檢查

先驗證單位與 Object Mode。若前一步剛寫入網格或刪除 UV，讓寫入程式呼叫 mesh.update()、mesh.update_tag()，再更新 view_layer，確定 evaluated mesh 已同步。以技能目錄為 BASE。若路徑在 MCP 主機不可讀，透過工具讀取隨附腳本，在 Blender 的獨立字典執行並取出 audit。只檢查明確指定的網格，不自動掃描全場。

```python
from pathlib import Path
import runpy, json
audit = runpy.run_path(str(Path(BASE) / "scripts" / "asset_qa.py"))["audit"]
checks = {
    "SM_Wall_A": {"size_mm": [1000,150,2500], "pivot_mm": [0,0,0],
                  "slots": ["M_Wall"], "max_tris": 3000},
    "SM_Wall_B": {"size_mm": [2000,150,2500], "uv_index": 0},
}
report = audit(checks, seams=[("SM_Wall_A","SM_Wall_B","X",0)],
               tol_mm=0.1, max_tris=6000)
print(json.dumps(report, ensure_ascii=False))
```

- 數字為範例，按專案覆寫。size_mm 為世界軸對齊包圍盒 XYZ，pivot_mm 為世界原點座標；單軸可給 None。旋轉後不要誤用本地尺寸。無單位場景需明確傳入 mm_per_bu。遠離世界原點時先評估浮點精度。
- 素模或幾何驗證可逐件給 require_uv=False、require_material=False。僅預期開放的薄片設 open_ok=True。未指定的尺寸、中心、面數和槽順序不會自動驗收。未實體化的 Geometry Nodes 實例與 Collection Instance 請另於交付副本實體化後檢查。
- seams 依世界正軸從第一件到第二件，數值是目標間距 mm。負值代表包圍盒重疊。只適用於指定外框平面，斜面、凹槽及實際接觸另取樣。檢查懸空時沿支承方向從底面多點對目標表面射線測距，排除自身，回報最小和最大值。穿插疑點可用世界座標三角 BVH 做候選配對，再用剖面檢查，另查完全包含情形。
- FAIL 表示明列的檢查出錯，REVIEW 表示有疑點或跳過，CHECKED 僅表示已執行項目沒有警示。分項列出錯誤、警示、刻意設計、未測項。函數拋錯時不得報合格。
- 近點按參與頂點數統計，預設 0.001 mm，超過 15 萬點時略過近點，其他檢查仍會消耗記憶體，重型資產分件在背景副本處理。面重複僅比對同一組頂點索引。封閉殼體有向體積、相鄰面繞序是線索，需另看 Face Orientation 和自訂法線。UV 只測指定層與退化三角形。未自動判定 UV 重疊、貼圖美感、穿插、Z-fighting 或引擎結果。修正前確認意圖，禁止無差別焊接、刪槽、重算法線。
