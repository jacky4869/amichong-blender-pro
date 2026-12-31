# 造型、機械、材質和展示

參考照片鏡頭校正、相機匹配與輪廓差異可加用 [OpenCV 影像分析](vision-lab.md) 第 17–22 項。新增模組的獨立環境與使用範圍見該文件，原有功能仍可單獨使用。

製作實拍或 AI 輔助材質時同時套用 [v1.6 離線材質流程](material-lab.md)。工具只讀取明列的本機資料，原有三種程序化底材、既有貼圖及 Material Maker 匯入仍可使用。五圖輸出另附 16 位相對高度圖，務必區分照片估算與實測資料。

在 [原有工作階段](integration.md) 中按需求加用以下工具。以下工具隨技能提供，可在 Blender 內直接使用。所有輸出都在專案的新版本目錄。原有六視圖、人工核准、靜態十項及多語系報告仍適用。既有資產的唯讀檢查不改原件。測試檔不屬於可交付範例。

```python
from pathlib import Path
import runpy, types, json
def local(name):
    return types.SimpleNamespace(**runpy.run_path(str(Path(BASE)/"scripts"/(name+".py"))))
V, S, T = [local(n) for n in ("visual_qa", "surface", "showcase")]
# BASE 為技能根目錄，D 為專案的新版本資料夾 Path。以下參數都要換成實際資料。
```

## 05–06　建模前

先整理原圖特徵、細節在目標距離的大小、實體或貼圖的表現方法。列出承重方式、基準面、父子結構、樞軸世界座標、活動方向和可動範圍。除了上游 plan，保留以下清單並在每個階段與實際物件對照。

```python
parts=[dict(id="door", role="門扇", mount="右側門軸", parent=None, pivot=[0,0,0],
            object="Door_v01", motion="swing", axis="Z", range=[0,95])]
details=[dict(feature="把手孔", part="door", method="geometry", source="visible"),
         dict(feature="背面紋理", part="door", method="defer", source="inferred")]
record=V.inventory(parts, details, actual=names)
```

source 取 visible、measured、inferred。method 取 geometry、normal、mask、material、decal、defer。缺件、推測、延後項逐條說明。素模只表達輪廓與大開口。

## 01–04　同角度比對

固定原圖長寬比、裁切、鏡頭和投影。勿直接比較各自取景的六視圖。若是透視相機，先設定相近方向與焦距，提供至少四個非共面的可靠世界點與相應左上原點像素中心。對稱特徵先分清左右。只知平面、鏡頭偏移、非方形像素或焦距不明又無足夠點時，手工對齊並記錄限制。估測相機不代表絕對尺寸。

```python
from mathutils import Matrix
fit=V.register(cam, xyz, pixels, (w,h), fit_lens=False)
# 先檢查像素殘差、相機在物體正確一側。只對獨立相機副本套用。
workcam.matrix_world=Matrix(fit["matrix_world"])
workcam.data.lens=fit["lens_mm"]   # 要先複製相機資料
# 在背景檔，使用未帶材質的灰模與透明背景
with T.stage(meshes,workcam,size=(w,h),samples=8) as (scene,lamps):
    png=T.still(scene,D/"silhouette.png")
ref=S.pixels(reference_mask)[:,:,0]  # 白前景黑背景，透明去背圖改用 alpha
model=S.pixels(png)[:,:,3]
r,overlay,diff=V.compare(ref,model,visible=known,view="front",camera_id=locked_id)
S.write(D/"overlay.png",overlay)
S.write(D/"difference.png",diff)
```

known 為同尺寸的有效觀測區，包含確知的背景。遮擋處填 0。全部可見才能傳 None。白底圖片先人工核對遮罩，不能把白色模型、投影或窗洞當背景。紅為缺少，藍為多出，灰為重疊，紫為不計分。分別記錄外框、孔洞位置、標誌性局部及整體 IoU，保留原圖、遮罩和相機參數摘要作 locked_id。獨立實拍視角存在時，在塑形前鎖定且不參與擬合，以 held_out=True 呼叫 register 及 compare，最後 V.views(rows) 分列結果。沒有獨立證據要明示，生成視角不能充當實拍。嚴禁依 IoU 自動核准。

## 07–09　美術與修正紀錄

分兩種尺度看實際預覽。縮圖看辨識、視覺重心、負空間和主次，原尺寸看結構、倒角、材質、曝光及渲染瑕疵。一次針對一個可驗證的問題。保存前後圖，記錄確定缺陷 defect、待驗證原因 hypothesis 或偏好 taste。只受託審查就不修改。

```python
# 從本案同目標最新版紀錄讀取 history，首次傳 []。
history=V.review(history,r,revision=rev,exposure=ev,finding=issue,cause=guess,
                 change=action,evidence=relative_image,level="defect",target=feature)
(D/"history.json").open("x", encoding="utf8").write(json.dumps(history,ensure_ascii=False))
```

鎖住參考遮罩、相機、曝光、解析度、版本對象與指標。非輪廓問題改用相符量測 metric，例如開口偏差搭配 smaller=True。明示單位與目的，不能把較高數值等同更好的美術結果。基準後最多三輪修正，連續兩輪無改善、超出授權、有重大外型變更或已符合要求就停止。保留最佳與最後一版，禁止重設紀錄規避上限。各輪在授權的獨立副本執行，送審後等待本人。用 [多語系規範](multilingual-output.md) 和 review_output.render 製作報告，包含剩餘風險。

## 10–12　材質

```python
maps=S.tile(1024,family="stone",seed=6,repeats=5)
mask=S.wear("moss",up=up,wet=wet,sheltered=shelter,edge=edge,contact=rub,noise=noise)
S.write(D/"mask.png",mask)
maps["base"]=maps["base"]*(1-mask[...,None])+mask[...,None]*[.09,.12,.04]
qa=S.export_set(D/"maps",maps)
if qa["state"]=="CHECKED":
    mat=S.material(D/"maps","M_Stone_Copy",scale=2)
```

wear 使用對應表面的 0–1 欄位。由世界法線朝上量、遮蔽、雨水路徑、磨耗接觸圖和邊緣曲率推導。moss 看潮濕朝上面，dust 看乾燥積灰面，rust 限裸鐵，rub 限摩擦區，streak 依水路。保留無磨損版。共用材質把局部遮罩另接獨立混合層，避免把每件物品的髒污重複平鋪。tile 可選 stone、paint、metal。實際材質按米設定圖樣密度，用模組拼縫驗證。只將新材質指定給核准的獨立副本。

選配 Material Maker 1.8 或其他來源只匯入有權使用的貼圖。S.import_maps(base,normal,roughness,metallic,ao,normal_y="+Y") 接收五張 PNG 路徑，後三張取紅通道。Base Color 為 sRGB，其他資料需為線性。確認來源法線方向，-Y 先正規化，輸出 Blender GL 與 UE DX，不在引擎再重翻。S.verify_orm(path,maps) 回讀 R AO、G Roughness、B Metallic。UE 關閉 ORM sRGB，核對壓縮和實際凹凸方向。自動生成的 Python、專案檔、安裝位置與真實路徑不執行、不打包。

## 13　裝配

使用已評估世界網格。V.wall(ob,min_mm) 沿三角面中心往內取樣，開放或方向不一致的殼不能下結論。V.sweep(a,b,transforms,clearance_mm=gap,subdivisions=4) 接收世界空間增量矩陣序列。平移用 Matrix.Translation；旋轉用 T @ Matrix.Rotation(angle,4,axis) @ T.inverted()，T 為樞軸平移。包括端點和中間姿勢，記錄索引對應角度、毫米、幀。遇到干涉先排除有意接合與接觸。近距離縮小步距，加密邊緣，查內含、薄片、剖面。無命中只報抽樣結果。關節變形、連續掃掠不能單靠剛性抽樣放行。

## 14–15　照明與展示

僅在另開背景 Blender 的已存副本執行。只列指定 Mesh、相機、燈及 world，先確認相機已對焦、曝光與材質外部依賴可重現。T.lighting(D/"lights",meshes,cam,lights,world=world) 產生合成、無外燈、環境和逐燈 PNG，記錄燈具順序，自發光仍在基準內。T.orbit(D/"orbit",meshes,cam,lights,center,frames=96,fps=24,world=world) 繞世界 Z 軸，保留終點比較圖、編碼時去除重複終點。T.movie(paths,D/"stages",fps=24) 將等尺寸偶數邊長 PNG 序列轉為無聲 MP4。展示製程用不同存檔的實拍階段圖，按停留幀數重複路徑。核對檔案幀數及首尾、遮擋與轉場，人工播放確認。輸出只含指定物件的靜態快照，依賴場景的節點、體積和合成需另確認。

維護用 [新增測試](../scripts/visual_regression.py) 只限原廠背景空白場景。測試不代表任何作品已獲准。
