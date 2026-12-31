# Changelog · 版本紀錄

## v1.7.0

Review skinned character motion with 20 tools and 10 rules. Build and check PBR materials with 30 features, 15 checks and 10 rules. Inspect references, maps and motion with 30 optional OpenCV tools. Compare five real lantern finishes and a controlled colour correction in the English guide. Use local workers without additional APIs or automatic downloads.

整合 20 項動作工具及 10 項規範、30 項材質功能及 15 項檢查與 10 項規範、30 項選配 OpenCV 影像工具。英文教學加入石燈籠五種材質和同一張實拍底色修正的對比。各流程在本機運作，不增加外部 API 或自動下載。

## v1.4.0

Cycles now detects usable GPUs across five backends. Render jobs run one at a time, check memory and test heavy workloads at low resolution. CPU rendering requires explicit approval for each job.

Cycles 自動偵測五種後端的可用 GPU，按順序執行算圖、檢查顯存，大量工作先以小圖試算。每次 CPU 算圖都需要使用者明確同意。

## v1.3.0

Compare reference silhouettes, refine procedural materials and inspect character motion in Blender. The second stone lantern study documents 13 saves and nine repairs. The original walkthrough remains available.

新增參考圖輪廓比對、程序材質、角色動作檢查與動畫 FBX 回讀。日式石燈籠 v02 記錄 13 個存檔階段和 9 組修正，保留 v01 完整教學。

### Visual workflow · v1.2.0

The 15 visual and material checks first developed for v1.2.0 ship here together. They cover camera alignment, silhouettes, inferred regions, assembly, revision tracking, reusable surfaces, packed textures, clearance sampling, lighting and turntables.

本次合併收錄 v1.2.0 開發的 15 項功能，涵蓋輪廓對位、推測區、組裝、修正歷程、材質與貼圖、動態間隙抽樣、分燈及轉台。

### Character motion · v1.3.0

Plan an action, block the key poses and wait for the artist’s decision. The 15 motion checks include gait, support, joint limits, foot drift, loop seams, prop contact, root travel and FBX readback in a second Blender process.

新增 15 項動作功能，先確認關鍵姿勢和節奏，再檢查步態、支撐、關節範圍、滑腳、循環、持物、根骨移動及獨立程序的 FBX 回讀。

## v1.1.0

Choose a language per deliverable. Create six-view sheets and before-and-after reports. Follow a Japanese stone lantern from one reference through twelve Blender saves, including carving, procedural granite, lighting and mesh repairs.

依交付對象指定語言，製作六視圖與修正前後報告。新增日式石燈籠英文實作，以一張參考圖和十二個 Blender 存檔階段示範雕刻、程序化花崗岩、照明與網格修正。

## v1.0.0

First public distribution of the Blender static asset workflow. The release number describes this integration. Upstream projects keep their own version numbers.

- Review new shapes through six orthographic views with a version-specific approval record. Keep originals and approved blockouts separate from editable working copies.
- Use `inspect` for scoped checks and `delivery` for requested work on existing static mesh copies. Keep geometry, embedded-image checks and Unreal import evidence separate.
- Run ten production checks for UV0, lightmaps, modifiers, normals, contacts, triangle counts, FBX, material slots, bake outputs and LOD chains.
- Bundle EL4CTEO v2.1.3, Scenario skills-v0.65.0 and Blender-Superskill `d0c45d5c05` with the [exact revisions and licenses](THIRD_PARTY_NOTICES.md).
- Include [English](README.md) and [繁體中文](README.zh-TW.md) instructions, [synthetic examples](examples/README.md) and two reproducible Blender regression suites.

首次公開發行版整合素模六視圖、逐版人工確認、既有成品的指定檢查與交付、十項專項測試及三套固定版本來源。支援範圍與已知限制見 [繁體中文說明](README.zh-TW.md)。
