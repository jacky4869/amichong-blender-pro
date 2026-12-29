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
- Scenario documentation credits Blender Studio CC-BY examples. The referenced Blender Studio model files, test fixtures and external media are not bundled. The [window examples](examples/README.md) contain original Blender renders of two test objects. The [first stone lantern](examples/stone-lantern-v01.md) and [second study](examples/stone-lantern.md) share one original reference made with OpenAI image generation. The project supplies Blender renders, technical views and silhouette overlays derived from this study. The motion tests create synthetic rigs in Blender. No external photographs, texture packs or models were imported.
- Blender, Unreal Engine, Codex, MCP servers and external services are separate products. Their binaries, accounts and service access are not included. Check the terms of any reference material, fonts, models or textures you supply separately.

## Verification

Run `python -IB scripts/integration.py` from the root to compare the bundled bytes with the lock. To check provenance, compare the originals at the pinned commits as well. A matching local lock alone cannot establish who supplied a package.

固定版本、路徑及檔案雜湊可在來源清單中逐一查閱。附帶範本的授權以其 manifest 為準。上游文件中提到的外部素材、軟體及雲端服務不包含在發行檔內。
