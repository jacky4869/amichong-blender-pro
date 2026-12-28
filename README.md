# amichong Blender Pro

**v1.1.0** · [繁體中文](README.zh-TW.md) · [Examples](examples/README.md) · [Run the tests](CONTRIBUTING.md) · [Licenses](THIRD_PARTY_NOTICES.md)

A Codex skill for building and checking static meshes in Blender for Unreal Engine 5. Review the silhouette, dimensions and handedness of a new model from six angles before spending time on detail. For an existing asset, ask for a specific check or export.

## Japanese stone lantern · A Blender walkthrough

**[Open the interactive stone lantern tutorial](https://jacky4869.github.io/amichong-blender-pro/)** · [Read the illustrated guide](examples/stone-lantern.md)

| Reference | Approved blockout | Carved relief | Studio lighting |
|:---:|:---:|:---:|:---:|
| ![AI-generated stone lantern](examples/stone-lantern/reference.png) | ![Gray model with square and round openings](examples/stone-lantern/03-blockout.png) | ![Carved lotus petals and fitted grille](examples/stone-lantern/06-relief.png) | ![Granite, moss and warm paper light](examples/stone-lantern/12-master.png) |

Follow 12 stages from a single white-background reference image to the final Blender render. Inspect the six blockout views and drag the sliders in eight comparisons. Try the [lighting comparison](https://jacky4869.github.io/amichong-blender-pro/#compare-light) to see how softening the glow brings back the paper grain.

The guide includes prompts and measurements. The project files stay outside the skill.

[Report labels and captions](references/multilingual-output.md) follow your language. You can request a separate language for any deliverable.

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

## Get started

1. Use Blender **5.3.0** for the tested configuration. Choose a skill-aware agent and either background Blender or an existing, trusted Blender MCP connection. Background tests need no MCP server, API key, or additional add-on.
2. Extract `amichong-blender-pro-v1.1.0.zip` to a new, short path. A repository checkout works too. The **same folder** must contain [SKILL.md](SKILL.md), `agents/`, `assets/`, `references/` and `scripts/`. Rename a GitHub source archive's outer folder to `amichong-blender-pro` if needed.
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

- Tested locally with Windows x64, Blender 5.3.0 and Python 3.13. Tests use disposable scenes. Other OS and Blender versions, live MCP and Unreal Editor import are unverified. Some previews need a working graphics context.
- Run `check_export` only in a disposable background Blender. It resets the scene. If an FBX must embed edited pixels, use `export_with_images` on eligible static mesh copies and inspect the reimported pixels separately. Matching geometry cannot prove texture freshness.
- The included local tests use synthetic objects. No cloud service or download is required for them. Review external tools separately. Some upstream documentation describes optional remote services or launchers. A connected agent or MCP server has its own data handling.
- Avoid sharing scene files, absolute paths, approval quotes, logs or credentials. Follow the [contribution guide](CONTRIBUTING.md) when reporting a problem.

## License

The integration, its original documentation and examples are licensed under [GPL-3.0-or-later](LICENSE). The three upstream projects retain their MIT notices and applicable file-specific terms. See [third-party notices](THIRD_PARTY_NOTICES.md) for exact revisions, authors and the add-on template declaration. [Changelog](CHANGELOG.md)
