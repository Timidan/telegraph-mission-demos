"""Small read-only JSON transport for the six fixed market-data origins."""
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from gzip import GzipFile
from http.client import HTTPSConnection, HTTPException
from io import BytesIO
import json
import math
from time import time

# Host, largest accepted decoded body, maximum response age in seconds.
FEEDS={
    'tvl':('api.llama.fi',1_000_000,7200),
    'yield':('yields.llama.fi',20_000_000,7200),
    'trade':('api.exchange.coinbase.com',24_000,300),
    'equity':('query1.finance.yahoo.com',150_000,1800),
    'capital':('api.coinpaprika.com',64_000,3600),
    'reserves':('api.dexscreener.com',240_000,900),
}


def get(feed,path):
    host,limit,ttl=FEEDS[feed]
    conn=HTTPSConnection(host,timeout=10)
    try:
        conn.request('GET',path,headers={'User-Agent':'TelegraphLab/1.0','Accept':'application/json',
                                        'Accept-Encoding':'gzip'})
        response=conn.getresponse()
        if response.status in (400,404):
            raise LookupError
        if response.status!=200 or not response.getheader('Content-Type','').lower().startswith('application/json'):
            raise OSError('Public data source unavailable')
        date=parsedate_to_datetime(response.getheader('Date',''))
        age=int(response.getheader('Age','0'))
        if not date.tzinfo or not -120<=time()-date.timestamp()<=ttl or not 0<=age<=ttl:
            raise OSError('Stale or undated data response')
        data=response.read(limit+1)
        if len(data)>limit:
            raise OSError('Source response exceeds size budget')
        if response.getheader('Content-Encoding')=='gzip':
            with GzipFile(fileobj=BytesIO(data)) as stream:
                data=stream.read(limit+1)
        if len(data)>limit:
            raise OSError('Decoded response exceeds size budget')
        return json.loads(data)
    except LookupError as err:
        raise ValueError('No matching observation at this source.') from err
    except (HTTPException,EOFError,ValueError,TypeError) as err:
        raise OSError('Cannot read the public data response') from err
    finally:
        conn.close()


def number(value,low,high):
    if value is None or isinstance(value,bool) or not isinstance(value,(str,int,float)):
        raise ValueError('Missing numeric observation.')
    result=float(value)
    if not math.isfinite(result) or not low<=result<=high:
        raise ValueError('Numeric observation outside the supported range.')
    return result


def timestamp(value,age):
    if not isinstance(value,str):
        raise ValueError('Missing observation time.')
    stamp=datetime.fromisoformat(value.replace('Z','+00:00'))
    if not stamp.tzinfo or not -60<=time()-stamp.timestamp()<=age:
        raise ValueError('The published observation time is outside the freshness window.')
    return stamp.astimezone(timezone.utc).isoformat(timespec='seconds')
