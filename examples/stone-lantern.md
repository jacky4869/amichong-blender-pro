# Japanese stone lantern · v02

[Five finishes and one photo correction](stone-lantern-materials.md) · [Interactive material study](https://jacky4869.github.io/amichong-blender-pro/materials/) · [Browse offline after extraction](stone-lantern/materials/index.html)

[Open the interactive tutorial](https://jacky4869.github.io/amichong-blender-pro/) · [Read the original v01 walkthrough](stone-lantern-v01.md) · [Explore v01 interactively](https://jacky4869.github.io/amichong-blender-pro/v01.html)

The second build started with the same white-background reference as v01. Its most useful lesson came before the carving. The silhouette that scored highest had a stretched base. The artist chose the slightly lower-scoring shape with a regular octagon.

| Reference | v01 master, reframed | v02 master | v02 dusk |
| :---: | :---: | :---: | :---: |
| ![Generated concept](stone-lantern/reference.png) | ![Original model with the comparison camera](stone-lantern/v02/v01-studio.png) | ![New studio master](stone-lantern/v02/11-master.png) | ![Same subject in a blue studio](stone-lantern/v02/12-dusk.png) |

OpenAI image generation supplied the single reference. The study used amichong Blender Pro and Blender 5.3.0. The images that follow are Blender views, renders and measured overlays. Filenames refer to working saves in the original project. This guide includes the images and instructions. Keep your own saves outside the skill.

## 1. Establish scale and direction

> Use $amichong-blender-pro to block out the lantern from this reference. Use a provisional height of 1,500 mm. Save the base, chamber and complete clay model separately. Show six views and the assumptions about hidden surfaces. Wait for my decision.

The single view supplies no absolute scale. Set +Z up and place the foot on Z = 0. Work in millimeters. Measure the horizontal span in the mesh because the visible span in a perspective image includes depth.

| Clay save | Assembly | Height | Meshes | Triangles |
|---|---|---:|---:|---:|
| `01-base.blend` | Stack two steps, the lower seat, shaft and collars | 745 mm | 6 | 824 |
| `02-chamber.blend` | Fit the upper seat, tray and open chamber | 1,100 mm | 12 | 1,240 |
| `Toro-v02.blend` | Add the roof, upturned corners and bud | 1,500 mm | 17 | 2,772 |

### Three attempts at the footprint

Compare the [original v01 clay](stone-lantern/v02/v01-clay.png) and [v02 clay](stone-lantern/v02/v02-clay.png) with a locked camera. On the overlays, gray is common area, red is missing and blue extends past the reference.

| v01 · 92.57% | Seat and eaves · 95.18% | Roof and corners · 96.08% | Regular octagon · 95.59% |
| :---: | :---: | :---: | :---: |
| ![v01 · 92.57%](stone-lantern/v02/draft-0.png) | ![Seat and eaves · 95.18%](stone-lantern/v02/draft-1.png) | ![Roof and corners · 96.08%](stone-lantern/v02/draft-2.png) | ![Regular octagon · 95.59%](stone-lantern/v02/draft-3.png) |

The first trial widened the seat. The next revised the roof curve and corners, but X and Y spans differed. The final blockout restored a regular octagonal base with equal spans of 621.294 mm. The visible loss of 0.49 percentage points was an acceptable trade for four-way symmetry.

## 2. Stop for six-view approval

| Front · −Y | Back · +Y | Left · −X |
| :---: | :---: | :---: |
| ![Front · −Y](stone-lantern/v02/clay-front.png) | ![Back · +Y](stone-lantern/v02/clay-back.png) | ![Left · −X](stone-lantern/v02/clay-left.png) |

| Right · +X | Top · +Z | Three-quarter |
| :---: | :---: | :---: |
| ![Right · +X](stone-lantern/v02/clay-right.png) | ![Top · +Z](stone-lantern/v02/clay-top.png) | ![Three-quarter](stone-lantern/v02/clay-three_quarter.png) |

The front square measures 170 × 170 mm. When you face it, the circular opening on your right measures 128 mm in diameter. The two unseen sides were assumptions until the artist confirmed solid walls on the left and back. Each view fits its own bounds.

The artist approved the shape, proportions and direction of this exact v02 blockout. For a new build, stop here and wait for its own approval. Preserve the approved file. Reopen it and work on independent copies. The screen shown at stage 00 is a studio retake of that same model.

## 3. Follow the 13 saves

[Step through the build](https://jacky4869.github.io/amichong-blender-pro/#build). Saves 03 and 04 both branch from 02. Saves 07 and 08 both branch from 06. The later variant replaces the first pass in each case. Stacking the two would double the effect.

| Working save and render | Triangles | Operation and check |
|---|---:|---|
| [00-approved.blend](stone-lantern/v02/00-approved.png) | 2,772 | **Blockout.** Open the saved v02 blockout and keep its 17 stone parts intact. The studio image here uses a copy with temporary lights. The approval views show the original clay. Face the square opening at −Y. The circular port belongs on your right at +X. The left and rear walls stay solid. Stop here on a new project until the artist approves this exact revision. |
| [01-profiles.blend](stone-lantern/v02/01-profiles.png) | 177,788 | **Profiles.** Copy each mesh independently. Round the base and collars, raise the circular port from 16 to 128 segments and sweep the four roof edges through a shared curved profile. The first bevel narrowed the base to 617.931 mm. Compensate in the profile and measure the evaluated geometry. This save restores the approved 621.294 mm span. |
| [02-carving.blend](stone-lantern/v02/02-carving.png) | 259,412 | **Carving.** Recess 12 bronze pieces in the square opening to form nine panes. Fit one 1.8 mm washi diffuser behind each opening. Keep the stone, metal and paper separate. Count the assembly. The 17 stones, 12 grille pieces and two sheets make 31 meshes. The first carving sets 12 petals below, 14 under the tray and six around the bud. |
| [03-relief.blend](stone-lantern/v02/03-relief.png) | 551,740 | **Relief A.** From save 02, add rings to the lotus seats and bud. Vary the radius around each ring to cut grooves and lift the petal ribs. Raise the four diagonal hips of the roof. Trace a highlight toward the eave. It should narrow gradually. The roof reads well here, but the lower sides of the bud still turn sharply. |
| [04-lotus.blend](stone-lantern/v02/04-lotus.png) | 551,740 | **Relief B.** Return to 02 for a second carving pass. Reshape the radial curve at the bud, smooth its roots locally and describe the inner arcs of the lower petals in the same stone mesh. Compare the bud against 03. Both versions have 551,740 triangles. The softer turn comes from the shape of the rings. Check that the tip stays at 1,500 mm. |
| [05-granite.blend](stone-lantern/v02/05-granite.png) | 551,740 | **Granite.** Use five layers of 3D noise to drive warm color variation, mineral grains, roughness and small bumps. Give bronze and washi their own shaders. Raise the studio and world light levels for the shaded stone. Large flakes compete with the carved lines. Use this frame as the dry baseline. The light changed after clay, so use saves 05 and 06 to judge the grain. |
| [06-minerals.blend](stone-lantern/v02/06-minerals.png) | 551,740 | **Minerals.** Keep the lights fixed. Increase the mica Noise Texture Scale from 262 to 435 and the crystal scale from 742 to 925. Reduce dark flecks and lower Bump Distance from 3.25 to 2.05 mm. Compare the lower seat at the same magnification. A petal edge should remain visible across several grains. These values belong to this model and its texture coordinates. |
| [07-moss.blend](stone-lantern/v02/07-moss.png) | 551,740 | **Moss A.** Start from 06. Estimate moisture from roof normals, likely rain paths and contact zones. Darken step joints and the roots of the petals by height. Add a small amount of raised growth. Bright patches spill over the hip. At a mask weight above 0.34, 12,376 roof vertices qualify. The roof also has one smoothing flag. The mask estimates exposure from the shape. |
| [08-weather.blend](stone-lantern/v02/08-weather.png) | 551,740 | **Moss B.** Start again from 06 so the two displacements cannot stack. Reduce the lift, break up the patches, exclude the ridge and darken the recesses. At the same threshold, 9,108 vertices remain. The roof smoothing flag clears. The count describes sampled vertices. It does not measure the surface area covered by moss. |
| [09-glow.blend](stone-lantern/v02/09-glow.png) | 551,740 | **Glow.** Place one point light near the center of the chamber. Start at 2.20 W with a 33 mm radius. Use a single-layer transmission approximation on the two washi panels. Look through the front grille and the round port. The center of the paper has gone bright yellow. Check the closed sides for light leaks before rebalancing. |
| [10-balance.blend](stone-lantern/v02/10-balance.png) | 551,740 | **Balance.** Reduce the point light to 1.06 W and widen its radius to 49 mm. Lower the key and move it to the right. Set the key, fill and rim to 95, 43 and 36 W. Set world strength to 0.398. In the same 60 × 53 pixel patch, the share of green values at or above 250 fell from 93.3% to 0%. Several lights changed. This reading applies only to the sampled patch. |
| [11-master.blend](stone-lantern/v02/11-master.png) | 551,740 | **Master.** Reopen the studio save. At Z = 184 mm, rebuild the bottom 9.5 mm of the lower lotus seat and adjust the smoothing. Rerun the checks with capacity for 600,000 triangles. The count of edges folding back over 150° fell from 996 to zero. The first 300,000-triangle limit skipped two checks. The second run covered the full model. Keep the remaining REVIEW notes. |
| [12-dusk.blend](stone-lantern/v02/12-dusk.png) | 551,740 | **Dusk.** Save a separate dusk scene. Add a dark sweep, a cool rim, ground bounce and a backdrop light. Set the chamber lamp to 2.48 W and use AgX at +0.18 EV. The studio and dusk files were reopened and their lantern geometry matched. The camera is fixed. The blue setting is a lighting study with no night photograph for reference. |

| Carved clay | Dry granite | Localized moss | Balanced light |
| :---: | :---: | :---: | :---: |
| ![Carved clay](stone-lantern/v02/04-lotus.png) | ![Dry granite](stone-lantern/v02/06-minerals.png) | ![Localized moss](stone-lantern/v02/08-weather.png) | ![Balanced light](stone-lantern/v02/10-balance.png) |

## 4. Reproduce a correction

> On the approved working copy, keep the view fixed. Save a version before changing the surface. Tell me which controls changed and show the same crop again. Report the local measurement and anything it cannot establish.

[Drag between the repairs](https://jacky4869.github.io/amichong-blender-pro/#compare). Use the two labels under a pair to isolate a frame. Arrow keys move the divider. Home and End show the extremes. The original images are linked below.

| Repair | Before | After | Change and evidence |
|---|---|---|---|
| [Clay exposure](https://jacky4869.github.io/amichong-blender-pro/#repair-01) | [First proof](stone-lantern/v02/proof.png) | [Retake](stone-lantern/v02/00-approved.png) | The roof vanished into the white backdrop. Set the three lights to 41.6% of their initial power and lower the world strength from 0.25 to 0.118. In the fixed roof sample, the share of pixels at or above 250 in all three channels fell from 100% to 0%. Check the roof edge before revising the mesh. |
| [Eave profile](https://jacky4869.github.io/amichong-blender-pro/#repair-02) | [00 · Faceted](stone-lantern/v02/eave-flat.png) | [01 · Swept](stone-lantern/v02/eave-swept.png) | The blockout casts triangular bands under the upturned corner. Sweep connected rings through a rounded section while preserving the rise at all four corners. Follow the underside into the tip. The band should turn continuously without a diagonal break. |
| [Roof hip](https://jacky4869.github.io/amichong-blender-pro/#repair-03) | [02 · Shallow](stone-lantern/v02/hip-low.png) | [03 · Raised](stone-lantern/v02/hip-high.png) | The first hip fades into the slope. Lift its centerline and cut a shallow channel down each side. Follow the stripe of light from the roof toward the corner. It should change width as the hip turns. |
| [Lotus ribs](https://jacky4869.github.io/amichong-blender-pro/#repair-04) | [02 · First cut](stone-lantern/v02/seat-shallow.png) | [04 · Carved](stone-lantern/v02/seat-cut.png) | The lower petals merge in flat light. Deepen the radial grooves and shape the pointed tips and the central rib in the same mesh. Move the divider across a valley between petals. A continuous shadow separates the two layers. |
| [Bud contour](https://jacky4869.github.io/amichong-blender-pro/#repair-05) | [03 · Abrupt](stone-lantern/v02/bud-sharp.png) | [04 · Rounded](stone-lantern/v02/bud-round.png) | The lower side of the bud turns almost vertically. Redistribute thickness along a continuous curve, then smooth only the roots. Check the outer arc against the white background. Both variants start from 02 and preserve the peak height. |
| [Grain size](https://jacky4869.github.io/amichong-blender-pro/#repair-06) | [05 · Coarse](stone-lantern/v02/grain-bold.png) | [06 · Fine](stone-lantern/v02/grain-fine.png) | Dark grains interrupt the petal edges. Increase the two noise scales from 262 and 742 to 435 and 925. Reduce Bump Distance from 3.25 to 2.05 mm. Compare the same carving under identical lights. A readable groove is a better guide to scale than an isolated material swatch. |
| [Moss coverage](https://jacky4869.github.io/amichong-blender-pro/#repair-07) | [07 · First mask](stone-lantern/v02/moss-a.png) | [08 · Revised](stone-lantern/v02/moss-b.png) | The first growth crosses the stone hip. Reduce displacement and open gaps along the crest in a fresh branch from 06. Roof vertices above weight 0.34 fell from 12,376 to 9,108. One roof smoothing flag cleared. Watch the ridge emerge on the right. |
| [Paper light](https://jacky4869.github.io/amichong-blender-pro/#repair-08) | [09 · 2.20 W](stone-lantern/v02/hot.png) | [10 · 1.06 W](stone-lantern/v02/amber.png) | A bright yellow center hides the paper. Enlarge the lamp radius from 33 to 49 mm, reduce its power and reposition the key. Compare the central pane and the right wall. In one fixed crop the share of pixels with a green value of at least 250 fell from 93.3% to 0%. This is a local color check. |
| [Hidden folds](https://jacky4869.github.io/amichong-blender-pro/#repair-09) | [10 · 996 edges](stone-lantern/v02/folds.png) | [11 · 0 edges](stone-lantern/v02/smooth.png) | The full view hides a fold under the lower seat. Rebuild the bottom 9.5 mm above the 184 mm bearing plane and correct the shading. The visible difference is subtle. Count edges folding back over 150° after reopening, then verify that the seat still meets the base. |

| 05 · Dry stone with coarse flecks | 06 · Finer grains under the same lights |
| :---: | :---: |
| ![05 · Dry stone with coarse flecks](stone-lantern/v02/grain-bold.png) | ![06 · Finer grains under the same lights](stone-lantern/v02/grain-fine.png) |

| 09 · Lamp at 2.20 W | 10 · Lamp at 1.06 W with revised studio lighting |
| :---: | :---: |
| ![09 · Lamp at 2.20 W](stone-lantern/v02/hot.png) | ![10 · Lamp at 1.06 W with revised studio lighting](stone-lantern/v02/amber.png) |

The paper sample uses x = 267–326 and y = 282–334 in the 786 × 553 crop. Count pixels whose green channel reaches 250 on an 8-bit scale. The 93.3% and 0% readings apply to this window patch. Some other parts of the image can still be bright.

## 5. Compare the two finished editions

[Open the original v01 delivery image](stone-lantern/12-master.png) to see its historical framing. The comparison below uses a new render of the original model with the same camera as v02. Each model retains its own materials and light rig.

| Measurement | v01 master | v02 master |
|---|---:|---:|
| X and Y span | 556 mm | 621.294 mm |
| Height | 1,500 mm | 1,500 mm |
| Meshes | 31 | 31 |
| Triangles | 273,278 | 551,740 |
| Lower seat outline | 85.83% | 96.51% |
| Roof outline | 90.18% | 96.03% |
| Overall outline | 92.18% | 95.47% |

| v01 finished silhouette | v02 finished silhouette |
| :---: | :---: |
| ![v01 finished silhouette](stone-lantern/v02/v01-outline.png) | ![v02 finished silhouette](stone-lantern/v02/outline.png) |

The difference is **+3.29 percentage points** in silhouette intersection over union. Divide the shared area by the area covered by either mask. Exclude ground shadows and fill internal openings. The fitted camera used a 36 mm sensor width and a 273.65625 mm lens at 1,024 × 1,536. The 13 anchors had about 5.13 px root mean square error. Display renders use 249.5745 mm to allow a margin.

The final v02 outline is slightly below its own clay score of 95.59%. The base projects about 14 px below the reference. There is no independent reference view. Neither unseen geometry nor the accuracy of materials and lighting can be established with this score.

| Same feature | v01 detail | v02 detail |
|---|---|---|
| Crown | [Open v01](stone-lantern/v02/v01-bud.png) | [Open v02](stone-lantern/v02/bud.png) · Eight narrow petals became six fuller lobes. Follow the outside curve from the collar to the tip. |
| Eave | [Open v01](stone-lantern/v02/v01-edge.png) | [Open v02](stone-lantern/v02/edge.png) · The deeper edge carries a raised hip flanked by two shallow channels. Watch how the highlight reaches the corner. |
| Window | [Open v01](stone-lantern/v02/v01-window.png) | [Open v02](stone-lantern/v02/window.png) · The grille frames a more even amber glow. One lamp now illuminates two fiber-textured washi panels. |
| Seat | [Open v01](stone-lantern/v02/v01-seat.png) | [Open v02](stone-lantern/v02/seat.png) · The broader seat makes room for a second layer of petals. Look at the sliver of shadow above the octagonal step. |

## 6. Check the master after reopening

[Inspect six final views](https://jacky4869.github.io/amichong-blender-pro/#inspect-2) · [Rear and left walls](stone-lantern/v02/rear.png) · [Wireframe](stone-lantern/v02/wire.png) · [Reflection test](stone-lantern/v02/reflect.png) · [Isolated lights](https://jacky4869.github.io/amichong-blender-pro/#inspect-4) · [Full studio render](stone-lantern/v02/full.png)

- All 31 meshes were closed. The largest gap across 23 stone support planes was 0.0001 mm. The minimum sampled wall thickness was about 24 mm. Each solid side passed 169 ray tests. The front and right openings were checked separately.
- Raising the inspection capacity to 600,000 allowed the complete 551,740-triangle mesh to be checked. EL4CTEO reported no floating pieces or same-facing coplanar overlaps. Scenario passed. The combined status stays **REVIEW** for contact faces, flat polygon caps, nonplanar quads, shading flags and missing UVs.
- The studio and dusk saves reopened with identical subject geometry. Dusk changes the lighting, background and color management. It has no independent night reference.
- This study covers a high-detail Blender model. A game mesh, UVs, baking, FBX and Unreal Engine import remain unverified for this lantern. General skill regression tests cannot certify the model for those uses.

Use the [visual workflow](../references/visual-production.md) for reference alignment and material reviews, the [integration adapter](../scripts/integration.py) for mesh checks and the [reporting guide](../references/multilingual-output.md) for a new report in the chosen language.

## Image index for offline review

The [interactive guide](https://jacky4869.github.io/amichong-blender-pro/) runs on GitHub Pages. The Markdown walkthrough and these images also work from an extracted release without a network connection.

| Check | Frames |
|---|---|
| Master views | [Front](stone-lantern/v02/final-front.png) · [Back](stone-lantern/v02/final-back.png) · [Left](stone-lantern/v02/final-left.png) · [Right](stone-lantern/v02/final-right.png) · [Top](stone-lantern/v02/final-top.png) · [Three Quarter](stone-lantern/v02/final-three_quarter.png) |
| Lights | [Key](stone-lantern/v02/key.png) · [Fill](stone-lantern/v02/fill.png) · [Rim](stone-lantern/v02/rim.png) · [Point](stone-lantern/v02/point.png) · [World](stone-lantern/v02/world.png) · [Combined](stone-lantern/v02/combined.png) |
| Carving and wear | [Upper lotus](stone-lantern/v02/neck.png) · [Roof](stone-lantern/v02/roof.png) |
