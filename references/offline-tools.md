# Offline tools · v1.7.0

Choose only the worker needed for the task. The Blender workflow still runs without the desktop image and inference environments. No worker installs packages, needs a hosted API or starts a server. A connected agent has its own data policy. Review and provision any optional dependencies separately first. Run on copies and keep the input, output and skill folders separate.

| Task | Tested environment | Entry point and limits |
|---|---|---|
| Mesh, FBX, previews | Blender 5.3.0 on Windows x64 | [Background tests](../CONTRIBUTING.md). Keep the public AUTO device policy. Queue heavy work and wait for VRAM. CPU rendering or mixing requires explicit approval for that job. |
| Motion | Background Blender in Object mode, offline | [Motion lab](motion-lab.md). Verify the Action slot, root travel, supports and full skin binding. Use the requested output language. The report accepts en and zh-TW labels or a translated set supplied by the caller. Review playback before approving timing. |
| Photo to PBR | Separate Python 3.13 with NumPy 2 and Pillow | [Material lab](material-lab.md). Check source rights and scale first. Export BaseColor.png in sRGB, Normal_GL.png, Normal_DX.png, ORM.png and 16-bit Height.png as data. Choose one normal convention. ORM holds occlusion, roughness and metallic in RGB order. Keep large material libraries and their index outside the skill. |
| Image checks | Same desktop prerequisites plus a reviewed standalone OpenCV 5.1.0 build | [Vision lab](vision-lab.md). Use only one cv2 distribution. Do not change Blender Python. The worker checks the directory digest, build, version and required symbols, disables OpenCL and uses one OpenCV thread. These numerical operations can run on CPU independently of Cycles. |
| Optional synthesis | Separate offline CUDA worker with verified SDXL Base 1.0, local text encoder data, ComfyUI core, PyTorch and Safetensors | [Inference adapter](../scripts/material_infer.py). Use an explicitly approved profile, model digest and licence. No server, custom nodes, automatic download, CPU inference fallback or hosted replacement. Non-CUDA users can work with scans, photos and procedural materials. DA3 and Marigold are optional external map inputs only. |

## Verify before running

Use a fresh output directory for each command and wait for a successful exit. Use absolute paths for inputs and outputs. Run the examples from the extracted skill root. Replace every value inside angle brackets. Keep assertions enabled.

```sh
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 9 --python scripts/motion_lab_regression.py -- "<new-motion-output>"
python -IB -X utf8 scripts/material_regression.py "<new-material-output>"
python -IB -X utf8 scripts/vision_regression.py "<new-vision-output>" "<reviewed-runtime>" "<approved-sha256>"
python -IB -X utf8 scripts/vision_workflow.py "<before>" "<after>" "<new-analysis>" --width-m 0.45 --relief-m 0.0014 --runtime "<reviewed-runtime>" --runtime-sha256 "<approved-sha256>"
```

The last command compares two five-map directories with the same scale, registration and channel conventions. Width and relief are specific to the [lantern example](../examples/stone-lantern-materials.md). A different input needs its own values. Keep the material checks separate. A difference map alone cannot establish correctness.

## OpenCV trust boundary

1. Review the distribution and any native dependencies offline. Verify the originating package against an independent trusted record, licence files and a build with non-free algorithms disabled. Keep its existing isolated directory containing cv2/__init__.py free of caches and links. The reference test used opencv-contrib-python 5.1.0.95. Contrib-only algorithms are unnecessary.
2. Only after review, compute a directory fingerprint using [vision_runtime.fingerprint](../scripts/vision_runtime.py) on the trusted copy. It hashes sorted relative file names and their SHA-256 digests as compact JSON. Record it separately. For example, from the skill root run the following once on that copy.

```sh
python -IB -X utf8 -c "import runpy,sys; print(runpy.run_path('scripts/vision_runtime.py')['fingerprint'](sys.argv[1]))" "<reviewed-runtime>"
```

3. On later runs supply that previously approved value. Do not compute a new digest and accept it on the fly. If the runtime changes, stop and repeat the review. A digest identifies bytes. It cannot establish trust on its own. The Python audit hook covers common network and process calls. It cannot sandbox arbitrary native code.

## Read the results

Use a saved motion copy to inspect support intervals, mesh deformation and joint limits. Never infer joint travel from image flow alone. For surfaces, inspect seams at multiple tiling scales and relight the asset. A low-confidence match stays unverified. A failed check or missing optional dependency must stay visible in the report. No automatic score can approve an asset.

See [source terms and attribution](../THIRD_PARTY_NOTICES.md) before reusing material or redistributing anything.

