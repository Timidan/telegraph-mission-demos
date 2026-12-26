# Find the midpoint of the USD/CAD order book

Read how many Canadian dollars one US dollar is worth at the midpoint between the best bid and the best ask.

[Telegraph miner #6704](https://devnode.telegraphprotocol.com/api/miners/6704) handles `FX_NOW_CAD`. The [registered manifest](miner.yaml) maps the answer to `rate`.

## Follow a recorded request

Send `currency` as `CAD`. The miner checks that the bid and ask sides are sorted, both top levels have positive size and neither is older than five minutes. It rejects crossed prices and spreads above 0.3% of the bid.

This example ran against the hosted endpoint on December 26, 2026 at 03:15:55 UTC. The [complete recording](demo.json) includes the request, response, timings and error case. You can inspect it offline with `python3 -m json.tool demo.json`.

```json
{"currency": "CAD"}
```

The miner returned HTTP 200 in 0.615 seconds. Here is the response.

```json
{
  "rate": 1.43643
}
```

The midpoint was 1.43643 CAD per USD. It is the arithmetic mean of the two best prices, rounded to six decimal places. An order can fill at a different price depending on side and size.

Sending an empty object returned HTTP 422 in 0.601 seconds.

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
url=http://127.0.0.1:8702/fx-now-cad
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

To compare with the registered service, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/fx-now-cad` and repeat the two requests. Live results change with the source data. HTTP 503 indicates an upstream service problem. Stop the local server with Ctrl+C.

## Quality and cost

The December 26 registration snapshot showed approved status. The miner answered 1 of 1 validator question and passed 1 of 1 graded checks. Across seven direct checks on December 22 and 26, all seven examples returned HTTP 200 and all seven empty requests returned HTTP 422. Example latency ranged from 0.615 to 2.799 seconds, with a median of 1.096 seconds.

The registered minimum is 0.01 test USDC. The direct HTTP calls above bypass Telegraph billing. They measure endpoint behavior and latency only.

## Sources and reuse

[Kraken’s public order book](https://docs.kraken.com/api/docs/rest-api/get-order-book/) supplies both sides of the USD/CAD market. A thin or inactive market can leave the miner without a fresh two-sided quote.

The [solver](FX_NOW_CAD.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `627d6711797a1ae9b7ece11e6e9766595f2e400f7c80ddd327c2eb1c9251df46`
