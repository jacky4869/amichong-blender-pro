# Examples

[Five finishes and one photo correction](stone-lantern-materials.md) · [Interactive material study](https://jacky4869.github.io/amichong-blender-pro/materials/) · [Browse offline after extraction](stone-lantern/materials/index.html)

[Japanese stone lantern v02](stone-lantern.md) documents 13 saves and nine corrections. [Drag between the two editions](https://jacky4869.github.io/amichong-blender-pro/) or [read the original 12-stage guide](stone-lantern-v01.md). For two short, independent regression fixtures, see the window frames below.

## Window frame walkthrough · 窗框範例

[English overview](../README.md) · [繁體中文說明](../README.zh-TW.md) · [Reproduce the renders / 重跑測試](../CONTRIBUTING.md)

Both fixtures come from [regression.py](../scripts/regression.py) in Blender 5.3.0. The blockout and the trim are **two independent test objects**. A successful test never authorizes further work on a real asset.

兩個範例都由 Blender 腳本生成。素模和精度測試件是不同物件，不能視為使用者已確認的前後對照。

## 1. Check handedness · 確認左右方向

> Use $amichong-blender-pro to block out a 1.8 m × 1.2 m window frame. Place the latch on the viewer’s right when viewed from −Y. Show six views and stop for approval.

> 用 $amichong-blender-pro 做寬 1.8 m、高 1.2 m 的窗框素模。正面朝 −Y，從正面看扣件在右側。先給六視圖，等我確認。

| Front · 正面 | Back · 背面 | Top · 頂面 |
|:---:|:---:|:---:|
| ![Front with latch at right](01_front.png) | ![Back with latch hidden by jamb](02_back.png) | ![Top showing projecting latch](05_top.png) |
| **Left · 左側** | **Right · 右側** | **Three-quarter · 斜視** |
| ![Left profile](03_left.png) | ![Right profile](04_right.png) | ![Frame and latch](06_three_quarter.png) |

| Review card · 確認單 | v01 |
|---|---|
| Overall W × D × H · 含扣件外框 | 1,800 × 115 × 1,200 mm |
| Frame depth + latch projection · 框深及突出量 | 85 + 30 mm |
| Front / up · 正面及上方 | −Y / +Z |
| Landmark · 辨識點 | Latch at viewer’s right · 正面看扣件在右 |
| State · 階段 | `WAIT_FOR_USER` · 待人工確認 |

Each view fits its own bounds. Compare measurements using the card. If the reviewer asks for a change, revise the blockout and present a new card. Do not reuse an old confirmation.

各圖分別取景，尺寸請以確認單為準。若回覆「可以，但扣件要移到左邊」，下一步是修改素模並重新展示，等該版本獲准後才能細化。

## 2. Verify a separate trim · 獨立窗框截面測試

![MatCap and wire views of a profiled trim](trim-review.png)

The top row shows MatCap shading. The bottom row shows the triangulation. Front views are on the left. Oblique views on the right reveal the step in the profile.

上排檢視 MatCap 明暗，下排檢視三角網格。左欄為正面，右欄的斜角可看出截面階差。

| Blender round trip · Blender 回讀 | Result · 結果 |
|---|---|
| Object · 物件 | `SM_Test_Trim` |
| W × D × H · 外框 | 1,200 × 80 × 900 mm |
| Triangles before / after FBX · 匯出前及回讀後 | 672 / 672 |
| Pivot · 樞紐 | (0, 0, 0) mm |
| Material slot · 材質槽 | `M_Test` |
| Dimension and pivot tolerance · 尺寸與樞紐容許差 | 0.1 mm |
| UE5 import · 引擎實機匯入 | Untested · 未實測 |

## 3. Try a scoped check · 限定既有物件

> Use $amichong-blender-pro to inspect only SM_Test_Trim on a saved copy. Report the evaluated triangle count, materials and UV issues. Do not repair, export or save anything.

> 用 $amichong-blender-pro 只檢查已存副本裡的 SM_Test_Trim，回報套用修改器效果後的面數、材質與 UV 問題。不要修復、匯出或存檔。

Use the actual name of an object in your own copy. The release contains previews and generator source. Running the tests creates working files in your chosen test directory.

請改用自己副本中的真實物件名稱。發行包只附預覽與生成程式，執行測試才會在指定測試目錄產生工程檔。
