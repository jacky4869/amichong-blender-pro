# amichong Blender Pro

**v1.7.0** · [繁體中文](README.zh-TW.md) · [Examples](examples/README.md) · [Run the tests](CONTRIBUTING.md) · [Licenses](THIRD_PARTY_NOTICES.md)

Use Codex to build Blender assets for Unreal Engine 5 and review character animation. Start a model with six views or an action with a timed pose preview. You decide when the silhouette or the motion is ready for detail. For an existing asset, ask for a specific check or export.

## Japanese stone lantern · Two builds from one reference

**[Open the interactive guide](https://jacky4869.github.io/amichong-blender-pro/)** · [Read the illustrated walkthrough](examples/stone-lantern.md) · [Revisit v01](https://jacky4869.github.io/amichong-blender-pro/v01.html)

| Generated reference | Approved v02 blockout | v01 studio | v02 studio |
|:---:|:---:|:---:|:---:|
| ![White-background reference](examples/stone-lantern/reference.png) | ![Clay with a square front opening and a circular side port](examples/stone-lantern/v02/00-approved.png) | ![First lantern rendered from the comparison camera](examples/stone-lantern/v02/v01-studio.png) | ![Revised base, lotus carving and warm paper light](examples/stone-lantern/v02/11-master.png) |

The highest-scoring blockout had a stretched base. The artist chose a regular octagon instead. [See the shape trials](https://jacky4869.github.io/amichong-blender-pro/#inspect-05), then follow **13 saves and nine repairs** from the approved blockout to the dusk study. Drag across the [paper light](https://jacky4869.github.io/amichong-blender-pro/#repair-08) or compare the [studio and dusk scenes](https://jacky4869.github.io/amichong-blender-pro/#edition-09).

The finished silhouettes overlap the same reference by **92.18% in v01** and **95.47% in v02**. The camera is matched, but the two editions retain their own lighting. This single view measures outline agreement only. The lantern is a studio study with open mesh review notes. The UE5 export tests use separate fixtures.

The ZIP includes both illustrated walkthroughs and the images for offline reading. [Original v01 guide](examples/stone-lantern-v01.md) · [Original light comparison](https://jacky4869.github.io/amichong-blender-pro/#compare-light). Blender project files stay outside the package.

[Report labels and captions](references/multilingual-output.md) follow your language. You can request a separate language for any deliverable.

### One lantern, five stone finishes

[Compare finishes](https://jacky4869.github.io/amichong-blender-pro/materials/) · [Inspect the photo correction](https://jacky4869.github.io/amichong-blender-pro/materials/#correction) · [See the measurements](examples/stone-lantern-materials.md)

| Procedural | Scan | Photo to PBR | Local synthesis | Masked repair |
|:---:|:---:|:---:|:---:|:---:|
| ![Original procedural stone](examples/stone-lantern/materials/A-studio.png) | ![Scanned granite](examples/stone-lantern/materials/B-studio.png) | ![Photographic granite](examples/stone-lantern/materials/C-studio.png) | ![Generated colour](examples/stone-lantern/materials/D-studio.png) | ![Repaired scan](examples/stone-lantern/materials/E-studio.png) |

Switch between studio and raking light. Watch the collar and shaft. A change to base colour alone reduced broad luminance variation from 16.4% to 6.4%. Similar patch pairs fell from 20 to 14. Natural minerals can repeat too. Open the [interactive guide](examples/stone-lantern/index.html) in a browser after extraction for offline viewing.

## Window frame checks

| Blockout · which side is the latch on? | Separate trim · how does the bevel read? |
|:---:|:---:|
| ![Gray window blockout with latch](examples/06_three_quarter.png) | ![MatCap and wireframe inspection of a profiled frame](examples/trim-review.png) |

[See the six-view card and FBX measurements](examples/README.md). The two samples were generated in Blender from independent test meshes.

## Why this project exists

AI-assisted 3D modeling can produce impressive results,
but game development requires more than visually appealing geometry.

Artists need control over proportions, orientation, topology,
UV layouts, materials, and export consistency.

amichong Blender Pro brings these requirements into a
structured, human-in-the-loop workflow for Codex.

The project aims to make AI-assisted 3D asset creation
more predictable, transparent, and accessible to independent
game developers, technical artists, and small studios.

### What makes it different

- Human approval before detailed modeling.
- Version-specific review records and protected originals.
- Ten production checks for static mesh workflows.
- Reproducible local tests without additional API keys.
- Multilingual reports and visual documentation.
- Integration of existing open-source Blender tools
  into a unified Codex workflow.

The goal is to help creators retain artistic control
while reducing repetitive technical work.

## Offline tools in v1.7.0

| Version | What to try |
|---|---|
| [v1.5 Motion](references/motion-lab.md) | 20 tools and 10 rules. Check skin binding, gait, contacts, joints and deformation. Review both takes on one timeline. |
| [v1.6 Materials](references/material-lab.md) | 30 features, 15 automated checks and 10 rules. Make tileable PBR maps from a photo, index a local library and inspect seams, normals and residual lighting. |
| [v1.7 OpenCV](references/vision-lab.md) | 30 image tools. Calibrate photos and cameras, compare silhouettes, locate similar patches and flag local changes and loop issues. |

[Requirements and verification commands](references/offline-tools.md). These workflows need no additional account, API or paid service. Photo tools use separate Python, NumPy and Pillow. OpenCV needs an explicitly reviewed runtime and digest. Optional local SDXL synthesis requires a compatible CUDA environment and approved weights. Nothing downloads automatically. The core Blender workflow remains independent.

## GPU rendering in v1.4.0

Cycles detects compatible devices through OptiX, CUDA, HIP, oneAPI and Metal. Choose a specific GPU or keep automatic selection. Previews, bakes and animations share one queue. Heavy jobs start with a small test. CPU rendering requires your explicit approval for that job.

See the [rendering guide](references/render-resources.md) for device selection, memory checks, localized reports and offline tests. Memory readings depend on the platform. A missing reading cannot satisfy a specified memory budget. Hardware tests cover NVIDIA OptiX and CUDA on Windows. Tests for HIP, oneAPI and Metal use simulated devices.

## Modeling and animation tools from v1.3.0

Version 1.3.0 combined the visual tools developed for v1.2.0 with the character workflow. A higher score can help locate a problem. The artist makes the decision.

| Area | What you can do |
|---|---|
| [Modeling and materials](references/visual-production.md) · 15 features | Fit the camera, compare silhouettes, mark unseen regions and track revisions. Check assembly and clearance, build reusable PBR materials, verify ORM channels and normal conventions, then compare lights or render a turntable. |
| [Character motion](references/character-motion.md) · 15 features | Set gait parameters and joint ranges, plant feet with IK and recover with FK. Inspect sliding, sudden jumps, loop seams, balance, hand contact, interference and root travel. Reopen the exported take in a separate Blender process. |
| [Static mesh checks](references/production.md) · 10 checks | Keep UV0 intact, verify evaluated geometry and materials, protect bake outputs and compare static FBX round trips. |

## Get started

1. Use Blender **5.3.0** for the tested configuration. Choose a skill-aware agent and either background Blender or an existing, trusted Blender MCP connection. Background tests need no MCP server, API key, or additional add-on.
2. Extract `amichong-blender-pro-v1.7.0.zip` to a new, short path. A repository checkout works too. The **same folder** must contain [SKILL.md](SKILL.md), `agents/`, `assets/`, `references/` and `scripts/`. Rename a GitHub source archive's outer folder to `amichong-blender-pro` if needed.
3. Open a terminal in that folder. If standalone Python is available, run the offline integrity check below. Alternatively use Blender’s bundled Python through the [background tests](CONTRIBUTING.md).
4. For a trial, point your agent directly at the root `SKILL.md`. For project discovery in Codex, place the entire folder at `.agents/skills/amichong-blender-pro/` under the project. Keep an existing installation separate. If a host lists nested skills too, select **$amichong-blender-pro** explicitly. Bundled guides are reference material.
5. Work on a saved copy. Put previews, approval records and deliverables in your project. A background process sees only saved data.

```sh
python -IB scripts/integration.py
```

Expected counts are **269 files, 44 guides, 45 EL tools and 18 Scenario modules**. A mismatch means a file is missing or changed. Re-extract a clean copy and keep the included `.gitattributes` for Git checkouts.

## Try it

> Use $amichong-blender-pro to block out a window from my reference. Show front, back, left, right, top and three-quarter views. Give me the size and front axis, then wait for my feedback.

> Use $amichong-blender-pro to inspect only SM_Wall on the saved copy. Report UV overlap, mirrored normals, material slots and evaluated triangles. Make no changes.

> Use $amichong-blender-pro on a copy of my rig. Block one walk cycle. Show the contacts and root travel from three angles. Wait for me to approve the poses and timing before refining it.

> Compare the dry and weathered stone under the same lights. Show the same crop, list the changed parameters and keep both saves.

| Stage | Scope |
|---|---|
| `blockout` | Gray proxy, dimensions, orientation and six views. Stop for the user's review. |
| `detail` | Work on a separate copy of a specifically approved version. Return to review after a major outline or direction change. |
| `inspect` | Review named objects and report issues without automatic fixes. |
| `delivery` | Perform requested lightmap, baking or static FBX work on explicit copies of existing assets. |

A review record ties feedback to one version. The agent must check the user's actual message. A passing test or a record by itself cannot approve a model.

## What the integration adds

| Bundled reference | Role here |
|---|---|
| EL4CTEO v2.1.3 · 28 guides | Blender operations, mesh statistics, UV packing and export |
| Scenario skills-v0.65.0 · 15 guides | Blockout tools, hard-surface review, baking and embedded-image export |
| Blender-Superskill · 1 guide | Plan, build and final review validation |
| amichong integration | One workflow, versioned approval, protected originals, scoped work and ten production checks |

The [ten checks](references/production.md) cover UV0 preservation, lightmap UVs, modifier results, mirrored normals, attachment to the main mesh, evaluated triangle counts, FBX round trips, shared materials and slots, bake output protection, and LOD chains. The [catalog](references/catalog.md) and [adapter guide](references/integration.md) give detailed guidance in Traditional Chinese. The skill responds in the user's language.

## Scope and privacy

- The included motion tests use synthetic rigs. Check the active Action slot before sampling. Verify your rig, weighting, timing and retargeting separately. Sampled clearance checks can miss contacts between frames. FBX readback in Blender does not verify Unreal Engine playback.
- Tested locally with Windows x64, Blender 5.3.0 and Python 3.13. Tests use disposable scenes. Other OS and Blender versions, live MCP and Unreal Editor import are unverified. Some previews need a working graphics context.
- Run `check_export` only in a disposable background Blender. It resets the scene. If an FBX must embed edited pixels, use `export_with_images` on eligible static mesh copies and inspect the reimported pixels separately. Matching geometry cannot prove texture freshness.
- The included local tests use synthetic objects. No cloud service or download is required for them. Review external tools separately. Some upstream documentation describes optional remote services or launchers. A connected agent or MCP server has its own data handling.
- Avoid sharing scene files, absolute paths, approval quotes, logs or credentials. Follow the [contribution guide](CONTRIBUTING.md) when reporting a problem.

## License

The integration and original contributions to the guides and examples are licensed under [GPL-3.0-or-later](LICENSE). The material study identifies CC0 inputs and the conditions of the optional model separately. The three upstream projects retain their MIT notices and applicable file-specific terms. See [third-party notices](THIRD_PARTY_NOTICES.md) for exact revisions, authors and the add-on template declaration. [Changelog](CHANGELOG.md)
