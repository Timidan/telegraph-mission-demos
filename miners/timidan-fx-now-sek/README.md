# Read a checked USD/SEK spot rate

Estimate the Swedish krona value of a US-dollar amount using a direct quote and a separate check of its inverse.

[Telegraph miner #6705](https://devnode.telegraphprotocol.com/api/miners/6705) handles `FX_NOW_SEK`. The [registered manifest](miner.yaml) maps the answer to `rate`.

## Follow a recorded request

Send `currency` as `SEK`. The miner verifies both USD/SEK and SEK/USD pair labels, checks the amounts and requires the product of the rates to fall between 0.9995 and 1.0005.

This example ran against the hosted endpoint on December 26, 2026 at 03:15:56 UTC. The [complete recording](demo.json) includes the request, response, timings and error case. You can inspect it offline with `python3 -m json.tool demo.json`.

```json
{"currency": "SEK"}
```

The miner returned HTTP 200 in 1.074 seconds. Here is the response.

```json
{
  "rate": 10.490555
}
```

The recorded value was 10.490555 SEK per USD. The output uses the USD-to-SEK direction rounded to six decimal places. Requests made during a fast price change can fail the reciprocal check.

Sending an empty object returned HTTP 422 in 0.452 seconds.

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
url=http://127.0.0.1:8702/fx-now-sek
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

To compare with the registered service, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/fx-now-sek` and repeat the two requests. Live results change with the source data. HTTP 503 indicates an upstream service problem. Stop the local server with Ctrl+C.

## Quality and cost

The December 26 registration snapshot showed approved status. The miner answered 1 of 1 validator question and passed 1 of 1 graded checks. Across seven direct checks on December 22 and 26, all seven examples returned HTTP 200 and all seven empty requests returned HTTP 422. Example latency ranged from 1.074 to 4.045 seconds, with a median of 2.787 seconds.

The registered minimum is 0.01 test USDC. The direct HTTP calls above bypass Telegraph billing. They measure endpoint behavior and latency only.

## Sources and reuse

[Coinbase spot prices](https://docs.cdp.coinbase.com/coinbase-business/track-apis/prices) provide both quotes. The miner checks response age and uses the direct indicative rate. Spreads and transfer fees will affect an actual exchange.

The [solver](FX_NOW_SEK.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `014ff5c82a86e99553ffab7193f5ff507b82a55aea6f4b3b9fe1f13bd80f08e5`

The EUR and SEK registrations use the same reciprocal quote method for separate currency pairs.
