"""Bounded direct HTTPS reads and strict JSON objects."""
from datetime import datetime,timezone
from email.utils import parsedate_to_datetime
from urllib.request import HTTPRedirectHandler,Request,build_opener
import json


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None


def fetch(url,live=False):
    headers={"Accept":"application/json","User-Agent":"PublicQuoteChecks/1.0"}
    if live:
        headers["Cache-Control"]="no-cache"
    if url.startswith("https://aggregator-api.kyberswap.com/"):
        headers["x-client-id"]="PublicQuoteChecks"
    with build_opener(NoRedirects()).open(Request(url,headers=headers),timeout=7) as response:
        data=response.read(524289)
        if live:
            sent=parsedate_to_datetime(response.headers.get("Date",""))
            if not -15<=(datetime.now(timezone.utc)-sent).total_seconds()<=90:
                raise ValueError("Price response is stale.")
    if len(data)>524288:
        raise ValueError("Provider response exceeds the size limit.")
    return json.loads(data)
