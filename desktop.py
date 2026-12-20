# -*- coding: utf-8 -*-
"""鲸音学园 Windows 桌面版启动器：内置后端服务并以原生应用窗口打开。"""
import ctypes
import os
import socket
import sys
import threading
import time
import urllib.request
from pathlib import Path

APP_NAME = "鲸音学园"
WINDOW_TITLE = "鲸音学园 · AI 课程学习助手"
CLOSING_ANIM_SECONDS = 1.6


def app_dir() -> Path:
    """可执行文件所在目录（打包后）或项目根目录（源码运行）。"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def show_error(message: str) -> None:
    """无控制台时弹出系统消息框提示错误。"""
    try:
        ctypes.windll.user32.MessageBoxW(0, message, APP_NAME, 0x10)
    except Exception:
        print(message)


def resolve_db_path(base: Path) -> Path:
    """数据默认存放在程序旁边的 data 目录；不可写时退回用户目录。"""
    for candidate in (base / "data", Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "ZhixueXiaozhu"):
        try:
            candidate.mkdir(parents=True, exist_ok=True)
            probe = candidate / ".write_test"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink()
            return candidate / "zhixue.db"
        except OSError:
            continue
    return Path.home() / "zhixue.db"


def setup_dpi() -> float:
    """开启 DPI 感知：高缩放屏幕（如 150%）下 WebView2 若按非感知窗口渲染会被放大裁剪。返回缩放倍率。"""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
    try:
        return max(1.0, ctypes.windll.user32.GetDpiForSystem() / 96.0)
    except Exception:
        return 1.0


def window_geometry(scale: float):
    """按逻辑像素计算窗口尺寸（pywebview 接收逻辑尺寸并自行适配 DPI），不超过屏幕可用区域。"""
    try:
        user32 = ctypes.windll.user32
        sw = user32.GetSystemMetrics(0) / scale
        sh = user32.GetSystemMetrics(1) / scale
    except Exception:
        sw, sh = 1280.0, 800.0
    width = min(1280.0, max(960.0, sw - 80.0))
    height = min(880.0, max(640.0, sh - 100.0))
    x = max(0.0, (sw - width) / 2.0)
    y = max(0.0, (sh - height) / 2.0 - 20.0)
    return int(width), int(height), (900, 600), int(x), int(y)


def pick_port(preferred: int = 8000) -> int:
    for port in (preferred, 0):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind(("127.0.0.1", port))
            return s.getsockname()[1]
        except OSError:
            continue
        finally:
            s.close()
    raise RuntimeError("没有可用端口")


def wait_ready(url: str, timeout: float = 60.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.3)
    return False


def start_backend(port: int):
    import uvicorn
    from backend.main import app

    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning", access_log=False, log_config=None)
    server = uvicorn.Server(config)
    server.install_signal_handlers = lambda: None
    thread = threading.Thread(target=server.run, name="zhixue-server", daemon=True)
    thread.start()
    return server, thread


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    scale = setup_dpi()
    base = app_dir()
    db_file = resolve_db_path(base)
    os.environ["ZHIXUE_DB"] = str(db_file)

    port = pick_port()
    url = f"http://127.0.0.1:{port}"
    server, thread = start_backend(port)
    if not wait_ready(f"{url}/api/health"):
        show_error("后端服务启动失败，请检查是否有杀毒软件拦截，或把程序放到普通目录后重试。")
        return 1

    try:
        import webview
    except Exception as exc:  # pywebview 缺失时退回浏览器模式，保证仍可使用
        import webbrowser
        webbrowser.open(url)
        try:
            while thread.is_alive():
                time.sleep(0.5)
        except KeyboardInterrupt:
            pass
        server.should_exit = True
        thread.join(timeout=5)
        if not getattr(sys, "frozen", False):
            print(f"未安装 pywebview，已改用浏览器打开：{url}（{exc}）")
        return 0

    webview.settings["ALLOW_DOWNLOADS"] = True
    win_w, win_h, min_size, win_x, win_y = window_geometry(scale)
    try:
        win = webview.create_window(
            WINDOW_TITLE,
            url,
            width=win_w,
            height=win_h,
            x=win_x,
            y=win_y,
            min_size=min_size,
            background_color="#f2f8ff",
            confirm_close=False,
        )

        def recenter():
            try:
                win.move(win_x, win_y)
            except Exception:
                pass

        closing_state = {"animating": False, "allow": False}

        def on_closing():
            """首次点关闭时先让页面播放结束动画，动画结束后再真正销毁窗口。"""
            if closing_state["allow"]:
                return True
            if closing_state["animating"]:
                return False
            closing_state["animating"] = True

            def play_and_finish():
                # 该事件在 WinForms UI 线程同步执行，不能在回调里直接等待 evaluate_js，否则会阻塞窗口消息循环
                played = False
                try:
                    played = bool(win.evaluate_js("window.__zxyClosing && window.__zxyClosing()"))
                except Exception:
                    played = False
                time.sleep(CLOSING_ANIM_SECONDS if played else 0.15)
                closing_state["allow"] = True
                try:
                    win.destroy()
                except Exception:
                    pass

            threading.Thread(target=play_and_finish, name="zhixue-closing", daemon=True).start()
            return False

        win.events.closing += on_closing
        webview.start(recenter, debug=False)
    except Exception as exc:
        show_error(f"无法创建应用窗口：{exc}\n请确认系统已安装 Microsoft Edge WebView2 运行时。")
        server.should_exit = True
        thread.join(timeout=5)
        return 1

    server.should_exit = True
    thread.join(timeout=5)
    return 0


if __name__ == "__main__":
    code = main()
    if code != 0 and getattr(sys, "frozen", False):
        show_error("鲸音学园启动失败，请重新解压或联系开发者。")
    sys.exit(code)
