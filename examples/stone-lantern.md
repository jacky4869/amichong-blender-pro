# Japanese stone lantern

A single reference, twelve saved Blender checkpoints and three rounds of geometry checks.

| Reference | Approved blockout | Carved stone study | Studio render |
|:---:|:---:|:---:|:---:|
| ![Original reference](stone-lantern/reference.png) | ![Blockout with plain openings](stone-lantern/03-blockout.png) | ![Carved clay study](stone-lantern/06-relief.png) | ![Finished granite lantern](stone-lantern/12-master.png) |

The first image was generated with OpenAI image generation for this exercise. Every subsequent image is a Blender render of the working geometry. The model was built and inspected in Blender 5.3.0. The public example contains images and instructions. Save your own working files in a project folder. Use the numbered image names for matching saves, from `01-base.blend` through `12-master.blend`.

## 1. Start with the shape

> Use $amichong-blender-pro to block out the stone lantern in this reference. Assume a height of 1,500 mm. Save each step. Show six labelled views and the measured dimensions, then wait for my decision.

The reference gives no physical scale. Its projected roof span is about 49% of the visible height. In the model, the actual roof width along X is 556 mm. The oblique image also shows depth, so measuring the entire projected width would make the roof too wide.

| 01 · Foot and shaft | 02 · Tray and chamber | 03 · Roof and finial |
|:---:|:---:|:---:|
| ![Base at floor level](stone-lantern/01-base.png) | ![Square front and circular side cutouts](stone-lantern/02-chamber.png) | ![Full blockout](stone-lantern/03-blockout.png) |
| 516 × 516 × 745 mm | 516 × 516 × 1,100 mm | 556 × 556 × 1,500 mm |
| 6 meshes · 344 triangles | 12 meshes · 632 triangles | 17 meshes · 1,060 triangles |

1. Set the base at Z = 0. Stack two octagonal steps, the lower seat, the tapered shaft and its collars. The top of the assembly is 745 mm above the ground.
2. Place the tray between 831 and 878 mm. Seat the chamber on it. Cut a 170 × 170 mm square opening facing −Y and a 128 mm diameter circular opening at +X. The back and left sides were hidden in the reference and were provisionally modeled as solid.
3. Start the roof support at 1,100 mm. Build upturned corners and a simple pointed crown. Compare the silhouette from a similar camera angle. Reopen the save and check the bounds and counts.

**First correction**

The [first studio preview](stone-lantern/00-studio-initial.png) had a gray horizon and washed-out highlights. For the [corrected preview](stone-lantern/01-base.png), camera rays saw a white background and the three area lights ran at 38% of their initial power. The mesh count and triangle count stayed the same.

## 2. Stop at the six-view review

| Front | Back | Left |
|:---:|:---:|:---:|
| ![Square front opening](stone-lantern/views/01_front.png) | ![Solid back](stone-lantern/views/02_back.png) | ![Solid left side](stone-lantern/views/03_left.png) |
| **Right** | **Top** | **Three-quarter** |
| ![Round right opening](stone-lantern/views/04_right.png) | ![Front toward bottom of page](stone-lantern/views/05_top.png) | ![Both openings visible](stone-lantern/views/06_three_quarter.png) |

Each view fits its own bounds. Check direction using the square window. When you face it, the circular opening is on your right. Up is +Z. Confirm the shape, proportions and orientation of the exact revision before proceeding.

The user approved v01 after this review. The detail session reopened its saved file, hid the original collection and used independent copies. An approval from this example cannot authorize another model.

## 3. Shape the stone before adding color

> On a copy of my approved version, refine the roof and the collar profiles. Add a recessed grille and carve the lotus relief. Compare the profiles in neutral clay with the camera locked. Keep the approved dimensions.

| 04 · Profile pass | 05 · First carving | 06 · Refined relief |
|:---:|:---:|:---:|
| ![Continuous roof and turned rings](stone-lantern/04-profiles.png) | ![First lotus carving](stone-lantern/05-carving.png) | ![More distinct petal boundaries](stone-lantern/06-relief.png) |
| 69,572 triangles | 205,324 triangles | 318,636 triangles |

- Sweep the four roof faces along a common cross-section. Keep the eaves thick at the edge. Increase the round aperture from 16 to 96 segments, then soften the stone edges individually.
- Seat the grille inside the 24 mm wall. Split the horizontal bars where they meet the verticals. Two thin diffuser panels sit behind the openings.
- Offset the radius of the stone itself to form 12 petals on each support and eight on the finial. In the first pass the lower petals merged in flat light. Deepen the incisions, tighten the contour and check the same angle again.

| Before · shallow separation | After · clearer relief |
|:---:|:---:|
| ![First lower relief](stone-lantern/petal-before.png) | ![Revised relief with a defined rim](stone-lantern/petal-after.png) |

## 4. Separate surface changes from lighting

> Hold the camera and studio lighting fixed for the dry and mossed versions. Then light the chamber and show the changes separately. Keep each material editable.

| 07 · Dry granite | 08 · Moss on shelves | 09 · First light |
|:---:|:---:|:---:|
| ![Dry mineral surface](stone-lantern/07-granite.png) | ![Moss following ledges](stone-lantern/08-moss.png) | ![First illuminated paper](stone-lantern/09-light.png) |

The camera stayed at a 164 mm focal length, 22.5° to the right of the front. Render resolution and sample count varied between proofs.

- In `M_Granite`, combine broad weathering, fissures, dark flakes and fine quartz. The four Noise Texture scales were 8.2, 65, 305 and 903, with one Blender unit per metre. A common object-space origin carries grain across the parts.
- Multiply a height mask by the upward component of the surface normal. Break it up with noise and mix in olive moss on the roof and base. Inspect the vertical shaft for spill.
- Use `M_AgedBronze` on the grille and `M_Washi` for the diffusers. Vary emission with distance from the centre of the chamber and modulate it with paper grain.

## 5. Fix lighting and corner shading

The first light made the paper too bright. Reduce the emission falloff endpoints from 2.15 and 0.51 to 1.34 and 0.30. Set key, fill and rim to 135 W, 45 W and 75 W. Add a 14 W bounce below the tray and raise the world fill from 0.31 to 0.37. The grille and the lower petals become easier to read.

| Before · first light | After · balanced paper |
|:---:|:---:|
| ![Bright paper centre](stone-lantern/lamp-before.png) | ![Paper grain and shaded cells](stone-lantern/lamp-after.png) |

The roof audit flagged 124 sharp transitions with smoothing across them. Replace the corner pull-in with a rounded square profile and ease the rise into each hip. Recheck the ridges with the same camera. Lighting also changed between these two checkpoints, so use the numeric result to distinguish the geometry fix.

| Before · 124 flagged edges | After · 0 flagged edges |
|:---:|:---:|
| ![Pinched front corner](stone-lantern/hip-before.png) | ![Rounded hip transition](stone-lantern/hip-after.png) |

## 6. Test the complete assembly

> Reopen the latest save. Run the geometry checks with their original limits. Tell me which checks were skipped. Capture the failing area, fix it on another revision, and run the same checks again.

| 10 · Balanced | 11 · Reduced sampling | 12 · Studio master |
|:---:|:---:|:---:|
| ![Balanced studio lighting](stone-lantern/10-balance.png) | ![Lower angular density](stone-lantern/11-density.png) | ![Final warm lantern](stone-lantern/12-master.png) |
| 318,636 triangles | 287,244 triangles | 273,278 triangles |

1. The first whole-asset run exceeded the 300,000-triangle inspection limit. EL4CTEO skipped z-fighting and floating checks. This limit belongs to the tool. It is not an asset budget.
2. Reduce the two support rings from 576 to 504 samples and the bud from 432 to 384. With both checks running again, the tool flagged 5,503 potential coplanar triangle pairs on `D17_Bud`.
3. Keep 384 samples in the widest section. Halve the ring count as the radius drops below 35, 18, 9 and 5 mm. Close the final ring at a single apex. Check the result under the same tolerance. The new run returned zero flagged pairs and zero floating parts.

| Before · dense cap | After · adaptive rings |
|:---:|:---:|
| ![Dense edges at a tiny flat tip](stone-lantern/tip-before.png) | ![Wire view of the new apex](stone-lantern/tip-after.png) |

The tip views show real mesh edges with a temporary overlay. The overlay is absent from the saved model.

## What the checks establish

[View the evaluated wireframe](stone-lantern/wire.png) · [Check the reflection pass](stone-lantern/reflection.png) · [Open the reporting guide](../references/multilingual-output.md)

| Check | Studio master |
|---|---|
| Reopened geometry | 31 closed meshes, 136,697 vertices, 273,278 triangles |
| Bounds and orientation | 556 × 556 × 1,500 mm · front −Y · up +Z |
| Original assembly planes | 23 pairs checked, maximum axis gap 0.0001 mm |
| Geometry checks | No reported errors or skipped checks in the final run |
| Aggregate state | **REVIEW** · shared contact faces, flat polygon caps and absent UV maps |
| Delivery scope | Editable procedural materials and a Blender studio render. Texture baking, FBX and UE5 import were not tested on this lantern. |

The main tools were the [integration adapter](../scripts/integration.py), the Scenario blockout and shading tools, the [six-view renderer](../scripts/preview.py), EL4CTEO mesh statistics and QA, the SuperSkill plan and step validators, and custom Blender Python for the profiles and shaders. The evidence covers the stated studio exercise. Check UVs, texture baking and engine export separately if your target requires them.
