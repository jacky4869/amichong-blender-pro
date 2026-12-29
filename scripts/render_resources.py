# SPDX-License-Identifier: GPL-3.0-or-later
"""Cooperative per-user render queue. No persistent changes to Blender preferences."""
from contextlib import contextmanager, nullcontext, ExitStack
import errno
import math
import os
from pathlib import Path
import runpy
import json
import sys
import threading
import time


class RenderBlocked(RuntimeError):
    """No render may start until this condition is resolved."""


def _lock_path():
    # Stable across projects, background profiles and different temporary folders.
    root = Path.home() / ("AppData/Local" if os.name == "nt" else ".cache")
    return root / "amichong" / "blender-render.lock"


def _try_lock(stream):
    try:
        if os.name == "nt":
            import msvcrt
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError as exc:
        if exc.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
            raise
        return False


# This policy changes the order of eligible hardware, never the CPU rule.
DEFAULT_PROFILE = "AUTO"
DEFAULT_LANGUAGE = None
BACKENDS = ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL")
_monitor = runpy.run_path(str(Path(__file__).with_name("gpu_monitor.py")))
_KEY = "_amichong_render_slot"


def _active():
    state = getattr(threading.current_thread(), _KEY, None)
    if isinstance(state, dict) and state.get("pid") == os.getpid():
        return state
    if state == os.getpid():
        raise RenderBlocked("WAIT_FOR_GPU: finish the previous version's batch first")


def _order(preferred, forced=None):
    args = sys.argv
    overrides = []
    for i, arg in enumerate(args):
        if arg == "--cycles-device":
            overrides.append(args[i+1] if i+1 < len(args) else "")
        elif arg.startswith("--cycles-device="):
            overrides.append(arg.split("=", 1)[1])
    if len(overrides) > 1 or any(x not in BACKENDS for x in overrides):
        raise RenderBlocked("GPU_ONLY: remove CPU, hybrid or conflicting overrides")
    if forced and forced not in BACKENDS:
        raise RenderBlocked("GPU_ONLY: choose a supported GPU backend")
    if overrides and forced and overrides[0] != forced:
        raise RenderBlocked("DEVICE_CONFLICT: incompatible backend requests")
    if overrides or forced:
        return tuple(overrides or [forced]), bool(overrides)
    priority = [preferred] if preferred in BACKENDS else []
    if DEFAULT_PROFILE == "OPTIX_FIRST":
        priority.insert(0, "OPTIX")
    return tuple(dict.fromkeys(priority + list(BACKENDS))), False


@contextmanager
def _preferences(prefs):
    saved = prefs.compute_device_type
    original = {(d.type, d.id): d.use for d in prefs.devices}
    try:
        yield original
    finally:
        prefs.compute_device_type = saved
        for d in prefs.devices:
            if (d.type, d.id) in original:
                d.use = original[d.type, d.id]


def devices():
    """Enumerate live Cycles GPU entries for explicit selection. Never trust cached IDs."""
    import bpy
    with sequence():
        addon = bpy.context.preferences.addons.get("cycles")
        if not addon:
            return []
        prefs = addon.preferences
        rows = []
        with _preferences(prefs):
            for kind in _order(prefs.compute_device_type)[0]:
                try:
                    prefs.compute_device_type = kind
                    current = prefs.get_devices_for_type(kind)
                except (TypeError, ValueError, RuntimeError):
                    continue
                rows.extend(dict(backend=kind, id=d.id, name=d.name, enabled=d.use,
                                 driver_ok=getattr(d,"meets_driver_requirement",True))
                            for d in current if d.type == kind and d.id)
        return rows


def _select(prefs, original, state):
    # Copy scalar values before any subsequent device query invalidates RNA pointers.
    pinned = state["card"]
    order, cli = _order(prefs.compute_device_type, pinned[0] if pinned else state["backend"])
    wanted = pinned[1] if pinned else state["device_id"]
    for kind in order:
        try:
            prefs.compute_device_type = kind
            devices = prefs.get_devices_for_type(kind)
        except (TypeError, ValueError, RuntimeError):
            continue
        available = [(d.type, d.id, d.name) for d in devices if d.type == kind and d.id
                     and getattr(d, "meets_driver_requirement", True)]
        # A Cycles CLI override can affect all cards of that type.
        if cli and len([d for d in devices if d.type == kind]) > 1:
            raise RenderBlocked("DEVICE_CONFLICT: remove the CLI override and select one card")
        for d in prefs.devices:
            original.setdefault((d.type, d.id), d.use)
        for card in sorted(available, key=lambda c: (not original.get(c[:2]), c[1])):
            if wanted is not None and card[1] != wanted:
                continue
            for d in prefs.devices:
                d.use = (d.type, d.id) == card[:2]
            if (prefs.compute_device_type == kind and prefs.has_active_device()
                    and [(d.type, d.id) for d in prefs.devices if d.use] == [card[:2]]):
                state["card"] = card
                state["siblings"] = len(available)
                state["data"].update(backend=kind, device=card[2])
                return card
    raise RenderBlocked("GPU_UNAVAILABLE: no eligible active GPU for this request")


def _wait(test, seconds, reason, info, field):
    started = time.monotonic()
    waiting = False
    try:
        while not test():
            if not waiting:
                print("ABP_WAIT", reason, flush=True)
                waiting = True
            remaining = seconds - (time.monotonic() - started)
            if remaining <= 0:
                raise RenderBlocked(reason + ": preserve work and recheck before resuming")
            time.sleep(min(1.0, remaining))
    finally:
        if waiting:
            info[field] += time.monotonic() - started


def _check_memory(state):
    data = state["data"]
    def ready():
        try:
            if state["card"][0] == "ONEAPI" and state["siblings"] > 1 and state["reader"] is None:
                free, source = None, "UNKNOWN"
            else:
                free, source = _monitor["read_device"](state["card"], state["reader"])
        except TimeoutError as exc:
            raise RenderBlocked(f"VRAM_UNKNOWN: {exc}") from exc
        data["checks"] += 1
        data.update(free_mib=free, source=source)
        if free is not None:
            previous = data["minimum_free_mib"]
            data["minimum_free_mib"] = free if previous is None else min(previous, free)
            return free >= (data["required_mib"] or 1)
        if data["required_mib"] or data["minimum_free_mib"] == 0:
            raise RenderBlocked("VRAM_UNKNOWN: verify the selected device's budget before resuming")
        if not state.get("unknown"):
            print("ABP_GPU VRAM_UNKNOWN", source, flush=True)
            state["unknown"] = True
        return True
    _wait(ready, state["seconds"], "WAIT_FOR_VRAM", data, "memory_wait_s")


@contextmanager
def _bind(state):
    import bpy
    addon = bpy.context.preferences.addons.get("cycles")
    if not addon:
        raise RenderBlocked("GPU_UNAVAILABLE: Cycles unavailable")
    prefs = addon.preferences
    with _preferences(prefs) as original:
        card = _select(prefs, original, state)
        _check_memory(state)
        yield card


def _idle(state):
    bpy = sys.modules.get("bpy")
    if bpy is not None:
        if threading.current_thread() is not threading.main_thread():
            raise RenderBlocked("WAIT_FOR_GPU: Blender requires the main thread")
        if any(bpy.app.is_job_running(job) for job in ("RENDER", "OBJECT_BAKE")):
            raise RenderBlocked("WAIT_FOR_GPU: Blender is already running a job")
        if not bpy.app.background:
            state["seconds"] = 0


@contextmanager
def sequence(*, required_mib=None, wait_seconds=120, backend=None, device_id=None,
             memory_reader=None, large=False, sample_scene=None, report=None, locale=None, labels=None):
    """One synchronous batch. Use a new directory for a JSON and Markdown receipt."""
    if not math.isfinite(wait_seconds) or wait_seconds < 0:
        raise ValueError("Finite nonnegative observation time required")
    if required_mib is not None and (type(required_mib) is not int or required_mib < 1):
        raise ValueError("Use a positive measured or estimated VRAM budget in MiB")
    if device_id is not None and (not isinstance(device_id, str) or not device_id.strip()):
        raise ValueError("Specify the exact Cycles device ID")
    if backend == "AUTO":
        backend = None
    if backend is not None:
        if not isinstance(backend, str) or not backend.strip():
            raise ValueError("Invalid GPU backend")
        backend = backend.upper()
    state = _active()
    if state:
        _idle(state)
        if any(v is not None for v in (report, memory_reader, labels, sample_scene)):
            raise RenderBlocked("DEVICE_CONFLICT: configure reports and probes on the outer batch")
        for k, value in (("backend", backend), ("device_id", device_id)):
            if value is not None and state[k] not in (None, value):
                raise RenderBlocked("DEVICE_CONFLICT: nested device override")
            if value is not None:
                state[k] = value
        if state["card"] and ((backend and state["card"][0] != backend)
                              or (device_id and state["card"][1] != device_id)):
            raise RenderBlocked("DEVICE_CONFLICT: cannot change device within a batch")
        if large:
            state["large"] = True
        if required_mib:
            state["data"]["required_mib"] = max(required_mib, state["data"]["required_mib"] or 0)
            with _bind(state):
                pass
        yield state["data"]
        return
    owner = threading.current_thread()
    start = time.monotonic()
    data = dict(status="FAILED", policy=DEFAULT_PROFILE, backend="—", device="—",
                required_mib=required_mib, checks=0, source="UNKNOWN", free_mib=None,
                minimum_free_mib=None, queue_s=0., memory_wait_s=0., elapsed_s=0., sample="N/A")
    state = dict(data=data, card=None, pid=os.getpid(), backend=backend, device_id=device_id,
                 large=large, sample_scene=sample_scene, reader=memory_reader, seconds=wait_seconds)
    if report is not None:
        locale = locale or DEFAULT_LANGUAGE
        if not locale:
            raise ValueError("Pass the user's resolved locale for the resource report")
        _monitor["markdown"](data, locale, labels)
        report = Path(report)
        report.mkdir(parents=True, exist_ok=False)
    try:
        _idle(state)
        _order(None, backend)
        path = _lock_path()
        path.parent.mkdir(exist_ok=True, parents=True)
        with path.open("a+b") as stream:
            _wait(lambda: _try_lock(stream), state["seconds"], "WAIT_FOR_GPU", data, "queue_s")
            setattr(owner, _KEY, state)
            try:
                _idle(state)
                if required_mib:
                    with _bind(state):
                        pass
                yield data
                data["status"] = "OK"
            finally:
                delattr(owner, _KEY)
    except RuntimeError as exc:
        error = str(exc).lower().replace("_", " ")
        code = str(exc).partition(":")[0]
        if any(x in error for x in ("out of memory", "out of gpu memory", "out of video memory",
                                   "insufficient memory", "memory allocation failed")):
            data["status"] = "WAIT_FOR_VRAM"
            raise RenderBlocked("WAIT_FOR_VRAM: preserve partial output, recheck before retrying") from exc
        if code in {"GPU_UNAVAILABLE","GPU_ONLY","WAIT_FOR_GPU","WAIT_FOR_VRAM","VRAM_UNKNOWN",
                    "DEVICE_CONFLICT","SAMPLE_REQUIRED","SAMPLE_FAILED","CPU_DENIED"}:
            data["status"] = code
        raise
    finally:
        data["elapsed_s"] = time.monotonic() - start
        if report is not None:
            with (report / "resources.json").open("x", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            with (report / "resources.md").open("x", encoding="utf-8") as f:
                f.write(_monitor["markdown"](data, locale, labels))


def _sample(scene, state):
    """An in-memory test on an authorized disposable scene. Never writes image files."""
    import bpy
    data = state["data"]
    if data["sample"] == "OK":
        return
    if not (bpy.app.background and scene.camera and scene.render.engine == "CYCLES"):
        raise RenderBlocked("SAMPLE_REQUIRED: provide an isolated Cycles scene with a camera")
    r, c = scene.render, scene.cycles
    changes = [(r,"resolution_percentage",100), (r,"resolution_x",64), (r,"resolution_y",64),
               (r,"use_compositing",False), (r,"use_sequencer",False), (r,"use_border",False),
               (c,"samples",1), (c,"use_denoising",False), (c,"device","GPU")]
    saved = [(obj, key, getattr(obj, key)) for obj,key,_ in changes]
    data["sample"] = "FAILED"
    try:
        for obj, key, value in changes:
            setattr(obj, key, value)
        if c.device != "GPU" or "FINISHED" not in bpy.ops.render.render(scene=scene.name, write_still=False):
            raise RenderBlocked("SAMPLE_FAILED: full render withheld")
        data["sample"] = "OK"
    finally:
        for obj, key, value in reversed(saved):
            setattr(obj, key, value)


@contextmanager
def cycles(scene, requested="GPU", **options):
    """Bind one active GPU. Keep the operator synchronous and inside this context."""
    with sequence(**options):
        if requested != "GPU":
            raise RenderBlocked("GPU_ONLY: CPU and hybrid rendering disabled")
        state = _active()
        previous = scene.cycles.device
        with _bind(state) as card:
            try:
                scene.cycles.device = "GPU"
                if scene.cycles.device != "GPU":
                    raise RenderBlocked("GPU_UNAVAILABLE: scene did not accept GPU")
                print("ABP_GPU", card[0], "GPU_ONLY", card[2], flush=True)
                if state["large"] and state["data"]["sample"] != "OK":
                    _sample(state["sample_scene"] or scene, state)
                    with _bind(state):
                        yield card[0]
                else:
                    yield card[0]
            finally:
                scene.cycles.device = previous


class CpuRequest:
    """Single-use prompt for one background still. No CLI, stored approvals or automatic retries."""
    def __init__(self, job):
        if not isinstance(job, str) or not job.strip() or not job.isprintable():
            raise ValueError("Name this exact job")
        self._job = job
        self._used = False

    def render_once(self, scene, ask_user, **options):
        import bpy
        if self._used or _active() or not bpy.app.background or scene.render.engine != "CYCLES":
            raise RenderBlocked("CPU_DENIED: use a fresh independent background request")
        self._used = True
        if set(options) - {"report", "locale", "labels", "wait_seconds"} or _order(None)[1]:
            raise RenderBlocked("CPU_DENIED: incompatible options or device override")
        # The host must obtain a real new reply for this job. Never synthesize it.
        if not callable(ask_user) or ask_user(self._job) != "CPU " + self._job:
            raise RenderBlocked("CPU_DENIED: explicit confirmation required")
        with sequence(**options) as data:
            previous = scene.cycles.device
            try:
                scene.cycles.device = "CPU"
                data.update(backend="CPU", device="CPU", source="USER_CONFIRMED_ONCE")
                if "FINISHED" not in bpy.ops.render.render(scene=scene.name, write_still=False):
                    raise RuntimeError("Incomplete still")
            finally:
                scene.cycles.device = previous



class _View:
    """Forward attributes except for the scoped operator overrides below."""
    def __init__(self, source, **overrides):
        self._source = source
        vars(self).update(overrides)

    def __getattr__(self, name):
        return getattr(self._source, name)


def needs_sample(scene, animation=False):
    r = scene.render
    pixels = r.resolution_x * r.resolution_y * (r.resolution_percentage / 100.0) ** 2
    return bool(animation or pixels >= 2560 * 1440 or (pixels >= 1280 * 720 and scene.cycles.samples >= 128))


def _guard(operator, *, bake=False):
    def execute(*args, **kwargs):
        import bpy
        if args and args[0] != "EXEC_DEFAULT":
            raise RenderBlocked("Synchronous EXEC_DEFAULT rendering required")
        scene = bpy.data.scenes[kwargs["scene"]] if kwargs.get("scene") else bpy.context.scene
        with sequence():
            if bake or scene.render.engine == "CYCLES":
                with cycles(scene, large=not bake and needs_sample(scene, kwargs.get("animation"))):
                    return operator(*args, **kwargs)
            return operator(*args, **kwargs)
    return execute


# Render-capable public methods in the pinned Scenario toolkit. Keep pure mesh
# operations outside the queue, even if they share a module with a renderer.
BATCHES = {
    "bx_anim": {"staging_report", "onion_skin"},
    "bx_review": {"review", "playblast", "turntable"},
    "bx_gn": {"snapshot"},
    "bx_gp": {"render_frame", "render_strip", "onion"},
    "bx_hair": {"review"},
    "bx_hardsurface": {"closeup"},
    "bx_light": {"cycles_gpu", "preset_cycles", "render", "light_contributions"},
    "bx_previs": {"render_stills", "render_frame", "contact_sheet", "ab_lens", "floor_plan", "values_at"},
    "bx_retopo": {"face_set_review"},
    "bx_rig": {"placement_sheet", "closeup", "joint_sheet"},
    "bx_sculpt": {"long_lens_render", "final_render"},
    "bx_materials": {"render_channels", "value_report", "preview"},
    "bx_uvbake": {"checker_review", "distortion_review", "map_problem_review", "bake_high_to_low",
                  "bake_multires", "bake_id", "bake_review"},
}


@contextmanager
def vendor(module, *, large=False):
    """Scope overrides to the session's private vendor module, never to bpy itself."""
    import bpy
    ops = bpy.ops
    view = _View(ops, render=_View(ops.render, render=_guard(ops.render.render)),
                 object=_View(ops.object, bake=_guard(ops.object.bake, bake=True),
                              bake_image=_guard(ops.object.bake_image, bake=True)))
    saved = {"bpy": module.bpy}
    if module.__name__ in ("render_batch", "bake_maps"):
        saved["bx"] = module.bx
    addon = bpy.context.preferences.addons.get("cycles")
    with sequence(large=large), (_preferences(addon.preferences) if addon else nullcontext()), ExitStack() as stack:
        def choose(scene=None):
            return stack.enter_context(cycles(scene or bpy.context.scene))
        try:
            module.bpy = _View(bpy, ops=view)
            if "bx" in saved:
                module.bx = _View(saved["bx"], cycles_device=cycles)
            selector = {"bx_uvbake": "_use_gpu", "bx_light": "cycles_gpu"}.get(module.__name__)
            if selector:
                saved[selector] = getattr(module, selector)
                setattr(module, selector, choose)
            yield
        finally:
            for name, value in saved.items():
                setattr(module, name, value)
