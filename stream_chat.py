"""Outbound localhost-only Streamer.bot WebSocket chat adapter.

Protocol: https://docs.streamer.bot/api/websocket/requests
Authentication: https://docs.streamer.bot/api/websocket/guide/authentication
Platform events: Twitch.ChatMessage, YouTube.Message, Kick.ChatMessage.
"""
import base64
import hashlib
import json
import re
import threading
import time

SUBSCRIPTIONS={"Twitch":["ChatMessage"],"YouTube":["Message"],"Kick":["ChatMessage"]}
EVENTS={("Twitch","ChatMessage"):("twitch","text"),
        ("YouTube","Message"):("youtube","message"),
        ("Kick","ChatMessage"):("kick","text")}
COMMAND=re.compile(r"!maze ([1-9][0-9]{0,8}) ([123])",re.ASCII|re.IGNORECASE)
MAX_MESSAGE=128*1024


def auth_response(password,salt,challenge):
    secret=base64.b64encode(hashlib.sha256((password+salt).encode()).digest()).decode("ascii")
    return base64.b64encode(hashlib.sha256((secret+challenge).encode()).digest()).decode("ascii")


def decode_vote(frame):
    if not isinstance(frame,dict):
        return None
    event=frame.get("event")
    data=frame.get("data")
    if not isinstance(event,dict) or not isinstance(data,dict):
        return None
    source,kind=event.get("source"),event.get("type")
    if not isinstance(source,str) or not isinstance(kind,str):
        return None
    spec=EVENTS.get((source,kind))
    if spec is None or any(data.get(flag) for flag in ("isTest","anonymous","isAnonymous","isInternal","isFromSharedChatGuest")):
        return None
    meta=data.get("meta")
    if isinstance(meta,dict) and any(meta.get(flag) for flag in ("internal","isMe","isTest")):
        return None
    user=data.get("user")
    if not isinstance(user,dict):
        return None
    ident=user.get("id")
    text=data.get(spec[1])
    if not isinstance(ident,str) or not 0<len(ident)<=256 or not isinstance(text,str) or len(text)>64:
        return None
    match=COMMAND.fullmatch(text.strip())
    if not match:
        return None
    return spec[0],ident,int(match[1]),int(match[2])


def read_json(ws):
    raw=ws.recv()
    if raw in ("",None,b""):
        raise ConnectionError("closed")
    if not isinstance(raw,str) or len(raw)>MAX_MESSAGE:
        return None
    try:
        return json.loads(raw)
    except (ValueError,RecursionError):
        return None


class ChatBridge:
    def __init__(self,poll,port=8080,password=None):
        import websocket
        if not 1<=port<=65535:
            raise ValueError("invalid local chat port")
        self.poll=poll
        self.port=port
        self.password=password
        self.ws_module=websocket
        self.connected=threading.Event()
        self.stop=threading.Event()
        self.worker=threading.Thread(target=self.run,daemon=True,name="maze-chat")
        self.worker.start()

    def exchange(self,ws,request):
        ws.send(json.dumps(request,separators=(",",":")))
        deadline=time.monotonic()+5
        while not self.stop.is_set() and time.monotonic()<deadline:
            try:
                reply=read_json(ws)
            except self.ws_module.WebSocketTimeoutException:
                continue
            if isinstance(reply,dict) and reply.get("id")==request["id"]:
                if reply.get("status")!="ok":
                    raise ConnectionError("request rejected")
                return
        raise ConnectionError("request timeout")

    def session(self,ws):
        hello=read_json(ws)
        if not isinstance(hello,dict) or hello.get("request")!="Hello":
            raise ConnectionError("unexpected handshake")
        auth=hello.get("authentication")
        if auth is not None:
            if (not self.password or not isinstance(auth,dict) or
                    not all(isinstance(auth.get(k),str) for k in ("salt","challenge"))):
                raise ConnectionError("authentication required")
            self.exchange(ws,{"request":"Authenticate","id":"maze-auth",
                "authentication":auth_response(self.password,auth["salt"],auth["challenge"])})
        elif self.password:
            raise ConnectionError("expected authenticated server")
        self.exchange(ws,{"request":"Subscribe","id":"maze-chat","events":SUBSCRIPTIONS})
        self.connected.set()
        while not self.stop.is_set():
            try:
                event=read_json(ws)
            except self.ws_module.WebSocketTimeoutException:
                continue
            vote=decode_vote(event)
            if vote:
                self.poll.vote(*vote)

    def run(self):
        delay=1
        while not self.stop.is_set():
            ws=None
            try:
                # Literal IPv4 loopback only; no proxy, redirects, or inbound game commands.
                ws=self.ws_module.create_connection(
                    f"ws://127.0.0.1:{self.port}/",timeout=2,
                    http_no_proxy=["127.0.0.1"],redirect_limit=0,suppress_origin=True)
                self.session(ws)
            except (OSError,ValueError,ConnectionError,self.ws_module.WebSocketException):
                pass
            finally:
                was_connected=self.connected.is_set()
                self.connected.clear()
                if ws is not None:
                    try:
                        ws.close(timeout=.2)
                    except (OSError,self.ws_module.WebSocketException):
                        pass
            if was_connected:
                delay=1
            self.stop.wait(delay)
            delay=min(30,delay*2)

    def close(self):
        self.stop.set()
        self.worker.join(timeout=6)
