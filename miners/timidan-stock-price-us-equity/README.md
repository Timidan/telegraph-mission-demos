# Check a US equity’s regular-session price

Look up a ticker and return the latest qualifying USD regular-session price together with a check that the listing is a US equity.

[Telegraph miner #6554](https://devnode.telegraphprotocol.com/api/miners/6554) handles `STOCK_PRICE_US_EQUITY`. The [registered manifest](miner.yaml) maps the answer to `price_usd`.

## Follow a recorded request

Send `ticker` as one to five letters, optionally followed by a class A or B suffix. The miner checks the symbol, instrument type, exchange, currency, time zone and session timestamps before accepting the quote.

This example ran against the hosted endpoint on December 26, 2026 at 03:15:57 UTC. The [complete recording](demo.json) includes the request, response, timings and error case. You can inspect it offline with `python3 -m json.tool demo.json`.

```json
{"ticker": "MSFT"}
```

The miner returned HTTP 200 in 0.671 seconds. Here is the response.

```json
{
  "price_usd": 466.63
}
```

The recorded MSFT quote was $466.63 per share. The response carries a single USD value. Compare it with the regular-session column when a market display also shows extended-hours quotes.

Sending an empty object returned HTTP 422 in 0.436 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

## Run a fresh lookup

Use Python 3.11 or later with its standard library and outbound HTTPS access. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

From a second terminal in the same directory, run the [example](example.json) and then the missing-field check.

```sh
url=http://127.0.0.1:8702/stock-price-us-equity
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

To compare with the registered service, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/stock-price-us-equity` and repeat the two requests. Live results change with the source data. HTTP 503 indicates an upstream service problem. Stop the local server with Ctrl+C.

## Quality and cost

The December 26 registration snapshot showed approved status. The miner answered 1 of 1 validator question and passed 1 of 1 graded checks. Across seven direct checks on December 22 and 26, all seven examples returned HTTP 200 and all seven empty requests returned HTTP 422. Example latency ranged from 0.671 to 4.047 seconds, with a median of 1.992 seconds.

The registered minimum is 0.01 test USDC. The direct HTTP calls above bypass Telegraph billing. They measure endpoint behavior and latency only.

## Sources and reuse

[Yahoo Finance](https://finance.yahoo.com/quote/MSFT/) supplies chart metadata. Quotes can be delayed. During a closure, the miner can return a recent regular-session observation up to four days old. Availability depends on the provider and the listing.

The [solver](STOCK_PRICE_US_EQUITY.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `e44cf76316054ef38198eeefac1eee7325f292156771816f4a98f4d918d5676c`
