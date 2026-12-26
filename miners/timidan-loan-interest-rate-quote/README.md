# Check a published overnight benchmark

Identify a published interest-rate series by name and return the percentage, effective date and issuer attribution for the examples below.

[Telegraph miner #6652](https://devnode.telegraphprotocol.com/api/miners/6652) serves `LOAN_INTEREST_RATE_QUOTE_GENERAL`. The [registered manifest](miner.yaml) selects `rate_pct` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:18:39 UTC. To inspect both requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "rate": "Sterling Overnight Index Average (SONIA)"
}
```

The miner returned HTTP 200 in 0.853 seconds.

```json
{
  "rate_pct": 3.9848,
  "series": "IUDSOIA",
  "as_of": "2026-12-22",
  "source": "Bank of England statistical database. SONIA and/or SONIA Compounded Index data licensed under the Open Government Licence v3.0 and copyright the Governor and Company of the Bank of England. The trade marks “Bank of England” and “SONIA” are registered trade marks of the Bank of England."
}
```

The December 26 lookup returned SONIA at 3.9848% for December 22. The second request returned a Bank of Canada overnight target of 2.75% for December 23. Compare the publication dates before using the values together.

## Reproduce the result

Use Python 3.11 or later with its standard library and outbound HTTPS access. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/loan-interest-rate-quote
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.451 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. An upstream failure can return HTTP 503. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/loan-interest-rate-quote` and repeat the two calls.

## Evidence and limits

The benchmark extension matched 13 of 16 fresh comparisons and declined all eight unsupported controls. The UK and Canadian checks used separately parsed issuer tables. Values can be delayed and omit borrower-specific costs. The Canadian benchmark bond yield is excluded.

The registration was active and routable on December 26 with zero validator questions graded. Both direct examples returned HTTP 200 in 0.853 and 1.508 seconds. Both empty requests returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

[Bank of England statistical database](https://www.bankofengland.co.uk/boeapps/database/). SONIA and/or SONIA Compounded Index data licensed under the Open Government Licence v3.0 and copyright the Governor and Company of the Bank of England. The trade marks “Bank of England” and “SONIA” are registered trade marks of the Bank of England. [Bank of Canada policy rate](https://www.bankofcanada.ca/valet/observations/V39079/json?recent=8) available free from the issuer under its [terms](https://www.bankofcanada.ca/terms/).

The [solver](LOAN_INTEREST_RATE_QUOTE_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `eaf84ede8468f4386ec2a88783f3d46edad531c792c2fb1cf66bc4f619ca5efa`
