# Language for Blender reviews and deliveries

Use the language rule in the root [SKILL.md](../SKILL.md) for the default. Apply the instructions below to every user-facing deliverable, even if the working notes or the tools use a different language.

## Choose a language for each audience

1. Respect the user's latest explicit choice for each output. A team can discuss a model in one language and send a client report in another. A one-off request for a Japanese PDF changes that PDF and its figures only.
2. For an unspecified output, use the conversation language selected by the root rule. Follow the requested script and regional spelling. For mixed requests, use the actual instructions and the established conversation, ignoring pasted logs, identifiers, quotations, reference text and interface locale. Resolve a material ambiguity with one short question if necessary. Do not infer a language from a path, account or country.
3. Use one language per deliverable unless a translation or bilingual layout is requested. Keep translated versions on the same asset revision and evidence. When the user switches language, update the remaining user-facing text and regenerated labels together. Never translate an old approval into permission for a new revision.

## From the first preview to sign-off

- Localize prompts for missing inputs, progress, warnings, stage names, measurement labels, legends, arrow callouts, image captions and alt text, filenames shown as friendly titles, table headings, footnotes, unresolved issues and the final review question. Apply the same rule to chat, PNG overlays, contact sheets, Markdown, HTML, PDF and any requested slides. The Chinese phrases in the modeling guides are examples to translate.
- **Blockout.** Use the six actual views in this order. The keys are `front`, `back`, `left`, `right`, `top`, `three_quarter`. Label the viewing directions, front/up axes, dimensions, version, landmarks and the viewer's left/right. Keep top-view front at the bottom. Do not mirror geometry in a right-to-left layout. Show the six views, ask for confirmation of shape, proportions and orientation in the target language, and stop. A request for a change keeps the blockout pending. Never infer approval from translation, a report, a sample or a test.
- **Comparison.** Show the same object and matching camera, crop, scale, and lighting where possible. Label the versions and the two images separately. State differences in setup. Describe the original issue, action, observed result, units and remaining uncertainty. Give an unavailable measurement a localized “Not verified” and a reason. A missing value is never zero. Distinguish estimates, measurements and illustrative data. Do not invent earlier views.
- **Detail and materials.** Identify which approved base was used. Label clay, wireframe, close-ups, shader maps, UV channels and material variants. Separate shape changes from lighting and surface changes. Keep the same picture order when translating.
- **QA and handoff.** Localize findings, severity, proposed fixes, warnings, blocked work and next steps. Separate Blender checks, FBX reimport and UE5 import. Translate `CHECKED` as checks performed without reported issues in scope, `REVIEW` as review needed, `FAIL` as a failed check, `WAIT_FOR_USER` as awaiting human confirmation. Use `UNVERIFIED` only as a presentation label for absent evidence. No translation can turn a warning into approval.

## Preserve the evidence

- Keep object, collection, material, texture and bone IDs, code, paths, file names, revision IDs, JSON keys, enum values, exact approval quotes, raw logs and hashes unchanged in their source records. Explain diagnostics separately. Use canonical Blender and Unreal UI terms alongside a localized explanation when useful. Keep numbers, signs, units, precision and axis conventions consistent. Keep a literal identifier or quoted error in its original form.
- Use UTF-8, the correct HTML language tag and writing direction. Isolate technical tokens in right-to-left prose. Use fonts with coverage for every glyph, check text bounds and wrapping, and ensure localized legends stay paired with the correct image. Use a separate text layer or adjacent captions, keeping the original view files untouched. If labels cannot be drawn reliably, use an aligned numbered legend in the requested language and disclose the limitation.
- Before delivery, read the rendered pages and zoom into image labels. Check for mixed-language boilerplate, missing glyphs, clipped text, reversed sides, shifted units, and inconsistent versions. Inspect the final PDF after printing or export, including page breaks and font rendering. If you cannot check a format, report that limitation. Keep project content in the authorized environment.

## Optional offline report helper

[review_output.py](../scripts/review_output.py) formats a supplied report without entering Blender. The agent resolves the language and writes the title, summary, row labels, measurements and actions in it. The helper supplies headings, view captions and status labels. It does not translate prose, verify the model, save files or authorize work.

```python
import runpy
from pathlib import Path
review = runpy.run_path(str(Path(BASE) / "scripts" / "review_output.py"))
# Illustrative inputs. Replace with evidence from the same asset and revision pair.
report = review["render"]("en-GB", title="Window frame · v01 → v02",
    summary="Example only. The two versions use the same front camera.",
    rows=[("Latch position", "Left", "Right", "Moved the latch", "CHECKED"),
          ("UE5 import", None, None, "Editor unavailable", "UNVERIFIED")])
```

Save `report["md"]` or `report["html"]` in a fresh project output location using UTF-8. For a six-view sheet pass `views` with the six keys above. For comparisons pass `pair` with `before` and `after`. Each value is a distinct relative PNG path beneath the report folder, using forward slashes. Open the result with its images. For a requested PDF, print the verified HTML locally with browser headers and footers disabled, then check the exported pages. Keep HTML and Markdown with their linked images.

Built-in label sets cover `zh-Hant` (including `zh-TW`), `zh-Hans`, `en`, `ja`, `ko`, `fr`, `de` and `es`. Choose an explicit script when needed. For any other language, supply a complete `labels` dictionary in that language for the keys in `review["KEYS"]`. Set `rtl=True` for right-to-left HTML. If the helper cannot express the layout, compose the document in the selected language directly. Keep missing translations visible during review and correct them before delivery.

[Japanese stone lantern walkthrough](../examples/stone-lantern.md) follows v02 through six approval views, 13 saved stages and nine repairs. [Compare both editions](https://jacky4869.github.io/amichong-blender-pro/) or revisit [v01](../examples/stone-lantern-v01.md). The example stays in English. Choose the language for each new report independently. For a neutral comparison between versions, start with `glossary(locale)` and customize the two labels, for example 変更前 and 変更後 in Japanese.

## Motion reports

Use the chosen language for pose labels, contact notes, captions, timing questions and before-and-after comparisons. Preserve actual bone names, frame numbers, units, axis conventions and status codes. Report foot drift, joint spikes, loop seams, root travel and FBX readback separately. Identify unmeasured ranges and ask for approval of this particular blocking pass before refinement.
