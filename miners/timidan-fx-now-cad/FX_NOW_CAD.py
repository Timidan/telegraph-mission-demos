"""USD/CAD from the first two-sided level of the actual Kraken fiat book."""
from time import time
from rates_sources import read

EXAMPLE={'currency':'CAD'}


def solve(currency):
    if currency.strip().upper()!='CAD':
        raise ValueError('Use CAD for this USD/CAD book.')
    book=read('cad')
    try:
        levels=book['result']['ZUSDZCAD']
        if book['error']:
            raise ValueError('Kraken reported a book error.')
        best=[]
        for side in ('bids','asks'):
            prices=[float(p) for p,_,_ in levels[side]]
            if not prices or prices!=sorted(prices,reverse=side=='bids'):
                raise ValueError('Invalid order book sequence.')
            price,size,stamp=levels[side][0]
            if not 0<float(size) or not -30<=time()-float(stamp)<=300:
                raise ValueError('Stale or empty top-of-book quote.')
            best.append(float(price))
    except (KeyError,TypeError,IndexError) as exc:
        raise ValueError('No two-sided USD/CAD market.') from exc
    bid,ask=best
    if not 0.0001<=bid<=ask<=100000 or ask>1.003*bid:
        raise ValueError('Crossed or wide USD/CAD market.')
    return {'rate':round((bid+ask)/2,6)}
