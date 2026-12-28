# Contributing · 貢獻指南

[English](README.md) · [繁體中文](README.zh-TW.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

## Reproduce the tests · 重跑測試

Use a **new working copy** in a directory where you can write to its parent. Start in the folder containing `SKILL.md`. Run each command as its own process and wait for exit code 0. If `blender` is outside PATH, replace it with the executable for the desired version. In PowerShell, use `& "path to blender.exe"` before the options. Standalone Python is optional for the first command.

請在新的測試副本中操作。從含有 `SKILL.md` 的目錄開始，確保上一層可寫。分別執行下列指令，確認每次結束碼為 0。第一行可用獨立 Python 預先校驗，後兩行也會校驗來源。若找不到 `blender`，請改用已安裝的執行檔完整路徑。

```sh
python -IB scripts/integration.py
blender --background --factory-startup --disable-autoexec --threads 4 --python-exit-code 7 --python scripts/regression.py -- ../amichong-qa/flow-01
blender --background --factory-startup --disable-autoexec --threads 4 --python-exit-code 7 --python scripts/production_regression.py -- ../amichong-qa/checks-01
```

**Use fresh output names for every run.** The scripts create their own output directories and refuse existing ones. Keep assertions enabled. These suites construct fixtures, bake maps, save files and reset the test scene. Never paste them into a live scene, attach a project file or reuse a simulated approval.

**每次都要指定尚不存在的新目錄。** 腳本會自己建立輸出資料夾。保留 Python 斷言。測試會生成物件、烘焙、存檔及重設測試場景，禁止在工作場景中執行或附加專案檔。測試中的模擬同意不得套用到實際製作。

| Evidence · 證據 | Pass condition · 通過條件 |
|---|---|
| `integration.py` | 269 files, 44 guides, 45 EL tools, 18 Scenario modules |
| `flow-01/results.json` | `smoke` = `OK`, no `import_errors`, 6 views, 7 rejected invalid actions, `protected_originals` true, `qa.state` and `reimport.round_trip.state` both `CHECKED` |
| `checks-01/production.json` | `status` = `OK`, 10 entries in `passed`, empty `failed` |
| `flow-01/views/` and `flow-01/review/` | Visually review orientation and wireframe. Inspect regenerated images instead of requiring identical PNG hashes across drivers. 核對方向及布線，不要求不同顯示驅動產生相同位元組。 |

## Submitting a change · 提交變更

- Keep changes small. Describe the failure, OS, Blender version, exact reproduction steps and sanitized results. Include a synthetic example when possible. State whether testing reached Blender, FBX reimport, or the game engine.
- Preserve version-specific human review and named-object boundaries. Test the failure case as well as the expected result. Keep English and Traditional Chinese release instructions in sync.
- To refresh a dependency, review the upstream license and relevant changes, pin a full commit ID, retain the original files and update the lock, catalog, notices and tests together. Preserve Git attributes. Do not fix a failed check by simply accepting a different hash.
- Contributions to the original integration use [GPL-3.0-or-later](LICENSE). Only submit material you are allowed to share.

請附上最小重現方式、作業系統、Blender 版本、去識別化的測試結果，以及實際驗證到哪個階段。更新來源時一併核對授權、固定版本、清單、文件及測試。保留逐版人工確認和指定物件範圍。自製整合層的貢獻沿用 GPL-3.0-or-later。

## Before sharing · 分享前

Review filenames, the staged diff and all image metadata. Never include real client assets, reference images without permission, machine paths, copied confirmation text, raw test output, secrets, local MCP configuration or backup archives. Check ignored patterns as well as tracked files. If you encounter sensitive data, remove it from a proposed submission and contact the maintainer privately without posting the data itself.

逐一檢查檔名、待提交差異及圖片內嵌資訊。不要提交客戶資產、未獲授權的參考圖、個人路徑、真實對話、原始測試輸出、金鑰、本機 MCP 設定或備份壓縮檔。`.gitignore` 只能協助排除部分內容，仍須人工檢查。
