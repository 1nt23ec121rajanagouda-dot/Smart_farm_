"""Launch both local services from the same environment on macOS, Windows or Linux."""
import subprocess
import sys
import socket
import time
from pathlib import Path

root = Path(__file__).resolve().parent
if __name__ == "__main__":
    for port in (8000, 8501):
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1",port))
            except OSError:
                sys.exit(f"Local port {port} is already in use. Close the earlier service and retry.")
    services = []
    try:
        for args in (["uvicorn","receiver:app","--host","127.0.0.1","--port","8000"],
                     ["streamlit","run","app.py","--global.developmentMode=false","--server.address","127.0.0.1","--server.port","8501"]):
            services.append(subprocess.Popen([sys.executable,"-m",*args],cwd=root))
        while all(s.poll() is None for s in services):
            time.sleep(.5)
    except KeyboardInterrupt:
        pass
    finally:
        for s in services:
            if s.poll() is None:
                s.terminate()
        for s in services:
            s.wait()
