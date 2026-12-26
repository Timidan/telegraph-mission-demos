# Check a public law PDF against its published edition

Compare a supplied SHA-256 digest with the exact PDF edition hosted by the US Government Publishing Office.

[Telegraph miner #6707](https://devnode.telegraphprotocol.com/api/miners/6707) serves `DOCUMENT_AUTHENTICITY_GENERAL`. The [registered manifest](miner.yaml) selects `authentic` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:18:46 UTC. To inspect both requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "document": "Public Law 118-1, SHA-256 20c67109bfa94283742f0bb5b410128b18b59187f056e4b413177bf8296ffb29"
}
```

The miner returned HTTP 200 in 1.052 seconds.

```json
{
  "document": "Public Law 118-1",
  "authentic": true,
  "verdict": "Likely authentic",
  "evidence": [
    "https://www.govinfo.gov/content/pkg/PLAW-118publ1/pdf/PLAW-118publ1.pdf",
    "SHA-256 20c67109bfa94283742f0bb5b410128b18b59187f056e4b413177bf8296ffb29",
    "The supplied checksum matches the exact GPO PDF, without a separate signature check."
  ]
}
```

Download [Public Law 118-1](https://www.govinfo.gov/content/pkg/PLAW-118publ1/pdf/PLAW-118publ1.pdf) and run `sha256sum PLAW-118publ1.pdf`. The digest matches the first request. The second check repeats this for [Public Law 117-58](https://www.govinfo.gov/content/pkg/PLAW-117publ58/pdf/PLAW-117publ58.pdf).

## Reproduce the result

Use Python 3.11 or later with its standard library and outbound HTTPS access. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/document-authenticity
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.468 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. An upstream failure can return HTTP 503. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/document-authenticity` and repeat the two calls.

## Evidence and limits

The two December 26 matches cover different laws. An earlier check included a match and a deliberately mismatched digest for Public Law 118-50. A mismatch yields HTTP 422 because a different rendering alone cannot establish forgery. The check concerns byte identity only. It does not verify a digital signature.

The registration was active and routable on December 26 with zero validator questions graded. Both direct examples returned HTTP 200 in 1.052 and 4.880 seconds. Both empty requests returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

[GovInfo](https://www.govinfo.gov/) supplies the PDFs. Only the law identifier and checksum are sent. The miner accepts a complete PDF up to 12 MiB and returns its evidence URL.

The [solver](DOCUMENT_AUTHENTICITY_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `4ee3418e9b8e0c141e24be56897571b5ad122aa49c3dcd685cb2982f5c530231`
