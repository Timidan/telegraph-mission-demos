# Count business days in a delivery promise

Translate a quoted delivery date range into business days using the carrier’s dispatch date, working week and exclusions.

[Telegraph miner #6649](https://devnode.telegraphprotocol.com/api/miners/6649) serves `DELIVERY_WINDOW_VERIFY_GENERAL`. The [registered manifest](miner.yaml) selects `transit_days_max` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:18:36 UTC. To inspect both requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "carrier": "Orchid Express",
  "route": "Ikeja to Ibadan; dispatched 2026-12-18; estimated delivery 2026-12-21 to 2026-12-23; Mon-Fri; holidays 2026-12-22"
}
```

The miner returned HTTP 200 in 0.424 seconds.

```json
{
  "carrier": "Orchid Express",
  "route": "Ikeja to Ibadan",
  "transit_days_min": 1,
  "transit_days_max": 2,
  "is_estimate": true
}
```

The carrier dispatches on Friday, December 18. Monday is day one, Tuesday is excluded, and Wednesday is day two. The second example skips November 26 and the weekend, again giving one to two business days. Both are estimates. The earlier Ottawa–Halifax example carries an explicit three-to-five-day guarantee.

## Reproduce the result

Use Python 3.11 or later with its standard library. This example runs entirely offline. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/delivery-window-verify
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 1.456 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) includes a separate earlier example for comparison. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/delivery-window-verify` and repeat the two calls.

## Evidence and limits

To verify the calculation, start after the dispatch day and cross out holidays and nonworking days before counting. The result applies only to the stated lane and calendar. It cannot predict unreported delays.

The registration was active and routable on December 26 with zero validator questions graded. Both direct examples returned HTTP 200 in 0.424 and 0.480 seconds. Both empty requests returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

The examples use fictional quotes supplied with the request. No carrier account or calendar service is needed.

The [solver](DELIVERY_WINDOW_VERIFY_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `6dc4aec954bd8e016c5bdcaa4b5fb0f2c8b767d35f138ba314eb862da596bed3`
