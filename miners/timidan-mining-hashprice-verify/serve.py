"""Local HTTP server for MINING_HASHPRICE_VERIFY_GENERAL."""
import json
import math
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import MINING_HASHPRICE_VERIFY_GENERAL as miner

SCHEMA = {'request': {'params': [{'name': 'block_height',
                         'type': 'integer',
                         'required': True,
                         'description': 'Bitcoin block height',
                         'min': 0,
                         'max': 100000000}]},
 'response': {'fields': [{'name': 'hashprice_sats_per_ph_day',
                          'description': 'Bitcoin hashprice at block height {key}, in satoshis per '
                                         'PH/s per day',
                          'type': 'number',
                          'unit': 'sats per PH/s per day',
                          'unit_aliases': {'BTC per PH/s per day': 100000000},
                          'range': [1, 1000000000],
                          'user_description': 'Bitcoin hashprice that answers this request, in '
                                              'satoshis per PH/s per day: {query}',
                          'scored': True,
                          'decimals': 6},
                         {'name': 'block_height',
                          'description': 'The block height the hashprice is computed at',
                          'type': 'integer',
                          'range': [0, 100000000],
                          'off_chain': True},
                         {'name': 'hashrate_eh_s',
                          'description': 'Implied network hashrate, EH/s',
                          'type': 'number',
                          'unit': 'EH/s',
                          'range': [0, 10000000],
                          'decimals': 6,
                          'off_chain': True},
                         {'name': 'hashprice_usd_per_ph_day',
                          'description': 'Hashprice in US dollars per PH/s per day, when given',
                          'type': 'number',
                          'unit': 'USD per PH/s per day',
                          'range': [0, 10000000],
                          'decimals': 6,
                          'off_chain': True}]}}
SERVICES = {"/mining-hashprice-verify": (miner, SCHEMA)}


def valid(field, value):
    typ = field["type"]
    if typ in ("number", "integer"):
        if typ == "integer" and type(value) is not int:
            return False
        low, high = field.get("range", [-math.inf, math.inf])
        return type(value) in (float, int) and math.isfinite(value) and low <= value <= high
    if typ == "enum":
        return value in field["allowed"]
    return isinstance(value, {"string": str, "list": list, "bool": bool, "datetime": str, "date": str}[typ])

def answer(route, params):
    module, detail = SERVICES[route]
    if isinstance(params, dict):
        params = params.copy()
        for field in detail["request"]["params"]:
            key = field["name"]
            x = params.get(key)
            if field.get("type") in ("number", "integer") and type(x) in (float, int):
                if (field["type"] == "integer" and type(x) != int or
                    not field.get("min", -math.inf) <= x <= field.get("max", math.inf)):
                    raise ValueError("Invalid numeric value for " + key)
                params[key] = str(x)
    required = {p["name"] for p in detail["request"]["params"] if p.get("required")}
    keys = {p["name"] for p in detail["request"]["params"]}
    if not isinstance(params, dict) or not required <= params.keys() <= keys or any(
        not isinstance(v, str) or not v.strip() for v in params.values()
    ):
        raise ValueError("Supply the documented, nonempty string parameters.")
    result = module.solve(**params)
    for field in detail["response"]["fields"]:
        key = field["name"]
        if key not in result and field.get("off_chain"):
            continue
        if key not in result or not valid(field, result[key]):
            raise RuntimeError("Output does not match the intent contract for " + key)
    return result

def unique_params(pairs):
    params = dict(pairs)
    if len(params) != len(pairs):
        raise ValueError("Repeated request field.")
    return params

class Handler(BaseHTTPRequestHandler):
    def reply(self, status, data):
        body = json.dumps(data, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            return self.reply(200, {"routes": sorted(SERVICES)})
        self.reply(404, {"error": "Use POST with a documented route."})

    def do_POST(self):
        if self.path not in SERVICES:
            return self.reply(404, {"error": "Unknown intent"})
        if self.headers.get_content_type() != "application/json":
            return self.reply(415, {"error": "Expected JSON."})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 65536:
                return self.reply(413, {"error": "Expected 1 to 65536 bytes."})
            params = json.loads(self.rfile.read(size), object_pairs_hook=unique_params)
            result = answer(self.path, params)
        except (ValueError, RecursionError, ArithmeticError) as exc:
            reason = "fields" if str(exc)=="Supply the documented, nonempty string parameters." else "json" if isinstance(exc, json.JSONDecodeError) else "unsupported"
            self.log_message("rejection %s %s", self.path, reason)
            return self.reply(422, {"error": str(exc)[:220]})
        except OSError:
            return self.reply(503, {"error": "Upstream unavailable."})
        except Exception:
            return self.reply(500, {"error": "Could not verify the result."})
        self.reply(200, result)

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8702
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as api:
        print("Serving", *SERVICES, "on", api.server_address, flush=True)
        api.serve_forever()
