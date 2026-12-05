"""Read-only loopback OBS browser source; no external APIs, credentials or control endpoints."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
from pathlib import Path
import threading

PAGE=Path(__file__).resolve().parent/"overlay.html"


class Spectator:
    def __init__(self,port=8766):
        self.lock=threading.Lock()
        self.payload=b'{"schema":1}'
        page=PAGE.read_bytes()
        owner=self
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path=="/":
                    data,kind=page,"text/html; charset=utf-8"
                elif self.path=="/state":
                    with owner.lock:
                        data=owner.payload
                    kind="application/json"
                else:
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header("Content-Type",kind)
                self.send_header("Content-Length",str(len(data)))
                self.send_header("Cache-Control","no-store")
                self.send_header("X-Content-Type-Options","nosniff")
                self.send_header("Content-Security-Policy","default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'")
                self.end_headers()
                try:
                    self.wfile.write(data)
                except (BrokenPipeError,ConnectionResetError):
                    pass

            def log_message(self,*args):
                pass
        self.server=ThreadingHTTPServer(("127.0.0.1",port),Handler)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()

    @property
    def port(self):
        return self.server.server_address[1]

    def publish(self,state):
        data=json.dumps(state,separators=(",",":"),allow_nan=False).encode("utf-8")
        with self.lock:
            self.payload=data

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
