"""Read-only loopback OBS browser source; no external APIs, credentials or control endpoints."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
from pathlib import Path
import threading
import time

PAGE=Path(__file__).resolve().parent/"overlay.html"


class Spectator:
    def __init__(self,port=8766,*,clock=time.monotonic,stale_after=5.):
        self.lock=threading.Lock()
        self.payload=b'{"schema":1}'
        self.last_publish=None
        self.clock=clock
        self.stale_after=stale_after
        page=PAGE.read_bytes()
        owner=self
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                status=200
                if self.path=="/":
                    data,kind=page,"text/html; charset=utf-8"
                elif self.path=="/state":
                    with owner.lock:
                        if owner.last_publish is None or owner.clock()-owner.last_publish>=owner.stale_after:
                            data=b'{"schema":1,"status":"unavailable"}'
                            status=503
                        else:
                            data=owner.payload
                    kind="application/json"
                else:
                    self.send_error(404)
                    return
                self.send_response(status)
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
            self.last_publish=self.clock()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
