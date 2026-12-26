"""Fixed-origin GETs for public rates and official settlement reports."""
from datetime import datetime
from email.utils import parsedate_to_datetime
from http.client import HTTPSConnection, HTTPException
import json
import time
from zoneinfo import ZoneInfo

SOURCES={
 'grid':('oasis.caiso.com','/oasisapi/SingleZip','*/*'),
 'mortgage':('www.freddiemac.com','/pmms','text/html'),
 'prime':('www.federalreserve.gov','/releases/h15/','text/html'),
 'cad':('api.kraken.com','/0/public/Depth?pair=USDCAD&count=3','application/json'),
 'sek':('forex-data-feed.swissquote.com','/public-quotes/bboquotes/instrument/USD/SEK','application/json'),
 'eur':('api.coinbase.com','/v2/prices/','application/json'),
}


def read(source,query='',*,timeout=12):
    host,path,mime=SOURCES[source]
    conn=HTTPSConnection(host,timeout=timeout)
    try:
        conn.request('GET',path+query,headers={'User-Agent':'TelegraphLab/1.0','Accept':mime})
        res=conn.getresponse()
        if res.status!=200:
            raise OSError(f'Reference provider unavailable (HTTP {res.status})')
        blob=res.read(1_000_001)
        if not blob or len(blob)>1_000_000:
            raise OSError('Invalid response length')
        if source=='grid':
            return blob
        if not res.getheader('Content-Type','').lower().startswith(mime):
            raise OSError('Invalid reference format')
        if mime=='text/html':
            return blob.decode('utf-8-sig')
        stamp=parsedate_to_datetime(res.getheader('Date',''))
        if not stamp.tzinfo or not -45<=time.time()-stamp.timestamp()<=120 or int(res.getheader('Age','0'))>120:
            raise OSError('Stale response from FX provider')
        return json.loads(blob)
    except (ValueError,HTTPException,TypeError) as exc:
        raise OSError('Could not read the reference') from exc
    finally:
        conn.close()


def current_fx(stamp):
    """Allow a Friday close during the standard weekend FX closure only."""
    ny=ZoneInfo('America/New_York')
    now=datetime.now(ny)
    if not isinstance(stamp,(int,float)) or not 0<stamp<=now.timestamp()+30:
        return False
    if now.timestamp()-stamp<=300:
        return True
    closed=(now.weekday()==4 and now.hour>=17) or now.weekday()==5 or (now.weekday()==6 and now.hour<17)
    if not closed:
        return False
    quote=datetime.fromtimestamp(stamp,ny)
    return (quote.weekday()==4 and (now.date()-quote.date()).days<=2
            and 16*60+55<=quote.hour*60+quote.minute<=17*60+5)
