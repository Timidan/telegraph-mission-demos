"""Indicative USD/EUR spot with a consistency check against the reciprocal quote."""
from rates_sources import read

EXAMPLE={'currency':'EUR'}


def _quote(base,quote):
    record=read('eur',base+'-'+quote+'/spot')
    data=record.get('data') if isinstance(record,dict) else None
    if not data or data.get('base')!=base or data.get('currency')!=quote:
        raise ValueError('Wrong currency pair in the public spot record.')
    price=float(data.get('amount') or 0)
    if not 0.0001<=price<=100000:
        raise ValueError('Invalid quotation.')
    return price


def solve(currency):
    if currency.strip().upper()!='EUR':
        raise ValueError('Use EUR for this USD/EUR spot reference.')
    direct=_quote('USD','EUR')
    inverse=_quote('EUR','USD')
    if abs(direct*inverse-1)>0.0005:
        raise ValueError('Reciprocal price mismatch greater than five basis points.')
    return {'rate':round(direct,6)}
