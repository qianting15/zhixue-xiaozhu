# -*- coding: utf-8 -*-
"""本机硬件探测与本地大模型推荐。"""
import ctypes
import json
import os
import platform
import shutil
import subprocess
import time

import httpx

OLLAMA_DOWNLOAD = "https://ollama.com/download"

MODEL_CATALOG = [
    {
        "id": "qwen2.5:0.5b", "name": "Qwen2.5 0.5B Instruct", "size_gb": 0.4,
        "min_ram_gb": 4, "min_vram_gb": 1.5, "tags": ["极轻量"],
        "desc": "体积极小、几乎不挑电脑；只适合简单问答，回答质量有限。",
    },
    {
        "id": "qwen2.5:1.5b", "name": "Qwen2.5 1.5B Instruct", "size_gb": 1.0,
        "min_ram_gb": 4, "min_vram_gb": 2.5, "tags": ["入门"],
        "desc": "体积小、中文表现尚可，适合 8GB 内存以下的低配电脑。",
    },
    {
        "id": "qwen2.5:3b", "name": "Qwen2.5 3B Instruct", "size_gb": 1.9,
        "min_ram_gb": 8, "min_vram_gb": 3.5, "tags": ["均衡推荐"],
        "desc": "均衡之选：中文理解、问答与出题都有不错可读性，普通电脑也能流畅运行。",
    },
    {
        "id": "qwen2.5:7b", "name": "Qwen2.5 7B Instruct", "size_gb": 4.7,
        "min_ram_gb": 16, "min_vram_gb": 7, "tags": ["高质量"],
        "desc": "质量更好，适合带 8GB 显存的独显或 16GB 以上内存的电脑。",
    },
    {
        "id": "qwen2.5:14b", "name": "Qwen2.5 14B Instruct", "size_gb": 9.0,
        "min_ram_gb": 24, "min_vram_gb": 12, "tags": ["旗舰"],
        "desc": "接近在线小模型体验，需要 12GB 以上显存或 24GB 以上内存。",
    },
    {
        "id": "deepseek-r1:1.5b", "name": "DeepSeek-R1-Distill-Qwen 1.5B", "size_gb": 1.1,
        "min_ram_gb": 4, "min_vram_gb": 2.5, "tags": ["推理"],
        "desc": "带思维链的蒸馏小模型，回答更有条理，速度略慢。",
    },
    {
        "id": "deepseek-r1:7b", "name": "DeepSeek-R1-Distill-Qwen 7B", "size_gb": 4.7,
        "min_ram_gb": 16, "min_vram_gb": 7, "tags": ["推理", "高质量"],
        "desc": "带推理过程、质量较好，需要 8GB 显存或 16GB 内存。",
    },
    {
        "id": "llama3.2:3b", "name": "Llama 3.2 3B", "size_gb": 2.0,
        "min_ram_gb": 8, "min_vram_gb": 3.5, "tags": ["备选"],
        "desc": "英文能力好、中文一般，可作为备选。",
    },
]

LOCAL_SERVERS = [
    {"name": "Ollama", "base_url": "http://127.0.0.1:11434/v1", "probe": "http://127.0.0.1:11434/api/tags", "kind": "ollama"},
    {"name": "LM Studio", "base_url": "http://127.0.0.1:1234/v1", "probe": "http://127.0.0.1:1234/v1/models", "kind": "openai"},
]

_cache = {"at": 0.0, "hardware": None}


def _run(cmd, timeout=6):
    kwargs = {}
    if os.name == "nt":
        kwargs["creationflags"] = 0x08000000  # CREATE_NO_WINDOW
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, **kwargs).stdout
        return (out or "").strip()
    except Exception:
        return ""


def _ram_gb():
    if os.name == "nt":
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]
        st = MEMORYSTATUSEX()
        st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
            return st.ullTotalPhys / (1024 ** 3)
    try:
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / (1024 ** 3)
    except Exception:
        return 0.0


def _nvidia_gpus():
    out = _run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"], timeout=4)
    gpus = []
    for line in out.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) >= 2:
            try:
                gpus.append({"name": parts[0], "vram_gb": round(float(parts[1]) / 1024, 1)})
            except ValueError:
                pass
    return gpus


def _windows_specs():
    script = (
        "$p = Get-CimInstance Win32_Processor | Select-Object -First 1 Name,NumberOfCores,NumberOfLogicalProcessors;"
        "$g = @(Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM);"
        "@{cpu=$p.Name;cores=$p.NumberOfCores;logical=$p.NumberOfLogicalProcessors;"
        "gpus=@($g | ForEach-Object { @{name=$_.Name; adapter_ram=[int64]$_.AdapterRAM} })} | ConvertTo-Json -Compress -Depth 4"
    )
    out = _run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], timeout=8)
    if not out:
        return {}, []
    try:
        data = json.loads(out)
    except Exception:
        return {}, []
    gpus = []
    for g in data.get("gpus") or []:
        name = (g.get("name") or "").strip()
        if not name or "Microsoft Basic" in name or "远程" in name:
            continue
        ram = int(g.get("adapter_ram") or 0)
        # 4GB 是 AdapterRAM 的 32 位上限，达到该值说明显存未知
        vram = round(ram / (1024 ** 3), 1) if 0 < ram < 4 * 1024 ** 3 else None
        gpus.append({"name": name, "vram_gb": vram})
    return data, gpus


def hardware_info(refresh=False):
    now = time.time()
    if not refresh and _cache["hardware"] and now - _cache["at"] < 60:
        return _cache["hardware"]
    cpu = platform.processor() or platform.machine() or "未知处理器"
    cores = os.cpu_count() or 0
    gpus = []
    if os.name == "nt":
        specs, win_gpus = _windows_specs()
        if specs.get("cpu"):
            cpu = str(specs["cpu"]).strip()
        if specs.get("cores"):
            cores = int(specs["cores"])
        gpus = _nvidia_gpus() or win_gpus
        # 核显名称带 Intel / Radeon(TM) Graphics 等通常无独立显存
    else:
        gpus = _nvidia_gpus()
        if not cpu or "x86_64" == cpu:
            cpu = (platform.processor() or "未知处理器")
    ram = _ram_gb()
    try:
        disk_free = shutil.disk_usage(os.path.expanduser("~")).free / (1024 ** 3)
    except Exception:
        disk_free = 0.0
    vram = max([g["vram_gb"] for g in gpus if g.get("vram_gb")] or [0.0])
    hw = {
        "os": f"{platform.system()} {platform.release()}".strip(),
        "cpu": cpu,
        "cores": cores,
        "ram_gb": round(ram, 1),
        "gpus": gpus,
        "vram_gb": round(vram, 1),
        "disk_free_gb": round(disk_free, 1),
    }
    _cache.update(at=now, hardware=hw)
    return hw


def _fit_for(model, hw):
    if hw["vram_gb"] and hw["vram_gb"] >= model["min_vram_gb"]:
        return "gpu"
    if hw["ram_gb"] >= model["min_ram_gb"]:
        return "cpu"
    return "heavy"


def recommend_models(hw):
    models = []
    for m in MODEL_CATALOG:
        item = dict(m)
        item["fit"] = _fit_for(m, hw)
        item["pull_command"] = f"ollama pull {m['id']}"
        item["library_url"] = f"https://ollama.com/library/{m['id'].split(':')[0]}"
        item["disk_ok"] = hw["disk_free_gb"] == 0 or hw["disk_free_gb"] >= m["size_gb"] + 2
        models.append(item)

    gpu_fit = [m for m in models if m["fit"] == "gpu" and m["disk_ok"]]
    cpu_fit = [m for m in models if m["fit"] == "cpu" and m["disk_ok"]]
    if gpu_fit:
        best = max(gpu_fit, key=lambda m: m["size_gb"])
    else:
        # 纯 CPU 推理时不宜推荐过大模型：内存 >=32GB 可上 7B，否则最多 3B
        limit = 5.0 if hw["ram_gb"] >= 32 else 2.2
        candidates = [m for m in cpu_fit if m["size_gb"] <= limit] or cpu_fit
        preferred = [m for m in candidates if m["id"] in ("qwen2.5:3b", "qwen2.5:1.5b", "qwen2.5:0.5b")]
        best = max(preferred or candidates, key=lambda m: m["size_gb"]) if candidates else None
    recommended_id = best["id"] if best else None
    for m in models:
        m["recommended"] = m["id"] == recommended_id
    return models, best


def detect_local_servers():
    servers = []
    for s in LOCAL_SERVERS:
        try:
            r = httpx.get(s["probe"], timeout=0.8)
            if r.status_code >= 400:
                continue
            data = r.json()
            if s["kind"] == "ollama":
                names = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
            else:
                names = [m.get("id", "") for m in data.get("data", []) if m.get("id")]
            servers.append({"name": s["name"], "base_url": s["base_url"], "models": names, "running": True})
        except Exception:
            continue
    return servers


def system_report(refresh=False):
    hw = hardware_info(refresh=refresh)
    models, best = recommend_models(hw)
    servers = detect_local_servers()
    gpu_text = "、".join(
        f"{g['name']}（显存 {g['vram_gb']} GB）" if g.get("vram_gb") else g["name"] for g in hw["gpus"]
    ) or "未检测到独立显卡"
    if best:
        ram_need = f"{best['min_vram_gb']}GB 显存" if best["fit"] == "gpu" else f"{best['min_ram_gb']}GB 内存"
        advice = f"你的电脑：{hw['ram_gb']}GB 内存，{gpu_text}。推荐 {best['name']}（约 {best['size_gb']}GB 磁盘，需 {ram_need}）。"
    else:
        advice = "本机配置较低，建议使用 0.5B/1.5B 小模型或直接使用在线 API Key 模式。"
    return {
        **hw,
        "gpu_summary": gpu_text,
        "ollama_installed": bool(shutil.which("ollama")),
        "ollama_download_url": OLLAMA_DOWNLOAD,
        "local_servers": servers,
        "models": models,
        "recommended_id": best["id"] if best else None,
        "advice": advice,
    }
