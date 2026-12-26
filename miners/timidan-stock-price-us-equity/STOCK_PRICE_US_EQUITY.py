"""Latest regular-session quote of a USD equity on an allowlisted US exchange."""
import re
from time import time
from market_public import get, number

EXAMPLE={'ticker':'MSFT'}
EXCHANGES={'NMS','NGM','NCM','NYQ','ASE','PCX','BTS'}


def solve(ticker):
    key=ticker.strip().upper()
    if not re.fullmatch(r'[A-Z]{1,5}(?:[.-][AB])?',key):
        raise ValueError('Use a US equity ticker, optionally with a class A or B suffix.')
    key=key.replace('.','-')
    result=get('equity','/v8/finance/chart/'+key+'?interval=1d&range=5d')
    try:
        chart=result['chart']
        meta,=[row['meta'] for row in chart['result']]
        session=meta['currentTradingPeriod']['regular']
        start,end,quoted=[number(t,1,10**10) for t in (session['start'],session['end'],meta['regularMarketTime'])]
    except (KeyError,TypeError,ValueError) as exc:
        raise ValueError('No dated equity quote and session record available.') from exc
    if (chart.get('error') or meta.get('symbol')!=key or meta.get('instrumentType')!='EQUITY'
            or meta.get('currency')!='USD' or meta.get('exchangeName') not in EXCHANGES
            or meta.get('exchangeTimezoneName')!='America/New_York'):
        raise ValueError('The result is not the requested US-listed USD equity.')
    now=time()
    # Allow delayed market data. When closed, require a recent regular-session print.
    if not -60<=now-quoted<=4*86400 or not start<end:
        raise ValueError('No recent market observation.')
    if now>=start and not max(start,min(now,end)-1800)<=quoted<=end+120:
        raise ValueError('No recent quote for the reported trading session.')
    return {'price_usd':number(meta.get('regularMarketPrice'),0.01,1e6)}
