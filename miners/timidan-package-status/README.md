# Distinguish a parcel pickup from a locker deposit

Order carrier scans by the actual event time and determine whether the recipient took delivery.

[Telegraph miner #7030](https://devnode.telegraphprotocol.com/api/miners/7030) serves `PACKAGE_STATUS_GENERAL`. The [registered manifest](miner.yaml) selects `delivered` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:20:08 UTC. To inspect both requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "tracking_number": "LP-34857",
  "carrier": "Linden Post. Tracking LP-34857\n2026-11-04T13:18Z | Picked up by recipient | Harbor Point\n2026-11-04T14:01+01:00 | Ready for pickup | Harbor Point"
}
```

The miner returned HTTP 200 in 0.444 seconds.

```json
{
  "carrier": "Linden Post",
  "tracking_number": "LP-34857",
  "status": "delivered",
  "delivered": true,
  "last_update": "2026-11-04T13:18:00+00:00",
  "basis": "Recipient handoff per supplied scans",
  "last_location": "Harbor Point"
}
```

At 14:01 with a +01:00 offset the parcel was ready for pickup. That is 13:01 UTC. The recipient picked it up at 13:18 UTC, 17 minutes later. The result is delivered even though the input lists the pickup first. The earlier pickup-point example is still awaiting collection.

## Reproduce the result

Use Python 3.11 or later with its standard library. This example runs entirely offline. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/package-status
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.452 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/package-status` and repeat the two calls.

## Evidence and limits

The parser matched 15 of 18 initial cases after revision and 12 of 12 in a separate comparison. It declined six ambiguous cases in that second comparison. A tracking reference alone cannot establish a handoff. Include the carrier scans and offsets.

The registration was active and routable on December 26 with zero validator questions graded. Both direct examples returned HTTP 200 in 0.444 and 0.474 seconds. Both empty requests returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

The carrier and scans in this example are fictional. The miner uses only the supplied records. It has no access to a carrier account.

The [solver](PACKAGE_STATUS_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `7f16e345a47b2c3bfd93e74dcc111ab1f970ba66d9b981c3c30cf7ebb49e4e6c`
