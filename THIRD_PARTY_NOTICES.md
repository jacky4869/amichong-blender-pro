# Third-party notices · 第三方授權

## Scope of this release

The amichong Blender Pro integration is distributed under the GNU General Public License, version 3 or any later version (**GPL-3.0-or-later**), without warranty. This covers the original root skill, agent configuration, scripts, documentation, packaging, index and synthetic examples. The full license is in [LICENSE](LICENSE). Source is included. The choice of license for the Blender Python integration follows the [Blender Python scripting FAQ](https://www.blender.org/support/faq/).

The three snapshots below retain their copyright notices and original terms. This project is an independent integration. It does not imply author affiliation, endorsement, or ownership of the upstream work.

本專案的自製整合層、說明、索引及合成示例採用 GPL-3.0-or-later。三套上游內容各自保留原始版權聲明及授權。散布本整合版時，請一併保留完整原始碼、[GPL 全文](LICENSE)、本文件及下方三份 MIT 授權，並注意個別檔案的標示。

## Bundled sources

| Project and pinned revision | Included scope | Original license and copyright |
|---|---|---|
| [EL4CTEO/blender-skills · v2.1.3](https://github.com/EL4CTEO/blender-skills/tree/d26a1324ab74b5e1b952b1f7d5e776231d3aae8e) | 28 guides and supporting files, 158 files total | [MIT](assets/BlenderSources/el4cteo/LICENSE) · Copyright (c) 2026 EL4CTEO |
| [scenario-labs/skills · skills-v0.65.0](https://github.com/scenario-labs/skills/tree/b203e84d4452d3c387e6f35cb5e1c785e304ec54) | Blender subset, 15 guides and supporting files, 100 files total | [MIT](assets/BlenderSources/scenario/LICENSE) · Copyright (c) 2026 Scenario Inc. |
| [powerhouse90/Blender-Superskill · d0c45d5c05](https://github.com/powerhouse90/Blender-Superskill/tree/d0c45d5c059bb31d417d7b3d7bc20907fbfea58e) | One guide and supporting files, 11 files total | [MIT](assets/BlenderSources/superskill/LICENSE) · Copyright (c) 2026 powerhouse90 |

The [source lock](assets/BlenderSources/sources.lock.json) records the full commit IDs, original paths, local paths, sizes and Git blob IDs of all 269 upstream files. Each file is included byte-for-byte. No upstream repository history is included. The lock and the integration adapter are maintained here. Links inside upstream documents may refer to parts of the upstream repositories outside these subsets.

### Individual notices and exclusions

- EL4CTEO's [Blender add-on template manifest](assets/BlenderSources/el4cteo/skills/blender-addon-development/assets/addon_template/blender_manifest.toml) declares `SPDX:GPL-3.0-or-later` for that template. Its placeholder maintainer is sample data. The template is included as a reference and is never installed by this integration.
- Scenario documentation credits Blender Studio CC-BY examples. The referenced Blender Studio model files, test fixtures and external media are not bundled. The [window examples](examples/README.md) contain original Blender renders of two test objects. The [first stone lantern](examples/stone-lantern-v01.md) and [second study](examples/stone-lantern.md) share one original reference made with OpenAI image generation. The project supplies Blender renders, technical views and silhouette overlays derived from this study. The motion tests create synthetic rigs in Blender. The original modeling walkthroughs use no external photographs, texture packs or models. The additional material study has separate inputs listed below.
- Blender, Unreal Engine, Codex, MCP servers and external services are separate products. Their binaries, accounts and service access are not included. Check the terms of any reference material, fonts, models or textures you supply separately.

## Verification

Run `python -IB scripts/integration.py` from the root to compare the bundled bytes with the lock. To check provenance, compare the originals at the pinned commits as well. A matching local lock alone cannot establish who supplied a package.

固定版本、路徑及檔案雜湊可在來源清單中逐一查閱。附帶範本的授權以其 manifest 為準。上游文件中提到的外部素材、軟體及雲端服務不包含在發行檔內。

## Additional lantern renders and optional software

The [v02 material study](examples/stone-lantern-materials.md) distributes original rendered views and measurements. The GPL terms for our contributions do not change the status of the underlying CC0 assets or relicense a model. No external photograph, scan set, weight, prompt, reference video, rig or Blender project is bundled as a source file.

| Use | Provenance and limits |
|---|---|
| B and E | Charlotte Baglioni, [Granite Tile 03](https://polyhaven.com/a/granite_tile_03), [Poly Haven CC0](https://polyhaven.com/license). Commercial reuse and adaptation of the asset are permitted. |
| C and C+ | Tomwsulcer, [Granite slab up close](https://commons.wikimedia.org/wiki/File:Granite_slab_up_close.jpg), CC0 1.0. Commercial adaptation is permitted. The study uses a rectified and rebalanced derivation. |
| D and E | Selected colour and masked contributions generated locally with SDXL Base 1.0. [CreativeML Open RAIL++-M](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/blob/main/LICENSE.md) includes use restrictions. The licensor generally claims no rights in outputs. Users remain responsible for lawful use. This review covers the stone illustration only. It grants no model distribution rights or exclusivity. |
| C+ analysis | [OpenCV 5.1](https://opencv.org/license/) uses Apache-2.0. The [Python packaging scripts](https://github.com/opencv/opencv-python#licensing) use MIT. Binary packages carry additional terms including LGPL-2.1 for FFmpeg. The tested build disabled non-free algorithms. |

Optional external dependencies remain separate. Review their exact builds, applicable notices and bundled components before redistribution. Examples include [NumPy](https://numpy.org/doc/stable/license.html), [Pillow](https://pillow.readthedocs.io/en/stable/about.html#license), [ComfyUI](https://github.com/Comfy-Org/ComfyUI/blob/master/LICENSE), [PyTorch](https://github.com/pytorch/pytorch/blob/main/LICENSE) and [Safetensors](https://github.com/safetensors/safetensors/blob/main/LICENSE). Other model outputs require independent provenance and use review. None of those runtimes or models is included.

原創整合內容依 GPL-3.0-or-later 散布，保留三套上游授權。B、C、C+ 和 E 使用的原始掃描或照片採 CC0，允許商用改作。D、E 的 SDXL 部分須遵守模型使用限制。這次核對僅涵蓋石材示範。發行內容僅含算圖與說明，未附原始素材、權重或外部執行環境。另行散布工具或製作其他商品須依實際內容查核。
