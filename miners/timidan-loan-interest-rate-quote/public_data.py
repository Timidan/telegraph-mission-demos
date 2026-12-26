"""Small, bounded read from a miner's fixed HTTPS origin, with no redirects."""
from http.client import HTTPSConnection, HTTPException
from urllib.parse import urlencode

import threading, time
_routing = threading.Lock()
_next_route = 0.0

def fetch(host, path, **params):
    global _next_route
    if host == "routing.openstreetmap.de":
        with _routing:
            time.sleep(max(0, _next_route-time.monotonic()))
            _next_route = time.monotonic()+1.01
    return _fetch(host, path, **params)

def _fetch(host, path, **params):
    conn = HTTPSConnection(host, timeout=9)
    try:
        url = path + ("?" + urlencode(params) if params else "")
        conn.request("GET", url, headers={"User-Agent": "TelegraphLab/1.0 (+https://sanctions.eval.timidan.xyz/s2p2/miners/health)"})
        response = conn.getresponse()
        if response.status != 200:
            raise OSError(f"{host} returned {response.status}")
        data = response.read(2_000_001)
        if not data or len(data) > 2_000_000:
            raise OSError("Unexpected response size")
        return data
    except HTTPException as exc:
        raise OSError("Could not read the reference") from exc
    finally:
        conn.close()
