# 角色動作、檢查與交付

v1.5.0 補充 [離線動作生成、蒙皮檢查與互動報告](motion-lab.md)。先套用十項長期規範。下列 15 項流程與確認條件仍有效。

先查 [索引](catalog.md) 內 blender-animation、scenario-blender-animation 的相關段落。來源庫由 integration.verify() 先核對。若缺骨架或蒙皮有誤，再依 blender-character-rigging 與 scenario-blender-rigging 處理。靜態模型、動畫、對外發布分別核准。不得為測試動作修改即時使用者場景。只讀檢查可在指定副本執行。寫入、影片、FBX 使用隔離背景 Blender 與新目錄。

```python
from pathlib import Path
import runpy, types, json
def module(n):
    return types.SimpleNamespace(**runpy.run_path(str(Path(BASE)/"scripts"/(n+".py"))))
module("integration").verify()
Q,R,F=[module(s) for s in ("motion_qa","motion_rig","motion_fbx")]
```

BASE 為技能根目錄，D 為專案的新版本資料夾 Path。讀取真實 rig、受控骨名、對應骨、坐標、Action、Slot、NLA、驅動器、約束、幀率 fps/fps_base、場景比例、單位和遊戲端用途。名稱皆為示例，不能按名稱猜測局部軸。修改前保存原檔、遮罩、動作和設定。換骨架或重定向後重新量測。

## 01–02　研究與規劃

產生關鍵影格前研究相符的生物力學。先看授權的動作參考或實拍，用姿勢、相對時間、支撐、施力、慣性記錄具體觀察。陌生動作查原始研究或可靠示範並記來源，不能提交私人影片到外站。分清實測與設計假設。人體、卡通、機械及非人角色分別校準。單腳、飛行、跌倒、持械、游泳需依動作調整，不套用雙足走路門檻。

```python
brief=Q.plan(subject=character,action=action,reference=observations,load=load_note,
    support=support_note,force_chain=force_note,phases=key_poses,
    fps=fps,mode="in_place",cycle=True,gait=dict(steps_min=120,step_cm=70,lean_deg=6))
```

key_poses 用依時序排列的 (整數幀, 姿勢名稱)。步頻為每分鐘左右合計步數，step_cm 為單步長。對稱步態一循環兩步，記錄前傾量、單雙支撐、腳跟落地、承重、經過、離地與下一次接地。非步態動作傳 gait=None，另列起勢、蓄力、出力、命中、跟隨及恢復。mode 取 root、in_place 或 stationary。鎖定目標速度與方向。數值是設計參數，不直接假設成關節 Euler 角。

## 關鍵姿勢及確認

在可編輯的副本製作 Blocking。Work 適用單一動作槽、無驅動器和 NLA 的本地四元數 FK 控制骨。複雜 Rigify、IK 自訂屬性、多槽或驅動骨架應在其專用副本操作並用原生對齊工具，或先烘焙至獨立控制或遊戲骨架。不要在既有 IK 上疊另一套解算器。骨架副本不會複製角色 Mesh，需另複製獨立的顯示網格並只在副本重設父層、Armature Modifier 及外部目標，驗證實際變形。每次命名唯一並另存，保留原件。

```python
block=R.Work(rig,"Blocking_v01",purpose="blocking")
block.key(pelvis,f,loc=local_position)
block.key(shoulder,f,axis="X",degrees=angle)
# 對既有模型的新動作，正、側、斜視多角度，看重心、輪廓、節奏、接觸和持物
clips=Q.previews(D/"preview",meshes,cameras,lights,first,last,size=(640,640),samples=4)
# 先另存這一版，不能有未存修改
ticket=R.blocking(brief,block.rig,revision,[c["clip"] for c in clips])
```

將 ticket 另存於本案，展示可播放的實際預覽和關鍵影格，標示版號、方向、時長和待確認事項。詢問使用者該版主要姿勢及節奏是否通過，停下等答覆。無法顯示時保留待確認。使用者要求修改時只做下一版 Blocking。確認後，從完全相同的存檔開啟，核對原話與證據，reply 填同版 token、decision 為 approved、quote 為使用者原話。程式不能替人決定。用 R.Work(block_rig,new_name,purpose="approved",ticket=ticket,reply=reply) 建立工作副本 w。w.spline(controls) 對指定鍵切換 AUTO_CLAMPED 補間，接觸區視需要用 LINEAR。只修指定既有動作則用 purpose="existing", scope=指定控制骨列表，不得用來繞過新動作確認。純檢查不建立工作副本。

## 03–06　姿勢與控制

- 用 Q.sample 的 local_deg 量測相對 rest 的局部 XYZ。以角色設計和動作參考校準頸、肩、脊椎、髖、膝、肘、前臂扭轉、腕屈伸與側偏、踝等。profiles 項目為 (骨名,軸,最小度,最大度) 或追加起訖幀。手肘屈伸、前臂扭轉及手腕偏斜分開設定。給不同姿勢各自有效範圍，跨 ±180°、萬向鎖和分段扭骨需另查相對四元數。先標警告，逐幀看，不自動截斷。
- 用 w.plant(thigh,shin,start,end,world_point,pole=pole,pole_deg=angle) 固定連續兩段腿的踝端，檢查伸展與膝向，邊界解算回填 FK，離地後以 w.key 由髖與大腿帶動膝和踝回收。單次支撐用一條鏈，重複步態重用目標和約束鍵。踝點不等於鞋底。用實際腳跟、前掌或腳尖標記分段控制接觸與腳掌滾動，轉身別鎖死整腳。逐幀確認切換前後姿勢與速度。
- w.coordinate(pelvis,chest,head,poses,axis="Y",stability=.65) 用 (幀,骨盆局部增量度,胸腔局部增量度) 旋轉，補償部分頭部世界方向。比較胸腔與骨盆的實際世界角度，按速度調整相位，轉頭或觀察目標時不要鎖死視線。
- w.follow(controls,keys) 接收 (骨名,局部軸,延遲幀,幅度比例) 列表及 (幀,角度) 曲線。先建立主動作，再按慣性設定肩、肘、腕的峰值與跟隨，避免固定幀差。此函式寫完整局部旋轉，限簡單單軸 FK。雙手握持或瞄準以道具接觸為先。

## 07–14　自動檢查與人工回看

```python
# names 同時包含根骨、可見關節、接觸標記
t=Q.sample(rig,names,first,last)
checks=Q.audit(rig,names,first,last,root=root,mode=mode,forward=world_forward,
    loop=cycle,speed_cm_s=target,profiles=profiles,contacts=contacts,
    max_deg_s=max_speed,max_accel=max_angular_accel,chains=leg_pairs,feet=foot_pairs,
    body=body_meshes,cog=pelvis,pairs=gear_pairs,floor_m=floor_height,tolerance_mm=tol)
```

- 07　檢查腳滑、離地與穿地，對映指定的 (腳底點,首幀,末幀) 區間。腳跟與前掌分開。自動推測範圍只適用平地，鞋底標記有高度時要校正。角速度用度每秒、角加速度用度每秒平方，門檻依幀率、動作和控制器定。Q.vendor 調用既有 rotation_flips、limb_extension、foot_contacts、foot_slip、balance_report 及 loop_check 的對應項目。檢查實際動作槽，不自動修復。高速旋轉加密採樣。只在循環段比首尾位置、角度和速度，檢查中間掉速，末端與首幀相同時循環播放不重複末幀。
- 08　body_meshes 限角色支撐用網格，查看重心投影相對接地點凸包。骨盆或網格形心為近似值，靜止和落地需檢查平衡，跑動及騰空另判。
- 09–11　Q.path_report(t,marker,release=f1,impact=f2,direction=axis,mass_kg=mass) 給出逆向蓄力距離、軌跡轉角、速度、加速度、命中後延伸與質點動量估算。未知質量傳 None。依鏡頭、動作參考和碰撞時機檢查突轉及停頓。質點估算不能證明受力正確。
- 12　先對齊握點與手掌標記。w.lock(hand_ik,prop_socket,first,last) 限獨立握點與可移動的手 IK 控制器，前後補接近及放手姿勢。勿建立依賴循環。用 t2=Q.socket(t,"handle",prop_socket) 和 Q.grip(t2,marker,"handle",first,last) 量測距離和角度。雙手各測。
- 13　gear_pairs 明列獨立網格對，例如手臂與護甲、武器與頭部。Q.collisions 依幀檢查已變形表面的交叉。單一連體網格使用分區代理副本。密集處補子幀與剖面，區分合法貼合、完全內含和瞬間穿越。
- 14　Root Motion 以世界根骨實際前進速度、側偏、跨接縫速度比對 UE5 目標。原地動畫以預期位移還原後測腳滑，直線等速可用速度與方向。轉彎、加速、移動平台提供逐幀世界補償 carrier（公尺）。不重複補償已存在的根骨位移。缺速度或地面證據標未驗證。平面根骨補償不含循環轉向。

## 15　動畫 FBX 和報告

```python
# 在隔離副本烘焙至獨立遊戲骨架，確認場景為公尺制，指定一個活動 Action 和一個 Slot
proof=F.export_take(game_rig,D/"export",first=first,last=last,meshes=skins)
```

另一個全新程序執行 blender -b --factory-startup --disable-autoexec --python-exit-code 7 --python scripts/motion_fbx.py -- 匯出目錄。只讀自己建立的 take.fbx 與 proof.json，檢查退出碼和 readback.json。回讀按目標幀率，比對素材摘要、動作、起迄、取樣數、綁定網格數、骨名與階層、每幀世界位置、相對休息姿的旋轉與尺度。逐段播放，另查權重、曲線、事件、根骨、重定向和 UE5 實際速度。缺引擎驗證時明列。勿發布本機量測或私人素材。

Q.previews 使用整數 fps 的等尺寸背景快照，迴圈按需要略去重複末幀。Q.side_by_side(before_dir,after_dir,out,fps=fps,slow=2) 接收相同視角的兩個 angle-00 目錄，輸出左前右後同步慢放。正常速度與慢速都看，標出骨名、幀號、實測單位、影響、修正、未解決疑點。依 [多語系規範](multilingual-output.md) 用 review_output.render 排版前後 PNG 與數據，影片另附。維護時執行 [合成測試](../scripts/motion_regression.py) 後用全新原廠背景程序同腳本加 -- readback 測試目錄。測試結果不能代替人體美感、個別角色品質或使用者核准。
