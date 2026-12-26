# Resolve a company’s legal entity status

Match a legal name or Legal Entity Identifier with a jurisdiction and return the registered name, LEI and entity status.

[Telegraph miner #6548](https://devnode.telegraphprotocol.com/api/miners/6548) serves `CORPORATE_REGISTRY_LOOKUP_GENERAL`. The [registered manifest](miner.yaml) selects `active` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:18:34 UTC. To inspect both requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "company": "BG Energy Capital PLC",
  "jurisdiction": "United Kingdom"
}
```

The miner returned HTTP 200 in 0.695 seconds.

```json
{
  "legal_name": "BG ENERGY CAPITAL PLC",
  "registration_id": "S2M8QDKEE05NZN8JD460",
  "active": true,
  "jurisdiction": "GB",
  "registered_address": "SHELL CENTRE, LONDON, GB-LND, SE1 7NA, GB"
}
```

Look up [BG Energy Capital PLC](https://api.gleif.org/api/v1/lei-records/S2M8QDKEE05NZN8JD460) and compare its identifier and GB jurisdiction with the record. The second request checks [Apple Inc.](https://api.gleif.org/api/v1/lei-records/HWUPKR0MPOU8FGXBT394) by LEI. The earlier example in the recording also shows an inactive entity.

## Reproduce the result

Use Python 3.11 or later with its standard library and outbound HTTPS access. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/corporate-registry-lookup
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.436 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. An upstream failure can return HTTP 503. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/corporate-registry-lookup` and repeat the two calls.

## Evidence and limits

Four separate registry checks matched the expected identities, including an inactive fund. A contradictory jurisdiction triggers a refusal. Entity status concerns the legal entity, separate from the renewal status of its LEI.

The registration was active and routable on December 26 with zero validator questions graded. Both direct examples returned HTTP 200 in 0.695 and 1.438 seconds. Both empty requests returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

The [GLEIF API](https://www.gleif.org/en/lei-data/gleif-api) provides LEI records. The output does not establish a company’s solvency, authorization to trade or beneficial ownership.

The [solver](CORPORATE_REGISTRY_LOOKUP_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `5892bfbc9b170b0fc320328d4dfcf41c6c2e1a16032e916a2a799475405c5034`
