# Measure shipment delay risk from comparable trips

Count completed trips that took longer than the time remaining on a new shipment at the same checkpoint.

[Telegraph miner #6709](https://devnode.telegraphprotocol.com/api/miners/6709) serves `SHIPMENT_DELAY_RISK_GENERAL`. The [registered manifest](miner.yaml) selects `risk_level` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:18:47 UTC. To inspect both requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "shipment": "Parcel RX17 has 4 hours left. The last five shipments on this lane and service took 2, 3, 4, 5 and 6 hours from the same depot to delivery."
}
```

The miner returned HTTP 200 in 0.477 seconds.

```json
{
  "risk_level": "moderate",
  "delay_probability": 0.4,
  "factors": [
    "same lane as supplied",
    "same service as supplied",
    "depot"
  ],
  "comparable_count": 5,
  "late_count": 2,
  "summary": "2 of 5 comparable checkpoint durations exceeded the 4.000-hour checkpoint budget. This empirical late fraction uses the supplied history and risk bands starting at 0%, 25%, 50% and 75%.",
  "reference": "RX17",
  "basis": "Supplied remaining budget and completed durations from the same checkpoint"
}
```

With four hours left, only the five-hour and six-hour trips exceed the budget. Two of five gives 40%, in the moderate band. In the second example all five fit within six hours, so the observed late fraction is zero.

## Reproduce the result

Use Python 3.11 or later with its standard library. This example runs entirely offline. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/shipment-delay-risk
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.448 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/shipment-delay-risk` and repeat the two calls.

## Evidence and limits

Exactly meeting the budget counts as on time. This empirical fraction depends on the supplied lane, service and checkpoint. A small sample can miss rare delays. Zero observed delays cannot guarantee arrival.

The registration was active and routable on December 26 with zero validator questions graded. Both direct examples returned HTTP 200 in 0.477 and 0.432 seconds. Both empty requests returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

The examples use fictional shipment histories. The request supplies the remaining time and comparison durations. No third-party shipment data is retrieved.

The [solver](SHIPMENT_DELAY_RISK_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `edbe34ce94a3686c711b371c0204b3c119bb6dc05e927233337d3b5d54736aef`
