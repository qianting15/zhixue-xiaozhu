# -*- coding: utf-8 -*-
"""OpenAI 兼容大模型接口与运行设置。"""
import os
import sqlite3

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


def is_configured(cfg: dict) -> bool:
    return bool(cfg.get("llm_api_key"))


def chat(cfg: dict, messages: list[dict], temperature: float = 0.2, max_tokens: int = 1200) -> str:
    """调用 /chat/completions，返回助手文本。失败抛 LLMError。"""
    if not is_configured(cfg):
        raise LLMError("未配置大模型 API Key")
    base = (cfg["llm_base_url"] or DEFAULTS["llm_base_url"]).rstrip("/")
    url = base + "/chat/completions"
    payload = {
        "model": cfg["llm_model"] or DEFAULTS["llm_model"],
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    try:
        resp = httpx.post(url, json=payload, timeout=90,
                          headers={"Authorization": f"Bearer {cfg['llm_api_key']}", "Content-Type": "application/json"})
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
