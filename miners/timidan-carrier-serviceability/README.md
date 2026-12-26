# Postal service area check

Check whether a delivery service covers a postal district before offering a specific deadline at checkout.

[Telegraph miner #6667](https://devnode.telegraphprotocol.com/api/miners/6667) serves `CARRIER_SERVICEABILITY_GENERAL`. The [registered manifest](miner.yaml) selects `serviceable` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:31:00 UTC. To inspect the requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "carrier": "Royal Mail Special Delivery Guaranteed by 9am",
  "area": "AB10 1AB"
}
```

The miner returned HTTP 200 in 0.731 seconds.

```json
{
  "carrier": "Royal Mail Special Delivery Guaranteed by 9am",
  "area": "AB10 1AB",
  "serviceable": false,
  "services": [],
  "coverage_scope": "Royal Mail Special Delivery Guaranteed by 9am district coverage, subject to ordinary acceptance and posting cutoffs",
  "sources": [
    "https://www.royalmail.com/sending/uk/special-delivery-guaranteed-9am",
    "https://api.postcodes.io/postcodes/AB101AB"
  ],
  "service_rules_checked": "2026-12-19",
  "attribution": [
    "Contains Ordnance Survey data © Crown copyright and database right 2025.",
    "Contains Royal Mail data © Royal Mail copyright and database right 2025.",
    "Contains National Statistics data © Crown copyright and database right 2025.",
    "Contains NRS data © Crown copyright and database right 2025."
  ]
}
```

Royal Mail lists AB10 among the exceptions to its 9am guarantee. The miner returned false for AB10 1AB and true for EC1A 1BB. Both postcodes matched the public directory.

## Reproduce the result

Use Python 3.11 or later with its standard library and outbound HTTPS access. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/carrier-serviceability
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.431 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. An upstream failure can return HTTP 503. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/carrier-serviceability` and repeat the two calls.

## Evidence and limits

A postcode outside the supported district set returned HTTP 422. This is a district-level check using service rules reviewed on December 19, 2026. Individual addresses and posting cutoffs still need confirmation.

The registration was active and routable on December 26 with zero validator questions graded. The first two examples here returned HTTP 200 in 0.731 and 0.693 seconds. The empty request returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

Compare the district with [Royal Mail’s 9am exceptions](https://www.royalmail.com/sending/uk/special-delivery-guaranteed-9am) and confirm [AB10 1AB](https://api.postcodes.io/postcodes/AB101AB) or [EC1A 1BB](https://api.postcodes.io/postcodes/EC1A1BB). The recorded responses include Ordnance Survey, Royal Mail, National Statistics and NRS attribution. This example sends the postcode to Postcodes.io.

The [solver](CARRIER_SERVICEABILITY_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `a3281dc89e833ae1f90dbe5cf519e1354c4d9cb70bb69219a417444561f64020`
