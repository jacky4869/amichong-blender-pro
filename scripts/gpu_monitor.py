# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional, device-specific telemetry. Never install packages or use host RAM as free VRAM."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

MIB = 1024 * 1024


def _bus(text):
    # Cycles may omit the PCI function and some tools pad the domain to eight digits.
    m = re.search(r"(?i)(?:^|[^0-9a-f])([0-9a-f]{4,8}):([0-9a-f]{2}):([0-9a-f]{2})(?:\.([0-7]))?(?![0-9a-f.])", text)
    if m:
        return tuple(int(n or "0", 16) for n in m.groups())


def _nvidia(output, bus):
    rows = [line.split(",") for line in output.splitlines()]
    found = [row[1].strip() for row in rows if len(row) == 2 and bus and _bus(row[0]) == bus]
    if len(found) == 1 and found[0].isascii() and found[0].isdigit():
        return int(found[0])


def _query(bus):
    if not bus:
        return None
    # Do not search the project or current directory for an executable.
    if os.name == "nt":
        paths = [Path(os.environ["SystemRoot"]) / "System32",
                 Path(os.environ["ProgramFiles"]) / "NVIDIA Corporation" / "NVSMI"]
        paths.append(paths[0] / "DriverStore" / "FileRepository")
        exe = next((str(p / "nvidia-smi.exe") for p in paths if (p / "nvidia-smi.exe").is_file()), None)
    else:
        exe = shutil.which("nvidia-smi", path="/usr/bin:/usr/local/bin:/bin")
    if not exe:
        return None
    proc = subprocess.Popen([exe, "--query-gpu=pci.bus_id,memory.free", "--format=csv,noheader,nounits"],
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        raw, _ = proc.communicate(timeout=5)
    except subprocess.TimeoutExpired as exc:
        # Keep the process alive. Do not dispatch or repeat an unresolved query.
        raise TimeoutError(f"VRAM_UNKNOWN: query still active, PID {proc.pid}") from exc
    if proc.returncode == 0:
        return _nvidia(raw.decode("ascii"), bus)


def _amd(bus, root=Path("/sys/bus/pci/devices")):
    if bus:
        slot = "%04x:%02x:%02x.%x" % bus
        p = root / slot
        if (p / "vendor").read_text().strip().lower() == "0x1002":
            total = int((p / "mem_info_vram_total").read_text())
            used = int((p / "mem_info_vram_used").read_text())
            if total > 0 and 0 <= used <= total:
                return (total - used) // MIB


def read_device(card, reader=None):
    """Return (MiB, source). Only report free memory for an unambiguous device."""
    kind, uid, name = card
    bus = _bus(uid)
    try:
        if reader is not None:
            value, source = reader(kind, uid), "ADAPTER"
        elif kind in ("OPTIX", "CUDA"):
            value, source = _query(bus), "NVIDIA_SMI"
        elif kind == "HIP" and sys.platform.startswith("linux"):
            value, source = _amd(bus), "AMDGPU"
        elif kind == "ONEAPI" and "torch" in sys.modules:
            # Use an already initialized, single-device XPU runtime only.
            xpu = sys.modules["torch"].xpu
            if xpu.is_initialized() and xpu.device_count() == 1 and xpu.get_device_name(0) == name:
                free, total = xpu.mem_get_info(0)
                if 0 <= free <= total and total > 0:
                    return free // MIB, "XPU"
            return None, "UNKNOWN"
        elif kind == "METAL":
            # A suggested Metal working set is not system-wide free VRAM.
            return None, "METAL_UNVERIFIED"
        else:
            return None, "UNKNOWN"
        if type(value) is int and value >= 0:
            return value, source
    except TimeoutError:
        raise
    except (OSError, KeyError, TypeError, AttributeError, RuntimeError, ValueError, OverflowError):
        pass
    return None, "UNKNOWN"


_LABELS = {
    "en": "Render resources|Result|Backend|Device|Free memory|Budget|Queue wait|Memory wait|Elapsed|Sample|Unknown|Source|GPU passes",
    "zh-hant": "算圖資源|結果|後端|裝置|可用顯存|預算|排隊等待|顯存等待|總耗時|試算|未知|來源|GPU 檢查次數",
    "zh-hans": "渲染资源|结果|后端|设备|可用显存|预算|排队等待|显存等待|总耗时|试算|未知|来源|GPU 检查次数",
    "ja": "レンダリングリソース|結果|バックエンド|デバイス|空きメモリ|必要量|順番待ち|メモリ待ち|経過時間|試行|不明|取得元|GPU 確認回数",
    "ko": "렌더링 리소스|결과|백엔드|장치|가용 메모리|요구량|대기열|메모리 대기|경과 시간|시험|알 수 없음|출처|GPU 검사 횟수",
    "de": "Renderressourcen|Ergebnis|Backend|Gerät|Freier Speicher|Bedarf|Warteschlange|Speicherwartezeit|Dauer|Probelauf|Unbekannt|Quelle|GPU-Prüfungen",
    "fr": "Ressources de rendu|Résultat|Moteur|Périphérique|Mémoire libre|Besoin|Attente en file|Attente mémoire|Durée|Essai|Inconnu|Source|Contrôles GPU",
    "es": "Recursos de renderizado|Resultado|Motor|Dispositivo|Memoria libre|Presupuesto|Espera en cola|Espera de memoria|Duración|Prueba|Desconocido|Fuente|Controles GPU",
}


def markdown(data, locale, labels=None):
    parts = locale.lower().split("-")
    key = parts[0]
    if key == "zh":
        key = "zh-hans" if "hans" in parts or ("hant" not in parts and {"cn","sg"} & set(parts)) else "zh-hant"
    words = _LABELS.get(key) if labels is None else labels
    if not isinstance(words, str) or len(words.split("|")) != 13 or any(not t.strip() for t in words.split("|")):
        raise ValueError("Supply the 13 localized labels separated by |")
    t = words.split("|")
    def mib(value):
        return f"{value} MiB" if value is not None else t[10]
    values = [data["status"], data["backend"], data["device"], mib(data["free_mib"]),
              mib(data["required_mib"]) if data["required_mib"] else "—",
              *(f'{data[k]:.3f} s' for k in ("queue_s","memory_wait_s","elapsed_s")),
              data["sample"], data["source"], data["checks"]]
    return "## " + t[0] + "\n\n" + "".join(f"- **{label}**  {value}\n" for label, value in
                                             zip(t[1:10] + t[11:], values))

