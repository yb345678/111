"""Standard-library fallback web server.

This server is used only when FastAPI/uvicorn are unavailable.  It keeps the
local demo alive with no extra dependencies by serving the static page and the
bundled `/api/demo` workflow.
"""

from __future__ import annotations

import json
import shutil
import cgi
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from urllib.parse import quote

from router import generate_report
from utils import OUTPUT_DIR, ROOT_DIR, ensure_dirs, now_stamp, safe_filename


class DemoHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT_DIR / "static"), **kwargs)

    def _send_json(self, payload, status=200):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/demo":
            report = generate_report(str(ROOT_DIR / "demo_data" / "mock_tender.pdf"), str(ROOT_DIR / "demo_data" / "company_qualification.xlsx"))
            self._send_json(report)
            return
        if parsed.path == "/download":
            target = Path(parse_qs(parsed.query).get("path", [""])[0]).resolve()
            if OUTPUT_DIR.resolve() in target.parents and target.exists():
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(target.name)}")
                data = target.read_bytes()
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            self._send_json({"error": "文件不存在或不允许下载"}, 404)
            return
        super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/analyze":
            self._send_json({"error": "not found"}, 404)
            return

        form = cgi.FieldStorage(fp=self.rfile, headers=self.headers, environ={"REQUEST_METHOD": "POST"})
        tender = form["tender_pdf"] if "tender_pdf" in form else None
        qualification = form["qualification_file"] if "qualification_file" in form else None
        if not tender or not qualification:
            self._send_json({"error": "请上传招标PDF与企业资质文件"}, 400)
            return

        upload_dir = OUTPUT_DIR / f"fallback_upload_{now_stamp()}"
        upload_dir.mkdir(parents=True, exist_ok=True)
        tender_name = tender.filename or "tender.pdf"
        qualification_name = qualification.filename or "qualification.xlsx"
        tender_path = upload_dir / f"{safe_filename(tender_name)}{Path(tender_name).suffix or '.pdf'}"
        qualification_path = upload_dir / f"{safe_filename(qualification_name)}{Path(qualification_name).suffix or '.xlsx'}"

        with tender_path.open("wb") as handle:
            shutil.copyfileobj(tender.file, handle)
        with qualification_path.open("wb") as handle:
            shutil.copyfileobj(qualification.file, handle)

        report = generate_report(str(tender_path), str(qualification_path), str(upload_dir / "report"))
        self._send_json(report)


def serve(port: int = 8000):
    ensure_dirs()
    server = ThreadingHTTPServer(("127.0.0.1", port), DemoHandler)
    print(f"本地演示服务已启动：http://127.0.0.1:{port}")
    print("FastAPI不可用时当前为标准库降级模式，可点击“运行内置Demo”完成闭环演示。")
    server.serve_forever()


if __name__ == "__main__":
    serve()
