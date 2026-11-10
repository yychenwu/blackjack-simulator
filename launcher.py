"""
Entry point for PyInstaller bundle.
Starts the Streamlit server and opens the browser.
"""
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser


def _find_free_port(start: int = 8501) -> int:
    for port in range(start, start + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("localhost", port)) != 0:
                return port
    return start


PORT = _find_free_port()


def _open_browser():
    time.sleep(3)
    webbrowser.open(f"http://localhost:{PORT}")


def _show_error(msg: str):
    try:
        subprocess.run(
            ["osascript", "-e", f'display alert "黑傑克模擬器 啟動失敗" message "{msg}"'],
            check=False,
        )
    except Exception:
        pass


def main():
    if getattr(sys, "frozen", False):
        base_dir = sys._MEIPASS
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))

    app_path = os.path.join(base_dir, "app.py")
    if not os.path.exists(app_path):
        _show_error(f"找不到 app.py：{app_path}")
        sys.exit(1)

    threading.Thread(target=_open_browser, daemon=True).start()

    try:
        from streamlit.web import cli as stcli
    except ImportError as e:
        _show_error(f"無法載入 Streamlit：{e}")
        sys.exit(1)

    sys.argv = [
        "streamlit", "run", app_path,
        f"--server.port={PORT}",
        "--server.headless=true",
        "--server.fileWatcherType=none",
        "--browser.gatherUsageStats=false",
        "--global.developmentMode=false",
    ]
    sys.exit(stcli.main())


if __name__ == "__main__":
    main()
