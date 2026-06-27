"""One-click local launcher.

Run:
    python run.py

The script prefers FastAPI + uvicorn for real file upload.  If uvicorn is not
installed, it falls back to a standard-library demo server that can still run
the complete bundled business workflow.
"""

from __future__ import annotations

import os
import sys


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    try:
        import uvicorn

        print(f"启动FastAPI本地服务：http://127.0.0.1:{port}")
        uvicorn.run("api:app", host="127.0.0.1", port=port, reload=False)
    except Exception as exc:
        print(f"FastAPI/uvicorn启动失败，切换到轻量降级服务：{exc}")
        from simple_server import serve

        serve(port)


if __name__ == "__main__":
    sys.path.insert(0, ".")
    main()
