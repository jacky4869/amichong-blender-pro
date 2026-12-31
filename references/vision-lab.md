# v1.7.0　OpenCV 離線影像流程

在原有[六視圖與外觀流程](visual-production.md)、[材質十五項與十條長期規範](material-lab.md)、[動作驗收](motion-lab.md)上使用。遵守[算圖排程](render-resources.md)與[輸出語言規則](multilingual-output.md)。每次只處理指定素材的工作副本。自動比對不授予造型、動畫、修圖或發布許可。

## 執行環境

在獨立桌面 Python 3.13 以 `-IB` 執行，使用既有 NumPy 2、Pillow 與一套受信任的 OpenCV 5.1.0。一般數值運算用 CPU，OpenCL 停用。Blender 算圖仍由獨立的 GPU 排程處理。不要把 OpenCV 安裝到 Blender，不要混用多個 cv2 發行套件。沒有可用環境時，保留原有工作流程，分列跳過的選配功能。

[載入器](../scripts/vision_runtime.py) 會核對獨立資料夾的完整檔案內容摘要和版本，限制單一工作程序，攔截常見 Python 網路與建立外部程序事件。此監測不涵蓋原生程式任意行為。只用受信任的本機資料及離線環境。不得啟動服務、攝影機、網路串流、外掛、模型載入或連線安裝。不要開啟來源不明的函式庫。

公開版必須明確傳入通過獨立審查的單一環境及已知 SHA-256。不可直接信任剛計算的摘要。核對來源、授權、檔案清單、版本及非自由演算法停用狀態，再以 vision_runtime.fingerprint 紀錄基準，離線保存。任何檔案改變就暫停，重新審查。使用方式見 [Offline tools](offline-tools.md)。

## 執行入口

比較兩套已完成來源與授權審查的本地五圖資料夾。兩套需有相同實體寬度、像素密度、對應關係與高度設定。參數僅為石材範例。所有路徑使用本機絕對路徑，輸出必須是新的資料夾。

```text
python -IB -X utf8 "<scripts>/vision_workflow.py" "<before>" "<after>" "<new-output>" --width-m 0.45 --relief-m 0.0014 --runtime "<reviewed-runtime>" --runtime-sha256 "<approved-sha256>"
python -IB -X utf8 "<scripts>/vision_regression.py" "<new-test-output>" "<reviewed-runtime>" "<approved-sha256>"
```

[比較工具](../scripts/vision_workflow.py) 讀回 BaseColor、Normal_GL、Normal_DX、ORM、Height。提供 analysis.json、before-pairs、after-pairs、before-macro、after-macro、change 及 loss 的 PNG。僅支援各邊 64 至 4096 像素且能容納取樣視窗的資料。更大圖需另選可驗證區塊。分析格使用縮圖座標。change 用線性 RGB 最大絕對差的平方根顯色。loss 為原先有細節的區域在處理後的局部高頻損失。此工具需要另外提供原始來源、製作權利、原始通道與實際光向才能完成舊版 15 項驗收。

逐項操作先載入已審查的環境，再傳入資料。以下範例使用獨立腳本，輸入由呼叫端指定。

```python
import sys
sys.path.insert(0, str(BASE / "scripts"))
import vision_runtime as R
cv = R.start(reviewed_runtime, reviewed_digest=approved_sha256)
import vision_photo as P, vision_texture as T, vision_shape as S, vision_checks as V
import material_build as M
a = M.read(photo_path, color=True)
plane, corners, transform = P.rectify(a, 1024, corners=approved_pixel_points)
fields = M.photo(plane, width_m, relief_m)
audit, matches, broad = T.repetition(fields["base"])
# Work on a copy only after reviewing veins, exposure and texture scale.
variant = T.attenuate(fields, width_m, relief_m, amount=0.62, radius=0.018)
M.export(fresh_folder, variant)
```

對現成 PBR 套件僅改底色時，使用 M.write 將新底色寫入空目錄，其他已驗證的四個檔案原樣複製並逐一核對 SHA-256。從量化過的高度重建法線可能改變低位元。只有變更高度、幾何對應或尺度才重新計算。若變更取樣座標務必套用同一變換至全套圖，正確處理法線方向。RGB 一律線性浮點 0 至 1，轉存底色使用 sRGB。資料圖保持線性，遮罩 1 為選取。OpenCV 的 BGR 來源先明確轉為 RGB。

## 第一階段　照片處理

使用 [vision_photo](../scripts/vision_photo.py)。先校正 EXIF 方向、鏡頭、比例和色卡，保留原片。

- 01 undistort 用相符拍攝尺寸的鏡頭內參與畸變係數校正。無量測值就標未驗證。
- 02 rectify 自動搜尋大面積四邊形，或依左上、右上、右下、左下指定平面角點。檢視結果並記錄矩陣，非正方形注意物理比例，勿拉伸表面。
- 03 white_balance 只依指定中性灰遮罩求增益，缺少可靠色卡時保留原色。
- 04 lighting 輸出低頻亮度場與範圍比，區分照明與材質天然色差。真實照片採反射邊界，平鋪圖採週期邊界。
- 05 highlights 找過曝、近白峰值，金屬、白漆和石英可能誤判，僅供檢視。
- 06 denoise 雙邊濾波。用原尺寸細節與 27 項檢查確認是否傷及細紋。
- 07 align 以 ORB、比率檢驗與 RANSAC 對齊同一平面。純位移優先採可信的相位相關結果。記錄有效區、內點和中位殘差。遮擋與視差不得強行拼接。
- 08 repair 在已核准的小遮罩內修補，保留外側原值。超過 8% 直接拒絕該函式，重新評估取樣或製作策略。

## 第二階段　紋理與接縫

使用 [vision_texture](../scripts/vision_texture.py)。對照單張原圖、3×3、8×8 及實際觀看距離。規則磚面、建築縫、字樣和藝術圖案單獨判讀。

- 09 matches 在未平鋪圖上選取高變異取樣窗，排除重疊原位置再以正規化相關係數搜尋，輸出配對與位置。
- 10 repetition 分析格長邊最多 384 像素，預設取 12、24、48 像素視窗，相關係數門檻 0.84。每尺度最多 14 個錨點，各保留至多三個候選。附低頻偏差第 95 百分位數。候選可能相互重疊，數量與門檻、取樣格及對比有關。
- 11 seam 對重疊區做動態規劃，輸出連續的最低差異路徑和遮罩。確認實體特徵可以銜接。
- 12 multiband 以週期邊界分頻帶混合。各標量同用一個遮罩，混合後從高度重算法線。
- 13 regularity 回傳頻譜峰值占比、方向性與鏡像相似度，只有人工核對過才判定為缺陷。
- 14 sharpening 量測高頻殘差及異常位置，先排除原有結晶和硬邊。
- 15 compare 比較相同物理尺度樣本的平均線性色與四級高頻能量比。無法推定來源或測出真實光學參數。
- 16 repair_mask 依授權區、保護區及羽化範圍產生最後遮罩。保護區永遠優先。此操作不執行 AI，若有授權才沿用離線修補，再用 28 核對。

大面積明暗過強時用 attenuate 在週期邊界取低頻色場，保留位置和高頻，記錄 amount、radius，按原尺寸與主燈斜光複查。此修正為可選美術處理。天然脈絡可能正是需求，不能一律消除。

## 第三階段　造型與相機

使用 [vision_shape](../scripts/vision_shape.py)。先核對焦距、單位、相機、曝光與遮罩格，輪廓不得含背景陰影。未核准模型僅供素模比對。

- 17 outline 保留多連通區、內孔和階層。
- 18 lines 找直線並以交會支持數估消失點，平行線不硬推有限交點。
- 19 ellipses 擬合圓與橢圓並回報中心和直徑。確認遮擋和透視再量尺寸。
- 20 pose 使用已知內參及至少六組非共面對應點，輸出相機外參及像素重投影誤差。OpenCV 世界至相機座標以右、下、前為正。轉 Blender 相機時翻轉相機 Y 與 Z 軸並反轉外參，核對地標與獨立角度。
- 21 overlay 以橘色表示不足、藍色表示多出、綠色表示重疊，附交並比。
- 22 deviation 計算有號輪廓距離場，正值為多出，負值為缺少，單位像素。沒有比例尺不換算公分。

## 第四、五階段　驗收與動作輔助

使用 [vision_checks](../scripts/vision_checks.py)。保留實際量測及限制，靜態與動作分開處理。

- 23 registration 用共同結構的梯度做相位相關，預設容差 0.75 像素。平坦通道或回應低於 0.25 標 UNVERIFIED，另查來源與雜湊。
- 24 normal_height 依實體寬度與凹凸距離重建預期法線，輸出每像素夾角和第 99 百分位數。DX 時僅翻一次綠軸。
- 25 boundary 比較已標示交界與鄰域梯度，排除預期接合縫。取樣不夠則未驗證。
- 26 difference 回傳最大色差與熱區圖。取樣、構圖、色彩管理或曝光不一致就不能歸因。
- 27 detail_loss 在原始細節有效的區域檢視高頻衰減逾 35% 的比例，另查高頻增加與光暈。
- 28 outside 對允許範圍外的每像素核對，預設零容差。遮罩涵蓋整圖時無法驗證外側。
- 29 flow 對固定相機支撐時段的第一幀腳部遮罩做前後向稀疏光流檢查。追蹤點不足或丟失則未驗證，需回到實際骨架和接觸點，不可由像素推論真實滑移距離。
- 30 loop 指定是否含重複末幀，比對關鍵區域的首尾與相鄰步差。完整驗收含原有根運動、關節及接觸資料。

## 驗收與授權

[離線回歸](../scripts/vision_regression.py) 使用合成幾何、紋理和影格，另對已核准樣本執行實際比較。禁止以測試圖替代真實案例。用報告記錄版本、相機與尺度、座標格、門檻、輸出範圍、未驗證項及選用理由。授權、原始素材、快取、函式庫及本機目錄記錄分開保管，交付文檔使用相對位置。對外發布僅可使用核准的公開內容。

OpenCV 5.1 核心採 Apache 2.0。Python 包裝程式採 MIT，預編譯檔的第三方元件另有條款。技能不隨附套件、模型權重、實拍原圖或執行檔。任何再散布前應按具體檔案核對 LICENSE、NOTICE 及第三方條款。素材授權另外審查。

