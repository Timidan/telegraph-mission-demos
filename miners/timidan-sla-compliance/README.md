# Measure uptime across overlapping incidents

Check a monthly or rolling uptime target after merging overlapping incidents and removing explicitly excluded periods.

[Telegraph miner #6674](https://devnode.telegraphprotocol.com/api/miners/6674) serves `SLA_COMPLIANCE_GENERAL`. The [registered manifest](miner.yaml) selects `uptime_pct` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:18:42 UTC. To inspect both requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "service": "Checkout API, SLA 99.95%",
  "period": "2026-11 UTC; down 2026-11-03T09:00Z to 2026-11-03T09:18Z; down 2026-11-03T09:12Z to 2026-11-03T09:30Z; exclude 2026-11-03T09:10Z to 2026-11-03T09:15Z"
}
```

The miner returned HTTP 200 in 0.453 seconds.

```json
{
  "service": "Checkout API",
  "period": "2026-11 UTC",
  "uptime_pct": 99.942123,
  "sla_target_pct": 99.95,
  "compliant": false
}
```

Two outages cover 30 distinct minutes in November. Five excluded minutes leave 25 minutes of downtime out of 43,195 eligible minutes. Computing `100 × (1 − 25 / 43195)` gives 99.942123%, below 99.95%. Two minutes down in the second example give 99.861111% over 24 hours.

## Reproduce the result

Use Python 3.11 or later with its standard library. This example runs entirely offline. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/sla-compliance
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.448 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) includes a separate earlier example for comparison. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/sla-compliance` and repeat the two calls.

## Evidence and limits

The result can be checked directly against the timeline. The earlier six-minute example met a 99.5% target. Use time-based targets and identify all excluded periods. Missing outages cannot be inferred.

The registration was active and routable on December 26 with zero validator questions graded. Both direct examples returned HTTP 200 in 0.453 and 0.626 seconds. Both empty requests returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

The measurements use fictional service records. The miner needs the service target and observation period in the request.

The [solver](SLA_COMPLIANCE_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `b5441d28c251c9dffb8d6c6c34915973cd1890c8837adefd8c2fc9d3ed74b31a`
