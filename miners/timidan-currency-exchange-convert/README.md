# Convert a receipt using daily reference rates

Record an expense in the destination currency using a single dated reference table for both sides of the conversion.

[Telegraph miner #6550](https://devnode.telegraphprotocol.com/api/miners/6550) handles `CURRENCY_EXCHANGE_CONVERT`. The [registered manifest](miner.yaml) maps the answer to `converted_amount`.

## Follow a recorded request

Set `from_currency` and `to_currency` to three-letter codes. Supply a positive numeric `amount` or omit it to convert one unit. The miner multiplies the amount by the destination rate and divides by the source rate. It rejects tables more than five days old and results outside 0.01 to 100,000,000.

This example ran against the hosted endpoint on December 26, 2026 at 03:15:53 UTC. The [complete recording](demo.json) includes the request, response, timings and error case. You can inspect it offline with `python3 -m json.tool demo.json`.

```json
{"from_currency": "USD", "to_currency": "EUR", "amount": 100}
```

The miner returned HTTP 200 in 0.613 seconds. Here is the response.

```json
{
  "converted_amount": 93.50163628
}
```

The sample converts 100 USD to 93.50163628 EUR. The number and decimal-string versions gave the same result. Use the unrounded result for subsequent calculations and apply the reporting currency’s rounding policy separately.

Sending an empty object returned HTTP 422 in 0.494 seconds.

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
url=http://127.0.0.1:8702/currency-exchange-convert
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

To compare with the registered service, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/currency-exchange-convert` and repeat the two requests. Live results change with the source data. HTTP 503 indicates an upstream service problem. Stop the local server with Ctrl+C.

## Quality and cost

The December 26 registration snapshot showed approved status. The miner answered 1 of 1 validator question and passed 1 of 1 graded checks. Across seven direct checks on December 22 and 26, all seven examples returned HTTP 200 and all seven empty requests returned HTTP 422. Example latency ranged from 0.965 to 3.968 seconds, with a median of 1.833 seconds.

The registered minimum is 0.01 test USDC. The direct HTTP calls above bypass Telegraph billing. They measure endpoint behavior and latency only.

## Sources and reuse

The [European Central Bank](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html) supplies daily reference rates. When a currency is missing, [Frankfurter](https://frankfurter.dev/) must cover the pair on one date. These references exclude transfer fees and intraday market changes.

The [solver](CURRENCY_EXCHANGE_CONVERT.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `b052274527bc8bb19f1d9ecca5b2ca8df1b6ebd9c6f681e4321646032b05ed6b`
