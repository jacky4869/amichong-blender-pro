# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline scheduler tests. Run with ordinary Python, never Blender. No real render calls."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time
from types import SimpleNamespace as NS

if not __debug__ or "bpy" in sys.modules or Path(sys.executable).stem.lower().startswith("blender"):
    raise RuntimeError("Use ordinary Python with assertions enabled")

HERE = Path(__file__).resolve()
SRC = HERE.with_name("render_resources.py")
api = runpy.run_path(str(SRC))
sequence, cycles, Blocked = (api[k] for k in ("sequence", "cycles", "RenderBlocked"))
passed = []


def expect(code, operation):
    try:
        operation()
    except RuntimeError as exc:
        assert str(exc).startswith(code + ":"), str(exc)
    else:
        raise AssertionError("Expected " + code)


def child(folder):
    def overlap():
        with sequence(wait_seconds=0):
            raise AssertionError("Overlapping batches")
    expect("WAIT_FOR_GPU", overlap)
    (folder / "waiting").write_text(str(time.monotonic_ns()))
    with sequence(wait_seconds=15) as receipt:
        (folder / "entered").write_text(str(time.monotonic_ns()))
    assert receipt["status"] == "OK"


def contention(folder):
    with sequence(wait_seconds=2):
        with runpy.run_path(str(SRC))["sequence"](wait_seconds=0):
            passed.append("nested loads share one slot")
        proc = subprocess.Popen([sys.executable, "-IB", "-X", "utf8", str(HERE), "--child", str(folder)],
                                stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        print("QUEUE_CHILD", proc.pid, os.getpid(), flush=True)
        for _ in range(160):
            if proc.poll() is not None or (folder / "waiting").exists():
                break
            time.sleep(.05)
        waiting = (folder / "waiting").exists() and not (folder / "entered").exists()
        released = time.monotonic_ns()
    code = proc.wait(timeout=20)
    print("QUEUE_CHILD_EXIT", proc.pid, code, flush=True)
    assert code == 0 and waiting
    assert int((folder / "waiting").read_text()) <= released < int((folder / "entered").read_text())
    passed.append("second process waits for release")
    try:
        with sequence():
            raise ValueError("Interrupted operation")
    except ValueError:
        pass
    with sequence(wait_seconds=0):
        passed.append("OS lock released after exception")
    return proc.pid


def card(kind, num=1, *, driver=True, enabled=True):
    return NS(type=kind, id=f"{kind}_Test_0000:{num:02x}:00", name=f"Test {kind} {num}",
              use=enabled, meets_driver_requirement=driver)


class Preferences:
    def __init__(self, *cards, preferred="NONE"):
        self.compute_device_type = preferred
        self.cards = list(cards)
        self.devices = [card("CPU"), card("OPTIX", 7)] + self.cards

    def get_devices_for_type(self, kind):
        return [c for c in self.cards if c.type == kind] + self.devices[:1]

    def has_active_device(self):
        return any(c.use for c in self.cards)


def offline(folder):
    gpu = NS(device="GPU")
    scene = NS(cycles=gpu, render=NS(engine="CYCLES"), name="Test", camera=None)
    addon = NS()
    calls = []
    def fake_render(**kw):
        calls.append((gpu.device, kw))
        return {"FINISHED"}
    host = NS(app=NS(background=True, is_job_running=lambda job: False),
              context=NS(preferences=NS(addons={"cycles":addon})),
              ops=NS(render=NS(render=fake_render)))
    sys.modules["bpy"] = host
    def check(prefs, expected=None, *, requested="GPU", **opts):
        addon.preferences = prefs
        opts.setdefault("memory_reader", lambda k,u: 8192)
        opts.setdefault("locale", "en")
        def state():
            return (gpu.device, prefs.compute_device_type, [c.use for c in prefs.devices])
        before = state()
        try:
            with cycles(scene, requested, **opts) as kind:
                selected = [c for c in prefs.devices if c.use]
                assert selected == [expected] and expected.type == kind and gpu.device == "GPU"
        finally:
            assert before == state()
    for kind in api["BACKENDS"]:
        c = card(kind)
        check(Preferences(c), c)
        passed.append(kind + " selected alone and restored")
    a, b = card("OPTIX"), card("CUDA")
    addon.preferences = Preferences(a,b,card("HIP", driver=False),preferred="CUDA")
    rows = api["devices"]()
    assert {row["id"] for row in rows if row["driver_ok"]} == {a.id,b.id}
    assert addon.preferences.compute_device_type=="CUDA"
    passed.append("live enumeration excludes stale and CPU devices")
    check(Preferences(a,b,preferred="CUDA"), a if api["DEFAULT_PROFILE"] == "OPTIX_FIRST" else b)
    passed.append("profile-specific default")
    check(Preferences(a,b), b, backend="cuda")
    check(Preferences(card("OPTIX", driver=False), b), b)
    passed.append("explicit backend and driver fallback to GPU")
    expect("GPU_UNAVAILABLE", lambda: check(Preferences(b), backend="OPTIX"))
    expect("GPU_UNAVAILABLE", lambda: check(Preferences()))
    expect("GPU_UNAVAILABLE", lambda: check(Preferences(card("HIP", driver=False))))
    passed.append("strict selection, stale device, CPU-only and bad driver rejected")
    d = card("OPTIX",2)
    check(Preferences(a,d),d,device_id=d.id)
    expect("GPU_UNAVAILABLE", lambda: check(Preferences(a),device_id=d.id))
    with sequence(backend="OPTIX",device_id=d.id,memory_reader=lambda k,u:1024):
        check(Preferences(a,d),d,memory_reader=None)
        expect("DEVICE_CONFLICT",lambda: check(Preferences(b),backend="CUDA",memory_reader=None))
    passed.append("multi-GPU pinning and nested conflict")
    expect("GPU_ONLY", lambda: check(Preferences(a),requested="CPU"))
    expect("GPU_ONLY", lambda: check(Preferences(a),backend="OPTIX+CPU"))
    argv = sys.argv
    try:
        for override in (["--cycles-device=CPU"],["--cycles-device","CPU","--"],["--cycles-device","CUDA+CPU"],
                         ["--cycles-device","OPTIX","--cycles-device=CUDA"]):
            sys.argv = ["fixture","--",*override]
            expect("GPU_ONLY", lambda: check(Preferences(a)))
        sys.argv = ["fixture","--","--cycles-device=CUDA"]
        check(Preferences(a,b),b)
        expect("DEVICE_CONFLICT",lambda: check(Preferences(a,b),backend="OPTIX"))
        expect("DEVICE_CONFLICT",lambda: check(Preferences(b,card("CUDA",2))))
    finally:
        sys.argv = argv
    passed.append("CLI CPU, hybrid, duplicate and conflicting overrides")
    host.app.is_job_running = lambda job: job == "OBJECT_BAKE"
    expect("WAIT_FOR_GPU",lambda: check(Preferences(a)))
    host.app.is_job_running = lambda job: False
    passed.append("existing Blender bake blocks new jobs")
    for seconds in (-1,float("inf"),float("nan")):
        try:
            check(Preferences(a),wait_seconds=seconds)
        except ValueError:
            continue
        raise AssertionError("Unbounded wait")
    passed.append("finite patience")
    values = iter([100, 3000, 3200])
    def capacity(kind, uid):
        assert kind == d.type and uid == d.id
        return next(values)
    check(Preferences(a,d), d, device_id=d.id, required_mib=2048, memory_reader=capacity,
          wait_seconds=3, report=folder/"recovered")
    data = json.loads((folder/"recovered/resources.json").read_bytes())
    assert data["memory_wait_s"] > 0 and data["free_mib"] == 3200 and data["minimum_free_mib"] == 100
    passed.append("wait and resample selected card before dispatch")
    expect("WAIT_FOR_VRAM", lambda: check(Preferences(b),required_mib=128,wait_seconds=0,
                                         memory_reader=lambda k,u:12,report=folder/"low"))
    assert json.loads((folder/"low/resources.json").read_bytes())["status"]=="WAIT_FOR_VRAM"
    passed.append("shortage retains output and stops")
    c = card("METAL")
    check(Preferences(c), c, memory_reader=None,report=folder/"unknown")
    assert json.loads((folder/"unknown/resources.json").read_bytes())["free_mib"] is None
    expect("VRAM_UNKNOWN",lambda: check(Preferences(c),c,memory_reader=None,required_mib=128))
    passed.append("unverified telemetry is explicit and cannot meet a budget")
    expect("SAMPLE_REQUIRED",lambda: check(Preferences(c), c, large=True))
    assert not calls
    passed.append("missing sample setup holds the full job")
    def fail():
        with sequence(report=folder/"oom",locale="zh-TW"):
            raise RuntimeError("CUDA_ERROR_OUT_OF_MEMORY")
    expect("WAIT_FOR_VRAM",fail)
    assert "顯存等待" in (folder/"oom/resources.md").read_text("utf-8")
    passed.append("runtime OOM pauses without retry")
    consent = api["CpuRequest"]
    for answer in (None,True,"CPU previous-job"):
        expect("CPU_DENIED",lambda: consent("still").render_once(scene,lambda job:answer))
    assert not calls
    req = consent("still")
    req.render_once(scene,lambda job:"CPU still")
    assert calls == [("CPU",dict(scene="Test",write_still=False))] and gpu.device=="GPU"
    expect("CPU_DENIED",lambda:req.render_once(scene,lambda job:"CPU still"))
    check(Preferences(b),b)
    assert len(calls) == 1
    passed.append("simulated consent single use and reset")
    m = api["_monitor"]
    rows = "00000000:01:00.0, 100\n00000000:02:00.0, 3000\n"
    assert m["_nvidia"](rows,m["_bus"](d.id)) == 3000
    assert m["_nvidia"](rows*2,m["_bus"](d.id)) is None
    assert m["_nvidia"](rows,None) is None
    class Sysfs:
        def __truediv__(self, key):
            if key == "0000:02:00.0":
                return self
            item = {"vendor":"0x1002","mem_info_vram_total":10*2**20,"mem_info_vram_used":3*2**20}[key]
            return NS(read_text=lambda:str(item))
    assert m["_amd"](m["_bus"](d.id),Sysfs()) == 7
    old = sys.modules.get("torch")
    sys.modules["torch"] = NS(xpu=NS(is_initialized=lambda:True, device_count=lambda:1,
            get_device_name=lambda i:"XPU",mem_get_info=lambda i:(3*2**20,6*2**20)))
    try:
        assert m["read_device"](("ONEAPI","test","XPU")) == (3,"XPU")
    finally:
        if old is None:
            del sys.modules["torch"]
        else:
            sys.modules["torch"] = old
    passed.append("device-specific NVIDIA, AMD, Intel and Metal telemetry fixtures")
    for lang in ("en-US","zh-TW","zh-CN","ko","ja","es","fr","de"):
        assert "3200 MiB" in m["markdown"](data,lang)
    passed.append("eight reporting locales")


if __name__ == "__main__":
    folder = Path(sys.argv[-1]).resolve()
    if len(sys.argv)==3 and sys.argv[1]=="--child":
        child(folder)
    elif len(sys.argv)==2:
        folder.mkdir(parents=True,exist_ok=False)
        pid = contention(folder)
        try:
            offline(folder)
        finally:
            sys.modules.pop("bpy",None)
        result = dict(status="OK", policy=api["DEFAULT_PROFILE"], passed=passed, child=pid, exit=0)
        (folder/"report.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
        print("RESOURCE_PASS",len(passed),result["policy"])
    else:
        raise ValueError("Supply one fresh test directory")

