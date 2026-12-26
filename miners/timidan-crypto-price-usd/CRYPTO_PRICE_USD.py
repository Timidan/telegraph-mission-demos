"""Most recent trade on a direct Coinbase Exchange USD spot pair."""
import re
from market_public import get, number, timestamp

EXAMPLE={'symbol':'ETH'}


def solve(symbol):
    key=symbol.strip().upper()
    if not re.fullmatch(r'[A-Z0-9]{2,15}',key) or key=='USD':
        raise ValueError('Supply one Coinbase base symbol for a direct USD pair.')
    trade=get('trade','/products/'+key+'-USD/ticker')
    if not isinstance(trade,dict) or not trade.get('trade_id'):
        raise ValueError('No observed trade for that pair.')
    timestamp(trade.get('time'),300)
    return {'price_usd':number(trade.get('price'),0.000001,10000000)}
