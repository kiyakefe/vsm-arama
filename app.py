"""Yerel demo sunucusu. Yalnız tanımlı dosya ve uçları sunar."""
import argparse
import io
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from engine import Engine, MODELS, ROOT
from evaluate import evaluate, export

ENGINE = Engine()
REPORT = evaluate(ENGINE)
EXTRA = evaluate(ENGINE, "extra.tsv")
STATIC = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
          "/app.js": ("app.js", "text/javascript")}


class Handler(BaseHTTPRequestHandler):
    def send(self, body, mime="application/json", status=200, filename="sonuclar.csv"):
        if mime == "application/json":
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        if mime == "text/csv":
            self.send_header("Content-Disposition", f"attachment; filename={filename}")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path in STATIC:
            name, mime = STATIC[url.path]
            self.send((ROOT / "web" / name).read_bytes(), mime)
        elif url.path in ("/analysis", "/results.csv"):
            dataset = parse_qs(url.query).get("set", ["main"])[0]
            if dataset not in ("main", "extra"):
                return self.send({"error": "Deney bulunamadı."}, status=400)
            report = EXTRA if dataset == "extra" else REPORT
            if url.path == "/analysis":
                return self.send(report)
            stream = io.StringIO()
            export(report, stream)
            self.send(stream.getvalue().encode("utf-8-sig"), "text/csv",
                      filename="ek_sonuclar.csv" if dataset == "extra" else "sonuclar.csv")
        elif url.path == "/search":
            params = parse_qs(url.query)
            query = params.get("q", [""])[0].strip()
            model = params.get("model", [MODELS[0]])[0]
            if model not in MODELS or not 1 <= len(query) <= 250:
                return self.send({"error": "Sorgu veya model geçersiz."}, status=400)
            self.send(ENGINE.search(query, model))
        else:
            self.send({"error": "Bulunamadı."}, status=404)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"http://127.0.0.1:{args.port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
