# 離線角色動作工具 · v1.5.0

固定相機的連續影格可加用 [OpenCV 影像分析](vision-lab.md) 29–30。腳掌支撐區域須有確認過的接觸時段。鏡頭運動、遮擋或追蹤點不足時，回到原始骨架與蒙皮的逐幀量測。

配合[原本的 15 項動作流程](character-motion.md)、[多語輸出](multilingual-output.md)與[GPU 排程](render-resources.md)使用。預設對象是直立雙足角色。製作前先看有權使用的參考，記錄體重轉移、支撐、出力與回收。這些工具依照輸入條件求解，無法獨立判定動作是否自然。

## 十項長期規範

1. 不要求新增外部 API、金鑰或遠端推論。只使用 Blender 內建 Python、數學與標準程式庫，以及本地瀏覽器。
2. 不要求第三方服務帳號或登入，不讀取現有憑證。
3. 不要求額外訂閱、購買模型、外掛或其他 AI 服務。
4. 不消耗付費點數，不送出估價、生成或試用請求。
5. 動作生成、修正、量測與交付在本機隔離工作區執行。背景 Blender 加上 --offline-mode、--disable-autoexec 與 --factory-startup。缺少依賴時明列限制並停止相應步驟。
6. HTML 報告可直接從本機開啟，禁止 CDN、外部字型、分析服務與遠端影音。只接受手動選取的本機影片。關閉分頁後釋放影片。
7. 不自動外傳模型、骨架、動作、截圖、參考影片、提示詞、檔名、工作紀錄或遙測。以顯示別名匯出核准欄位。骨架座標也屬於資產。報告僅留在工作區，分享前另行審查。
8. 延續 v1.4 的 GPU 規範。依序排程，遵守裝置與顯存預算，先試算，顯存不足等待，沒有明確同意不得使用 CPU 或混合算圖。數值量測及影片編碼可正常進行。
9. 禁止自行下載、安裝、更新第三方依賴。每次引入前核對來源、版本、雜湊、授權、商用和再散布條件。保留必要聲明。程式、文件、素材和模型權重分開審查。
10. 不啟用付費服務。若日後改變範圍，要先說明用途、資料、目的地與費用，另取得明確同意。本版沒有此類服務入口。一般製作、模型確認及發布同意分別處理。

安全界線：離線開關不能約束任意第三方程式。只開啟已檢查的檔案，不執行場景自帶的腳本、未知驅動器或網路資源。在獨立背景程序執行可信腳本。不要改動互動中的 Blender。

## 開始前

在工作副本執行。BASE 為技能目錄。D 為專案外於技能的新輸出目錄。從已儲存的副本用 load_ui=False、use_scripts=False 讀取。每次載入檔案後重新取得物件。使用實際角色的名稱和方向替換下列變數。一次啟用單一 Action 與正確 Slot。調整幀率前先確認時間基準。

```python
import runpy
from pathlib import Path
M = runpy.run_path(str(Path(BASE)/"scripts"/"motion_lab.py"))["open_lab"]()
S, A, U, V = M.stride, M.apply, M.surface, M.review
print(U.binding(rig, body))
# 僅當選定動作有多個槽，先只分離目前角色的槽，保留來源
src = A.single_slot(rig, "CharacterSlot_v01") if multi_slot else rig
draft = M.rig.Work(src, "Walk_Block_v01", purpose="blocking")
skin = A.skin_copy(draft, body, "Walk_Skin_v01", binding=rig)
```

骨架須為本機、單位縮放、無額外父物件、無約束或驅動的已烘焙四元數 FK 遊戲骨架。不得直接對複雜控制 Rig 或共用 Action 寫入。先檢查骨名、左右手性、父子關係、骨軸、關節活動範圍與真實鞋底位置。使用直連兩段骨鏈及其末端骨，根骨下接骨盆。skin_copy 限單一 Armature Modifier 的簡單綁定，更複雜的 Shape Key、道具或外部目標請在副本明確重建。身體、衣物、配件逐件查權重，未綁定頂點或對應不完整就先修理。高風險修改失敗時捨棄工作副本，保留原件。

## 01–05 走跑生成與姿勢確認

- 01 以每分鐘左右合計步數、單步長、支撐比例、前傾度及離地高度產生雙足步態。距離為公尺，軸向為世界 +Z 朝上。輸入的步長乘步頻除以 60 為每秒目標距離。
- 02 以連續相位、平滑曲線處理行走、慢跑、跑步和停止。每個落腳點按該步支撐期積分距離決定。停步時讓步長平滑歸零並留完整收腳時間。走路範例的支撐比例大於 0.5，跑步時小於 0.5。此求解器支援平地直線，跑步的上下起伏是設計軌跡，騰空與落地另作物理判讀。
- 03 用踝到後跟、前掌、腳尖的水平距離與踝高描述足底，保持著地樞紐。legs 的 sole 是含虛擬前進位移的前向及垂直座標，contacts 按後跟、前掌、腳尖排序。實際鞋面、斜坡及變形後的鞋底必須分開檢驗。
- 04 使用真實大腿與小腿長度求共同骨盆高度及雙膝彎曲角度。reserve 設定最小彎曲角度，budget 限制骨盆位移。無解時回報，調整步長或支撐，禁止伸長骨頭。
- 05 用 upper_lead 和 arm_lag 控制軀幹及手臂相位，單位為秒。明列脊椎、肩帶中介骨與變形跟隨骨。持械時只做有授權的下身動作，手部接觸優先。

```python
names = dict(root="root", pelvis="pelvis",
             L=("thigh.L","shin.L","foot.L"), R=("thigh.R","shin.R","foot.R"),
             torso=("spine","chest"), bridges=("shoulder.L","shoulder.R"),
             arm_L="arm.L",arm_R="arm.R")
# 可加 followers=[(target,driver), ...]，按父到子排序，轉移相對休息姿旋轉
profile = [(1,110,.49,.62,4,.06),(32,110,.49,.62,4,.06),
           (66,150,.60,.44,7,.09),(99,180,.70,.36,10,.12)]
plan = S.stride(profile, fps, mode="root", forward=(0,-1,0), shoe=(.06,.12,.20,.09))
A.locomotion(draft, names, plan, draft_frames=[1,9,17,25,32,41,50,58,66,74,82,90,99])
```

只把主要姿勢以 CONSTANT 交給使用者審查。依原規範提供正、側及斜視可播放預覽，儲存後用 M.rig.blocking 綁定版號與證據，停止等候確認。在同一份確認存檔上用 M.rig.Work 的 approved 分支取得 work，再用 A.locomotion(work,names,plan) 細化。只對已指定的原有動作可用 existing 和最小 scope。不得以測試替使用者核准。請在新副本明確限定鍵範圍，工具只改選定控制骨的旋轉及位置。密集動作每個整數幀一鍵，跨段時另查邊界。cycle=True 只適用有重複末幀的完整步態循環。

## 06–10 全動作變形與修復

```python
frames = list(range(first,last+1))
rings = U.bands(body,rig,weighted_bone,fractions=(.22,.48,.74),half=.12,weight=.28)
scan = U.scan(rig,body,frames,regions={weighted_bone:rings},
              twists={wrist:(-70,70),forearm:(-95,95)},
              seams=[("Cuff",skin_index,sleeve,sleeve_index)])
A.soften(work,frames,hip,[left_leg,right_leg],poles,reserve=15.,budget=.06)
```

- 06 逐幀讀取依賴圖的實際變形網格。比較每條邊對靜止狀態的伸縮比，回報最壞邊的頂點、原長、主要權重骨與幀號。拓樸改變時停止。對極短邊、刻意皺褶、接縫再人工檢查。
- 07 選擇不重疊、各含至少四個點的連續截面。以橫向主軸擴散量估算厚度，按相鄰截面面積和中心距離估算體積變化。這是近似指標。對開口衣物、扁平飾片或非均勻採樣，先檢查剖面。reference 可傳入對應拓樸的公尺制校準頂點。
- 08 手腕與前臂分別量測相對於休息骨局部 Y 軸的四元數扭轉，連續展開角度並檢查角速度。彎曲角另用原有 M.qa.limits。值域依角色校準。高速或奇異姿勢須加密取樣。
- 09 以雙腳踝姿勢為約束，限制雙膝伸直，平滑骨盆高度並重解兩腿。poles 為兩個世界膝向向量。範圍包含進出緩衝，前後比對踝漂移、轉角、骨盆加速度、接地、衣物與手部接觸。無改善則保留原版。
- 10 接縫輸入成對材質點，記錄相對原始縫隙增加的毫米數。相鄰網格和同一網格的分離邊皆可用。物件及索引須在全段保持同一對應關係。

## 11–15 遊戲接觸與重定向

```python
# 每個 socket 為逐幀世界 4x4 剛體矩陣，平移公尺制
A.pin(work,frames,arm_chains,socket_tracks,elbow_directions,offsets=palm_offsets)
lock = S.support_track(platform_matrices,foot_matrices)
A.pin(work,frames,{"L":left_leg},{"L":lock["target"]},{"L":knee_direction})
env = U.clearance(body,obstacle,frames,vertices=patch,minimum_mm=2.)
A.retarget(work,other_rig,frames,target_to_source,root,[left_leg,right_leg],yaw=0.)
A.match_speed(work,frames,root,plan["forward"],plan["speed"],mode=plan["mode"])
```

- 11 兩個手腕由同一獨立道具的左右插槽驅動。arm_chains、socket_tracks、elbow_directions、palm_offsets 使用相同鍵。偏移由末端骨到掌心接觸點。先核對可達性及道具所有權，逐段分離換彈、握持和鬆手。另以 M.qa.grip 和手指實際幾何驗收。
- 12 移動或旋轉平台以接觸首幀的局部剛體錨點重建世界姿勢。可指定 local 校準。腳掌滾動須分段改用正確樞紐，不能把整足永遠鎖住。
- 13 對實際變形網格做三角形相交檢查和頂點至表面最短距離採樣。maximum_mm 可指定接觸上限。頂點採樣無法保證所有邊到邊間隙，完全內含與快速掠過須以剖面、子幀補查。
- 14 相同階層的骨名以目標到來源明列，依世界休息姿旋轉差、朝向 yaw 及平均腿長比重定向。同一幀率、直立、相似解剖結構、根骨加骨盆適用。手指、衣物、扭轉骨及腿長不對稱另驗。新動作用 draft_frames 先走姿勢確認。
- 15 根骨按每幀目標速度積分，保留垂直與側向位移。原地模式沿前向歸零，檢查腳滑時加回 plan["carrier"]。轉彎用自行量測的逐幀軌跡。此處整合的是用途各自獨立的工具，範例不應對同一控制鏈不加判斷地連續套用。通常先重定向，再修根骨，最後處理支撐、手部和衣物。

## 16–20 本機互動報告

```python
# alias_to_bone 由無識別資訊的顯示名稱對應骨名，parents 用顯示名稱，根為 None
before = V.capture(source,alias_to_bone,parents,frames)
after = V.capture(revision,alias_to_bone,parents,frames)
detail = V.compare((scan_before,scan_after),bone_to_alias,metric_names=metric_names)
V.write(D/"motion.html",before,after,title=title,center="Hip",locale=language,**detail)
```

- 16 同一時間軸顯示修正前後，或正面和側面同步檢視修正後。保持相同座標、公尺制、骨架對應、幀率及影格範圍。
- 17 本機選取 MP4、WebM 或 Ogg 比對，依瀏覽器解碼能力。可調整參考片的時間差、位置、縮放、透明度及分界滑桿。時間以秒對齊。精確比對應暫停逐幀檢查。這是視覺疊圖，沒有執行人體姿勢辨識或自動相機標定。
- 18 拖曳旋轉三維座標、滾輪縮放、切換正側俯視、鎖定骨盆或保留世界移動。互動骨架使用實際取樣關節，畫面外觀另以 M.qa.previews 及 M.qa.side_by_side 的 GPU 畫面驗收。
- 19 summary 彙整最差影格、次數和持續性。compare 將前後量測高峰映射到時間軸。metric_names 要為每種量測提供本次語言的說明。若接縫或網格無骨名，提供可解釋的對應，禁止冒用無關關節。也可直接傳 events=[(frame,alias,reason)]。完整量測另存，時間軸不替代逐幀明細。
- 20 metrics 可傳入 (指標,單位,修前值,修後值) 清單。報告僅嵌入明列座標及標籤，不內嵌影片。繁中與英文內建，其他語言以 labels 傳入與 EN 等長的翻譯，compare 同時傳入 headings。缺測不得填零。每個報告使用新檔名。

初次測試及更新須使用隔離的完整蒙皮角色，驗證未綁定頂點、最低權重覆蓋、滿足接觸的正例與人為故障反例。至少檢查待機、走、慢跑、跑、走轉跑、停步、下蹲、跳落、翻滾、持械瞄準、換彈和側移。測試夾具不得當成角色成品。從 [離線回歸](../scripts/motion_lab_regression.py) 開始，再跑專案量測及原有乾淨程序 FBX 回讀。公分轉公尺時骨架休息姿、動作位移及網格必須等比轉換，在副本刷新依賴圖，逐骨及抽幀對比變形網格。分別記錄 Blender 結果、FBX 回讀、UE5 實機測試及尚待使用者確認事項。

