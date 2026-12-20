# -*- coding: utf-8 -*-
"""OpenAI 兼容大模型接口与运行设置。"""
import os
import sqlite3
from urllib.parse import urlparse

import httpx

DEFAULTS = {
    "llm_base_url": "https://api.deepseek.com/v1",
    "llm_model": "deepseek-chat",
    "llm_api_key": "",
}


class LLMError(RuntimeError):
    pass


def get_settings(conn: sqlite3.Connection) -> dict:
    cfg = dict(DEFAULTS)
    for r in conn.execute("SELECT key, value FROM settings"):
        if r["key"] in cfg:
            cfg[r["key"]] = r["value"] or ""
    if not cfg["llm_api_key"]:
        cfg["llm_api_key"] = os.environ.get("DEEPSEEK_API_KEY") or os.environ.get("LLM_API_KEY") or ""
    return cfg


def public_settings(conn: sqlite3.Connection) -> dict:
    cfg = get_settings(conn)
    key = cfg["llm_api_key"]
    return {
        "llm_base_url": cfg["llm_base_url"],
        "llm_model": cfg["llm_model"],
        "has_key": bool(key),
        "key_hint": (key[:3] + "…" + key[-3:]) if len(key) > 8 else ("已设置" if key else ""),
        "is_local": is_local_url(cfg["llm_base_url"]),
        "configured": is_configured(cfg),
    }


def save_settings(conn: sqlite3.Connection, base_url: str | None, model: str | None, api_key: str | None) -> None:
    if base_url is not None and base_url.strip():
        conn.execute("INSERT INTO settings(key,value) VALUES('llm_base_url',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (base_url.strip(),))
    if model is not None and model.strip():
        conn.execute("INSERT INTO settings(key,value) VALUES('llm_model',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (model.strip(),))
    if api_key is not None and api_key.strip():
        conn.execute("INSERT INTO settings(key,value) VALUES('llm_api_key',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (api_key.strip(),))
    conn.commit()


LOCAL_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "::1", "host.docker.internal"}


def is_local_url(base_url: str | None) -> bool:
    """指向本机/局域内自部署推理服务（Ollama、LM Studio、vLLM 等）的地址视为本地模型，无需 API Key。"""
    if not base_url:
        return False
    try:
        host = (urlparse(base_url.strip()).hostname or "").lower()
    except ValueError:
        return False
    return host in LOCAL_HOSTS or host.startswith("127.") or host.endswith(".local")


def is_configured(cfg: dict) -> bool:
    return bool(cfg.get("llm_api_key")) or is_local_url(cfg.get("llm_base_url"))


def chat(cfg: dict, messages: list[dict], temperature: float = 0.2, max_tokens: int = 1200) -> str:
    """调用 /chat/completions，返回助手文本。失败抛 LLMError。"""
    if not is_configured(cfg):
        raise LLMError("未配置大模型（未填写 API Key，也未使用本地模型地址）")
    base = (cfg["llm_base_url"] or DEFAULTS["llm_base_url"]).rstrip("/")
    url = base + "/chat/completions"
    payload = {
        "model": cfg["llm_model"] or DEFAULTS["llm_model"],
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    headers = {"Content-Type": "application/json"}
    if cfg.get("llm_api_key"):
        headers["Authorization"] = f"Bearer {cfg['llm_api_key']}"
    try:
        resp = httpx.post(url, json=payload, timeout=90, headers=headers)
    except httpx.HTTPError as e:
        raise LLMError(f"请求大模型接口失败：{e}") from e
    if resp.status_code >= 400:
        detail = resp.text[:200]
        raise LLMError(f"大模型接口返回 {resp.status_code}：{detail}")
    try:
        data = resp.json()
        return (data["choices"][0]["message"]["content"] or "").strip()
    except Exception as e:  # noqa: BLE001
        raise LLMError(f"大模型返回格式无法解析：{e}") from e


def chat_stream(cfg: dict, messages: list[dict], temperature: float = 0.2, max_tokens: int = 1200):
    """流式调用 /chat/completions，逐段产出助手文本。失败抛 LLMError。"""
    if not is_configured(cfg):
        raise LLMError("未配置大模型（未填写 API Key，也未使用本地模型地址）")
    base = (cfg["llm_base_url"] or DEFAULTS["llm_base_url"]).rstrip("/")
    url = base + "/chat/completions"
    payload = {
        "model": cfg["llm_model"] or DEFAULTS["llm_model"],
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": True,
    }
    headers = {"Content-Type": "application/json", "Accept": "text/event-stream"}
    if cfg.get("llm_api_key"):
        headers["Authorization"] = f"Bearer {cfg['llm_api_key']}"
    try:
        with httpx.stream("POST", url, json=payload, timeout=90, headers=headers) as resp:
            if resp.status_code >= 400:
                resp.read()
                raise LLMError(f"大模型接口返回 {resp.status_code}：{resp.text[:200]}")
            for line in resp.iter_lines():
                line = (line or "").strip()
                if not line or not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    chunk = __import__("json").loads(data)
                    delta = chunk["choices"][0].get("delta", {}).get("content")
                except Exception:  # noqa: BLE001
                    continue
                if delta:
                    yield delta
    except LLMError:
        raise
    except httpx.HTTPError as e:
        raise LLMError(f"请求大模型接口失败：{e}") from e


def list_models(base_url: str, api_key: str = "", timeout: float = 8.0) -> list[str]:
    """查询 OpenAI 兼容服务 /models，用于检测本地推理服务是否可用。"""
    base = (base_url or DEFAULTS["llm_base_url"]).rstrip("/")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    try:
        resp = httpx.get(base + "/models", headers=headers, timeout=timeout)
        if resp.status_code >= 400:
            raise LLMError(f"模型服务返回 {resp.status_code}：{resp.text[:160]}")
        data = resp.json()
        return [m.get("id", "") for m in data.get("data", []) if m.get("id")]
    except httpx.HTTPError as e:
        raise LLMError(f"连接本地模型服务失败：{e}") from e
    except LLMError:
        raise
    except Exception as e:  # noqa: BLE001
        raise LLMError(f"模型服务返回格式无法解析：{e}") from e
