# Japanese stone lantern · Reading the stone

[Compare five finishes](https://jacky4869.github.io/amichong-blender-pro/materials/) · [Inspect the correction](https://jacky4869.github.io/amichong-blender-pro/materials/#correction) · [Offline guide](stone-lantern/materials/index.html) · [Original build](stone-lantern.md)

Open the offline guide from an extracted copy with its sibling files intact. Select any two finishes, drag the divider or focus it and use the arrow keys. Switch the light before deciding which features belong to the stone.

## Five routes to a stone surface

| A · Nodes | B · Scan | C · Photo | D · Generated | E · Hybrid |
|:---:|:---:|:---:|:---:|:---:|
| ![Original](stone-lantern/materials/A-studio.png) | ![Library granite](stone-lantern/materials/B-studio.png) | ![Photo PBR](stone-lantern/materials/C-studio.png) | ![Generated base](stone-lantern/materials/D-studio.png) | ![Masked repair](stone-lantern/materials/E-studio.png) |
| [Raking light](stone-lantern/materials/A-rake.png) | [Raking light](stone-lantern/materials/B-rake.png) | [Raking light](stone-lantern/materials/C-rake.png) | [Raking light](stone-lantern/materials/D-rake.png) | [Raking light](stone-lantern/materials/E-rake.png) |

1. Keep the v02 mesh, camera, lamp and moss fixed. The model has 31 mesh parts and 551,740 triangles. Vary the surface of the 17 stone parts. Keep A as the editable procedural reference.
2. Use the licensed granite set for B. Rectify the photograph for C. Remove broad light variation, then recombine registered channels. The first photo tile showed 43.0% broad variation. The v1.6 tile reduced it to 16.4%.
3. Try local SDXL for the colour of D and derive surface response separately. In E, limit the generated tint to a mask on B. The mask covered 7.98% of the tile, 4.84% of base pixels changed and none changed outside it. A controlled repair can preserve mineral grain.
4. Use 1,024 px tiles, a 0.45 m mapping width and 1.4 mm relief for the mapped comparison. Treat photographic and generated scale as estimates. Box projection and height bump drive the studio material. The five-map export also includes both tangent normal conventions. A has no image set to test.
5. Render in Cycles with OptiX at 800 × 1,200 and 32 samples. Rotate the three area lights 83° around world Z for the second pass. Keep the inner lamp fixed. Inspect the lower shaft and carved petals at the same size.

## Correct one channel

| C · Before | C+ · After |
|:---:|:---:|
| ![Original photo colour on the carved base](stone-lantern/materials/C-detail.png) | ![Corrected base, same crop](stone-lantern/materials/F-detail.png) |
| [Studio](stone-lantern/materials/C-studio.png) · [Raking](stone-lantern/materials/C-rake.png) | [Studio](stone-lantern/materials/F-studio.png) · [Raking](stone-lantern/materials/F-rake.png) |

C is a matched rerender of the v1.6 finish within one 8-bit level of the earlier full frames. In a reviewed OpenCV worker use vision_texture.attenuate on the loaded maps with amount 0.62 and radius 0.018 of the shorter tile dimension. Apply the bounded, wrapped low-frequency correction to linear base colour. Export to a new folder. Take only the new BaseColor.png and copy the other four files from the baseline. Compare hashes before rendering. Both normals, height and ORM stayed byte-identical. C+ corresponds to the F filenames.

| Measurement | C | C+ |
|---|---:|---:|
| Blurred luminance range divided by mean | 16.4% | 6.4% |
| Matching patch pairs at 12 / 24 / 48 px | 16 / 3 / 1 | 12 / 2 / 0 |
| Total candidates at correlation threshold 0.84 | 20 | 14 |
| Material checks | 15 / 15 | 15 / 15 |

The search uses a 384 px sample grid. Similar patches may occur naturally. Mineral colours also affect the luminance measurement. Use the 840 × 1,065 crops to judge the result. A separate registration check found insufficient evidence for AO and roughness. No game UVs, bake or UE5 import have been verified for this lantern.

[Run the offline tools](../references/offline-tools.md) · [Source credits and conditions](../THIRD_PARTY_NOTICES.md). The distribution includes the rendered evidence. Source images, libraries, weights, scene files and raw test folders remain separate.

