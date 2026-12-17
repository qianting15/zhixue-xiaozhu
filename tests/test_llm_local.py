# -*- coding: utf-8 -*-
from backend import hardware, llm


class _FakeResp:
    status_code = 200
    text = ""

    def json(self):
        return {"choices": [{"message": {"content": "连接成功"}}], "data": [{"id": "qwen2.5:3b"}]}


def test_local_url_detection():
    assert llm.is_local_url("http://127.0.0.1:11434/v1") is True
    assert llm.is_local_url("http://localhost:1234/v1") is True
    assert llm.is_local_url("HTTP://127.0.0.1:8000/v1") is True
    assert llm.is_local_url("https://api.deepseek.com/v1") is False
    assert llm.is_local_url("") is False
    assert llm.is_local_url(None) is False


def test_local_model_is_configured_without_key():
    assert llm.is_configured({"llm_base_url": "http://127.0.0.1:11434/v1", "llm_api_key": ""}) is True
    assert llm.is_configured({"llm_base_url": "https://api.deepseek.com/v1", "llm_api_key": ""}) is False
    assert llm.is_configured({"llm_base_url": "https://api.deepseek.com/v1", "llm_api_key": "sk-x"}) is True


def test_chat_local_sends_no_auth_header(monkeypatch):
    seen = {}

    def fake_post(url, json=None, timeout=None, headers=None):
        seen.update(url=url, headers=headers, payload=json)
        return _FakeResp()

    monkeypatch.setattr(llm.httpx, "post", fake_post)
    cfg = {"llm_base_url": "http://127.0.0.1:11434/v1", "llm_model": "qwen2.5:3b", "llm_api_key": ""}
    assert llm.chat(cfg, [{"role": "user", "content": "hi"}]) == "连接成功"
    assert seen["url"] == "http://127.0.0.1:11434/v1/chat/completions"
    assert "Authorization" not in seen["headers"]
    assert seen["payload"]["model"] == "qwen2.5:3b"

    cfg["llm_base_url"] = "https://api.deepseek.com/v1"
    cfg["llm_api_key"] = "sk-test"
    llm.chat(cfg, [{"role": "user", "content": "hi"}])
    assert seen["headers"]["Authorization"] == "Bearer sk-test"


def test_list_models_parses_ids(monkeypatch):
    monkeypatch.setattr(llm.httpx, "get", lambda url, headers=None, timeout=None: _FakeResp())
    assert llm.list_models("http://127.0.0.1:11434/v1") == ["qwen2.5:3b"]


def test_recommendation_prefers_gpu_fit():
    hw = {"ram_gb": 16, "vram_gb": 8, "disk_free_gb": 100}
    models, best = hardware.recommend_models(hw)
    assert best is not None and best["fit"] == "gpu"
    assert best["id"] == "qwen2.5:7b"
    assert any(m["recommended"] for m in models)


def test_recommendation_cpu_only_caps_size():
    hw = {"ram_gb": 16, "vram_gb": 0, "disk_free_gb": 100}
    _, best = hardware.recommend_models(hw)
    assert best is not None and best["fit"] == "cpu" and best["size_gb"] <= 2.2


def test_recommendation_low_memory_picks_small_model():
    hw = {"ram_gb": 4, "vram_gb": 0, "disk_free_gb": 100}
    _, best = hardware.recommend_models(hw)
    assert best is not None and best["id"] in ("qwen2.5:0.5b", "qwen2.5:1.5b")
