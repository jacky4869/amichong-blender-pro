# GPU rendering and queue management · GPU 算圖與排程

These rules apply to the skill's previews, stills, image sequences, turntables, animation, light passes and Cycles bakes. Keep the six-view Workbench review and motion approval gates. A test render requires the same permission to use the subject as the full job. Use disposable copies. Mesh operations, video encoding and file handling may still use the processor.

## Ten checks · 十項檢查

1. **Discover live devices.** Run `devices()` from [render_resources.py](../scripts/render_resources.py) inside Blender. Check the current Cycles list, driver status, active GPU and scene device. A cached preference, a GPU denoiser or an available backend alone cannot prove the render device. For real verification, check the `Path tracing on` entries in an isolated run with `--debug-cycles`.
2. **Select a supported GPU.** Use OptiX or CUDA on compatible NVIDIA cards, HIP on supported AMD cards, oneAPI on supported Intel cards and Metal on supported Macs. Availability depends on the Blender build, operating system and driver. The AUTO policy detects usable devices, preferring the configured GPU backend and enabled cards when available. No vendor is required. Pass the user's resolved language for reports.
3. **Honor explicit choices.** Pass the requested backend and/or the exact ID returned by Blender. Do not substitute another GPU if the requested one is unavailable. Use one card per batch. Disable CPU and other cards temporarily. Restore the previous preferences and scene device on exit. Do not save preferences. Avoid CLI overrides on multi-card systems.
4. **Measure the selected device.** Use a budget in MiB based on prior peak use and headroom. [gpu_monitor.py](../scripts/gpu_monitor.py) matches PCI IDs with NVIDIA SMI or Linux AMDGPU sysfs. On Intel it can read a matching single device from an already initialized PyTorch XPU runtime. No package installation is required. For other setups including Windows HIP and Metal, supply a trusted live reader `memory_reader(backend, device_id)` returning nonnegative free MiB or `None`. Metal working-set recommendations, total system RAM and another card's VRAM are not free memory readings. Keep unknown values explicit. Without a reader, an unbudgeted small job may run. An explicit budget requires verification.
5. **Serialize.** First check active render and bake jobs, external workloads and original background sessions. Wait for completion and exit status before starting the next process. Use one outer `sequence` around the batch and synchronous operators only. Never run two heavy renders together. Never start background workers inside the lock and return early.
6. **Share the lock.** All cooperating projects and processes of one account use the same OS lock. Nested calls on the owner thread share it. The OS releases it when the handle closes. Never delete a lock file. The queue cannot control other accounts, manual jobs or tools that bypass it. Check those separately before starting.
7. **Pause and recheck.** After acquiring the slot, read memory again before dispatch. A busy editor returns immediately. Background workers wait up to the configured interval per wait and resample. On `WAIT_FOR_GPU`, `WAIT_FOR_VRAM`, `VRAM_UNKNOWN`, an allocation error or a pending probe, keep the original process, completed frames and logs. Recheck before resuming only missing work. No automatic restart, termination or reduction in quality.
8. **Never fall back to CPU.** Reject CPU and hybrid requests, including CLI overrides. With `GPU_UNAVAILABLE`, `GPU_ONLY` or `DEVICE_CONFLICT`, explain the problem and stop. Only the user can grant a one-job exception in the current conversation. Name the job and ask for an explicit reply. For a single background still, a trusted dialogue host can pass the new reply `CPU <job>` through `CpuRequest(job).render_once(scene, ask_user)`. It consumes one request and leaves the image in Render Result. The host must check the genuine message and scope. Never generate the reply, store approval, use a preset or infer approval from a failure. If no host is available, stop and wait. The next batch returns to GPU.
9. **Probe large jobs first.** Pass `large=True` for heavy work. Use an approved isolated background Cycles scene with a camera, or pass it as `sample_scene` for a bake. Check a 64 × 64 single-sample still on the selected GPU without writing an image. Restore settings and recheck the device and budget before proceeding. A failure holds the full job. A sample is a readiness check and cannot predict peak memory, the full bake, later frames or output quality. Split batches if assets or lighting change substantially.
10. **Record the result.** Supply a fresh project directory as `report` and pass the resolved user language as `locale`. Keep `resources.json` and `resources.md` outside the skill and release. Include backend, GPU, free memory or unknown, wait times, sample status, elapsed time and outcome. JSON includes the minimum observed free memory. Verify actual frames, images and bake results separately. Session success only means that the protected block finished without raising. Never present simulated results as hardware tests.

## Batch example · 整批使用範例

Resolve `BASE`, `delivery_locale`, `batch_folder`, `budget_mib` and an approved working copy named `scene` first. Choose a fresh output file. Keep the scope around the entire synchronous loop. The public API also wraps [integration.py](../scripts/integration.py), [showcase.py](../scripts/showcase.py), animation previews and the Workbench review. Do not call bundled renderers directly.

```python
import bpy
import runpy
from pathlib import Path

gpu = runpy.run_path(str(Path(BASE) / "scripts" / "render_resources.py"))
options = dict(required_mib=budget_mib, large=True, wait_seconds=120,
               report=Path(batch_folder) / "gpu-01", locale=delivery_locale)
# For a specific card, add backend and device_id from gpu["devices"]().
with gpu["sequence"](**options):
    with gpu["cycles"](scene) as backend:
        if "FINISHED" not in bpy.ops.render.render(scene=scene.name, write_still=True):
            raise RuntimeError("Render incomplete")
```

Automatic sampling covers turntables, motion previews, Cycles animation operators, EL4CTEO frame or camera batches, supported bakes at 4096 px or more, and guarded Cycles images at 2560 × 1440 pixels or 1280 × 720 pixels with at least 128 samples. Supply `large=True` for other heavy jobs, including custom scripts and memory-intensive scenes at lower resolutions. A camera-less bake needs a separate authorized sample scene. For grouped stills use one receipt per batch. If an unverified reading follows a low reading, pause the job until the selected card can be checked.

Built-in report labels cover English, Traditional and Simplified Chinese, Japanese, Korean, Spanish, French and German. For another language supply all thirteen strings via `labels` separated by `|` in the order of the English entry in [gpu_monitor.py](../scripts/gpu_monitor.py). Localize the explanation and next action following the [language guide](multilingual-output.md). Keep machine codes and units intact.

## 操作摘要

先確認前一批工作已結束，取得跨程序鎖後再檢查指定卡的顯存。明確指定的卡或後端無法使用時不要自行換卡。大量算圖先以同卡小圖試算，再核對預算。顯存不足時有限等待，無法核實預算時暫停並保留進度。畫面預覽、動畫及烘焙都要依序執行。未經這次對話明確同意，不得改用 CPU 或混算。報表要分開記錄實機、模擬與未驗證項目。每批例外只適用於該次工作。

## Offline tests · 離線測試

Use regular Python in the skill folder and specify a fresh directory outside it. The [scheduler regression](../scripts/resource_regression.py) starts one short-lived child to check locking. All device and CPU operations in this suite use synthetic data. For hardware tests use a clean Blender background process, one job at a time, and check the actual Cycles log.

```text
python -IB -X utf8 scripts/resource_regression.py <fresh-output-directory>
```

