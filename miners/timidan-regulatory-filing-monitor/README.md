# Locate SEC filings by form and reporting period

Find the filing record behind a quarterly or annual disclosure. The result includes the report date, filing date, accession number and document index.

[Telegraph miner #6507](https://devnode.telegraphprotocol.com/api/miners/6507) serves `REGULATORY_FILING_MONITOR_GENERAL`. The [registered manifest](miner.yaml) selects `filing_count` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:18:31 UTC. To inspect both requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "entity": "BAC 10-Q",
  "period": "Q1 FY 2025"
}
```

The miner returned HTTP 200 in 3.785 seconds.

```json
{
  "entity": "BANK OF AMERICA CORP /DE/",
  "filing_count": 1,
  "filings": [
    "2025-04-30 | Form 10-Q | report 2025-03-31 | accepted 2025-04-30T20:47:51.000Z | 0000070858-25-000200"
  ],
  "urls": [
    "https://www.sec.gov/Archives/edgar/data/70858/000007085825000200/0000070858-25-000200-index.htm"
  ]
}
```

For Bank of America, the March 31 quarter produced one [10-Q filed April 30](https://www.sec.gov/Archives/edgar/data/70858/000007085825000200/0000070858-25-000200-index.htm). Compare the dates. A calendar-year search for Tesla’s 2025 filings returns the [10-K filed January 30](https://www.sec.gov/Archives/edgar/data/1318605/000162828025003063/0001628280-25-003063-index.htm) for the preceding December year-end.

## Reproduce the result

Use Python 3.11 or later with its standard library and outbound HTTPS access. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/regulatory-filing-monitor
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.443 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) includes a separate earlier example for comparison. An upstream failure can return HTTP 503. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/regulatory-filing-monitor` and repeat the two calls.

## Evidence and limits

Separate Bank of America and Adobe checks matched the accession, quarter end and filing date. A conflicting exchange qualifier caused a refusal. Include a form and distinguish a fiscal period from a calendar filing window.

The registration was active and routable on December 26 with zero validator questions graded. Both direct examples returned HTTP 200 in 3.785 and 0.790 seconds. Both empty requests returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

The miner reads [SEC EDGAR](https://www.sec.gov/edgar/sec-api-documentation) submissions and archives. Observe the [SEC fair access policy](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data).

The [solver](REGULATORY_FILING_MONITOR_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `28f2dd6cfab0be25415ee56b63f0f8c6f8049e1d61ddabcd58586019a9cb1512`
