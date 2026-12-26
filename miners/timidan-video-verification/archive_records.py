"""Bounded public metadata reads. No redirects or user-selected hosts."""
from http.client import HTTPSConnection, HTTPException
import json
from urllib.parse import urlencode, urlsplit, unquote


def path_at(raw,host):
    if not isinstance(raw,str) or not raw.isascii() or len(raw)>1024 or any(c.isspace() for c in raw):
        raise ValueError("Provide an encoded HTTPS catalog URL.")
    link = urlsplit(raw)
    if link.scheme!="https" or link.netloc!=host or link.query or link.fragment:
        raise ValueError("Supply the official asset URL without tracking parameters.")
    return unquote(link.path,errors="strict")


def public_record(host,path,**params):
    if host not in {"api.github.com","images-api.nasa.gov","commons.wikimedia.org"} or not path.startswith("/"):
        raise ValueError("Unsupported archive.")
    conn = HTTPSConnection(host,timeout=8)
    try:
        target = path+("?"+urlencode(params) if params else "")
        conn.request("GET",target,headers={"Accept":"application/json","User-Agent":"TelegraphProvenance/1.0 (public archive metadata)"})
        response = conn.getresponse()
        if response.status in (400,404,422):
            raise ValueError("No matching published archive entry.")
        if response.status!=200:
            raise OSError(f"{host} returned {response.status}.")
        data = response.read(1_000_001)
        if not data or len(data)>1_000_000:
            raise OSError("Metadata response missing or too large.")
        doc = json.loads(data)
        if not isinstance(doc,dict) or "error" in doc:
            raise OSError("Archive could not provide a complete record.")
        return doc
    except (HTTPException,json.JSONDecodeError,UnicodeDecodeError) as exc:
        raise OSError("Unreadable archive response.") from exc
    finally:
        conn.close()
