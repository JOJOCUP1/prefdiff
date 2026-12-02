"""Small status page for the free CPU Space."""

from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

from bot.watcher import main


class Status(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"prefdiff dataset watcher. Best-effort while this free Space is awake. See Space logs and the persistent state dataset for status. No uptime guarantee.\n")


if __name__ == "__main__":
    Thread(target=main, daemon=True).start()
    HTTPServer(("0.0.0.0", 7860), Status).serve_forever()
