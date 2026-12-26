"""Indicative USD/SEK spot, checked against the reverse currency pair."""
from rates_sources import read

EXAMPLE = {'currency': 'SEK'}


def _spot(base, target):
    # The existing "eur" source is Coinbase's pair-independent /v2/prices/ path.
    # read() validates content type, HTTP Date and cache Age before returning.
    record = read('eur', f'{base}-{target}/spot')
    pair = record.get('data') if isinstance(record, dict) else None
    if not isinstance(pair, dict) or pair.get('base') != base or pair.get('currency') != target:
        raise ValueError('Unexpected Coinbase currency pair.')
    amount = pair.get('amount')
    if not isinstance(amount, str) or not 0.0001 <= float(amount) <= 100000:
        raise ValueError('Invalid spot quote.')
    return float(amount)


def solve(currency):
    if not isinstance(currency, str) or currency.strip().upper() != 'SEK':
        raise ValueError('Use SEK for this USD/SEK spot reference.')
    direct = _spot('USD', 'SEK')
    reciprocal = _spot('SEK', 'USD')
    if abs(direct * reciprocal - 1) > 0.0005:
        raise ValueError('The reciprocal quotes disagree by more than five basis points.')
    return {'rate': round(direct, 6)}
