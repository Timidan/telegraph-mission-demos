# Check the euro value of one US dollar

Compare the USD/EUR spot reference with the reciprocal EUR/USD quote before using it in a currency display.

[Telegraph miner #6703](https://devnode.telegraphprotocol.com/api/miners/6703) handles `FX_NOW_EUR`. The [registered manifest](miner.yaml) maps the answer to `rate`.

## Follow a recorded request

Send `currency` as `EUR`. The miner checks the currencies named in both responses and rejects the pair when the product of the two quotes differs from one by more than five basis points.

This example ran against the hosted endpoint on December 26, 2026 at 03:15:55 UTC. The [complete recording](demo.json) includes the request, response, timings and error case. You can inspect it offline with `python3 -m json.tool demo.json`.

```json
{"currency": "EUR"}
```

The miner returned HTTP 200 in 1.019 seconds. Here is the response.

```json
{
  "rate": 0.933605
}
```

The example returned 0.933605 EUR per USD. Multiply a dollar amount by the returned rate to estimate its value in euros. The reciprocal check catches inconsistent pair directions.

Sending an empty object returned HTTP 422 in 0.468 seconds.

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
url=http://127.0.0.1:8702/fx-now-eur
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

To compare with the registered service, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/fx-now-eur` and repeat the two requests. Live results change with the source data. HTTP 503 indicates an upstream service problem. Stop the local server with Ctrl+C.

## Quality and cost

The December 26 registration snapshot showed approved status. The miner answered 1 of 1 validator question and passed 1 of 1 graded checks. Across seven direct checks on December 22 and 26, all seven examples returned HTTP 200 and all seven empty requests returned HTTP 422. Example latency ranged from 1.019 to 3.902 seconds, with a median of 2.127 seconds.

The registered minimum is 0.01 test USDC. The direct HTTP calls above bypass Telegraph billing. They measure endpoint behavior and latency only.

## Sources and reuse

[Coinbase spot prices](https://docs.cdp.coinbase.com/coinbase-business/track-apis/prices) supply both directions. The miner checks HTTP response freshness. The rate is indicative and excludes conversion fees.

The [solver](FX_NOW_EUR.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `38aecfbc3bfd3c54576f5e630bd39160f412a3e54ec290f6309a1653cba90d6f`

The EUR and SEK registrations use the same reciprocal quote method for separate currency pairs.
