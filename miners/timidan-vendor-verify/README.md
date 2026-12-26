# Vendor name and VAT verification

Match a vendor’s legal name to its VAT registration and distinguish a naming discrepancy from an invalid number.

[Telegraph miner #6710](https://devnode.telegraphprotocol.com/api/miners/6710) serves `VENDOR_VERIFY_GENERAL`. The [registered manifest](miner.yaml) selects `valid` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:31:06 UTC. To inspect the requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "vendor": "Google Ireland Limited",
  "vat_number": "IE6388047V"
}
```

The miner returned HTTP 200 in 0.812 seconds.

```json
{
  "vendor": "Google Ireland Limited",
  "vat_number": "IE6388047V",
  "valid": true,
  "registered_name": "GOOGLE IRELAND LIMITED",
  "as_of": "2026-12-26T03:31:07.496Z",
  "basis": "VIES confirmed the VAT number and returned the same legal name.",
  "source": "https://ec.europa.eu/taxation_customs/vies/rest-api/ms/IE/vat/6388047V"
}
```

The miner matched Google Ireland Limited in Ireland and SA DPU PROXIMUS in Belgium. Apple’s Irish record matched the registered LTD spelling. A fictional name attached to Google’s number returned HTTP 422.

## Reproduce the result

Use Python 3.11 or later with its standard library and outbound HTTPS access. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/vendor-verify
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.479 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. An upstream failure can return HTTP 503. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/vendor-verify` and repeat the two calls.

## Evidence and limits

Three exact legal names matched direct VIES lookups across two countries. Expanding LTD to Limited for the Apple record triggered a refusal. A name mismatch alone cannot establish that a VAT number is invalid.

The registration was active and routable on December 26 with zero validator questions graded. The first two examples here returned HTTP 200 in 0.812 and 2.863 seconds. The empty request returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

The [European Commission’s VIES service](https://ec.europa.eu/taxation_customs/vies/) supplies the VAT status and name where available. Use the source links under each match. The examples use public corporate numbers. Check a fresh record for the transaction date. The miner sends the country and VAT number to VIES and compares the name locally.

The [solver](VENDOR_VERIFY_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `eef36305963c2fcee6cf6ff15b09db3d34563a7111eb13f07f4ec8b0bc559c24`
