# Look up a recent USD trade on Coinbase Exchange

Given a base symbol such as ETH, this miner finds the latest recorded trade on its direct USD pair.

[Telegraph miner #6549](https://devnode.telegraphprotocol.com/api/miners/6549) handles `CRYPTO_PRICE_USD`. The [registered manifest](miner.yaml) maps the answer to `price_usd`.

## Follow a recorded request

Enter the base symbol in `symbol`. The miner requests the ticker for that exact product, checks for a trade ID, verifies that the trade is within the five-minute freshness window and validates its USD price.

This example ran against the hosted endpoint on December 26, 2026 at 03:15:53 UTC. The [complete recording](demo.json) includes the request, response, timings and error case. You can inspect it offline with `python3 -m json.tool demo.json`.

```json
{"symbol": "ETH"}
```

The miner returned HTTP 200 in 1.067 seconds. Here is the response.

```json
{
  "price_usd": 1566.97
}
```

The ETH-USD trade was $1,566.97 per ETH. A second request can return a different price after another trade. An asset without a direct USD market has no conversion path here.

Sending an empty object returned HTTP 422 in 0.476 seconds.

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
url=http://127.0.0.1:8702/crypto-price-usd
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

To compare with the registered service, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/crypto-price-usd` and repeat the two requests. Live results change with the source data. HTTP 503 indicates an upstream service problem. Stop the local server with Ctrl+C.

## Quality and cost

The December 26 registration snapshot showed approved status. The miner answered 3 of 3 validator questions and passed 2 of 3 graded checks. Across seven direct checks on December 22 and 26, all seven examples returned HTTP 200 and all seven empty requests returned HTTP 422. Example latency ranged from 1.067 to 3.760 seconds, with a median of 1.827 seconds.

The registered minimum is 0.01 test USDC. The direct HTTP calls above bypass Telegraph billing. They measure endpoint behavior and latency only.

## Sources and reuse

[Coinbase Exchange](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-ticker) supplies the ticker. This is one exchange’s last trade. Bids, offers and prices at other venues can differ.

The [solver](CRYPTO_PRICE_USD.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `b20d6a5aab5490184be17532cf3db9efee1063106b1ce20f8868ab23e4288c30`
