"""The list of open Stellar Divide games on the internet. Needs only Python 3.9 or newer.

python list_server.py

Games are kept in memory for a minute after their host last spoke up; nothing is written down. Settings, from the
environment:
  PORT           where to listen, 8080 if not given
  BEHIND_PROXY   1 when a hosting service passes requests on, so the players' own addresses come from X-Forwarded-For
  ALLOW_PRIVATE  1 to list addresses that only work at home, for trying it out
"""
import hmac
import ipaddress
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KEEP_SECONDS = 60
MOST_GAMES = 500
MOST_PER_ADDRESS = 4
MOST_ASKS = 90  # A minute from one address.
MOST_BYTES = 1024


def _whole(value, least, most):
    return type(value) is int and least <= value <= most


class Games:
    def __init__(self, clock=time.monotonic, allow_private=False):
        self._clock = clock
        self._allow_private = allow_private
        self._games = {}  # (address, token) -> (last heard, game)
        self._asks = {}  # address -> (minute began, how many)
        self._lock = threading.Lock()

    def put(self, ip, said):
        """Adds or refreshes a game. Returns what is wrong with it, or ""."""
        if not self._reachable(ip):
            return "Friends can't reach your address."
        if not isinstance(said, dict):
            return "That is not a game."
        token, name, version = said.get("token"), said.get("name"), said.get("version")
        if not isinstance(token, str) or not 16 <= len(token) <= 64:
            return "That is not a token."
        if not isinstance(name, str) or not isinstance(version, str) or not isinstance(said.get("started"), bool) \
                or not _whole(said.get("id"), 0, 2**53) or not _whole(said.get("port"), 1, 65535) \
                or not _whole(said.get("players"), 1, 9999):
            return "That is not a game."
        name = "".join(c for c in name if c.isprintable()).strip()[:24]
        if not name:
            return "The game needs a name."
        game = {"ip": ip, "id": said["id"], "name": name, "port": said["port"], "players": said["players"],
                "version": version[:16], "started": said["started"]}
        with self._lock:
            self._forget()
            if (ip, token) not in self._games:
                if len(self._games) >= MOST_GAMES:
                    return "The list is full."
                if sum(key[0] == ip for key in self._games) >= MOST_PER_ADDRESS:
                    return "Too many games from your address."
            self._games[ip, token] = (self._clock(), game)
        return ""

    def close(self, ip, token):
        with self._lock:
            for key in list(self._games):
                if key[0] == ip and isinstance(token, str) and hmac.compare_digest(key[1].encode(), token.encode()):
                    del self._games[key]

    def list(self):
        with self._lock:
            self._forget()
            return [game for _, game in self._games.values()]

    def may_ask(self, ip):
        now = self._clock()
        with self._lock:
            if len(self._asks) > 10000:
                self._asks = {who: seen for who, seen in self._asks.items() if now - seen[0] < 60}
            began, many = self._asks.get(ip, (now, 0))
            if now - began >= 60:
                began, many = now, 0
            self._asks[ip] = (began, many + 1)
            return many < MOST_ASKS

    def _forget(self):
        now = self._clock()
        self._games = {key: kept for key, kept in self._games.items() if now - kept[0] <= KEEP_SECONDS}

    def _reachable(self, ip):
        try:
            address = ipaddress.IPv4Address(ip)
        except ValueError:
            return False
        return self._allow_private or address.is_global


def make_server(host, port, behind_proxy=False, allow_private=False):
    games = Games(allow_private=allow_private)

    class Handler(BaseHTTPRequestHandler):
        timeout = 10
        server_version = "StellarDivideList"
        sys_version = ""

        def do_GET(self):
            if self._ready():
                self._answer(200, {"games": games.list()})

        def do_POST(self):
            if not self._ready():
                return
            try:
                size = int(self.headers.get("Content-Length", ""))
            except ValueError:
                size = -1
            if size > MOST_BYTES:
                return self._answer(413, {"error": "Too long."})
            try:
                said = json.loads(self.rfile.read(max(size, 0)))
            except (ValueError, RecursionError):
                return self._answer(400, {"error": "That is not JSON."})
            if isinstance(said, dict) and said.get("closed") is True:
                games.close(self._who(), said.get("token"))
                return self._answer(200, {})
            problem = games.put(self._who(), said)
            self._answer(400 if problem else 200, {"error": problem} if problem else {})

        def _ready(self):
            if self.path != "/games":
                self._answer(404, {"error": "Nothing here."})
            elif not games.may_ask(self._who()):
                self._answer(429, {"error": "Too many requests."})
            else:
                return True
            return False

        def _who(self):
            if behind_proxy:
                # Whoever asks can write anything first; the last entry is what the proxy itself saw.
                return self.headers.get("X-Forwarded-For", "").split(",")[-1].strip()
            return self.client_address[0]

        def _answer(self, status, body):
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(data)
            self.close_connection = True

        def log_message(self, *_):
            pass  # Players' addresses are nobody's business.

    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    return server


if __name__ == "__main__":
    listen = int(os.environ.get("PORT", "8080"))
    print("Listing games on port %d" % listen, flush=True)
    make_server("0.0.0.0", listen, os.environ.get("BEHIND_PROXY") == "1", os.environ.get("ALLOW_PRIVATE") == "1").serve_forever()
