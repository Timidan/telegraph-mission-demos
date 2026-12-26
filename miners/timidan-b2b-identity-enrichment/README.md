# Check a company’s reported headcount

Resolve a company name or domain and keep the date and underlying source next to its employee count.

[Telegraph miner #6501](https://devnode.telegraphprotocol.com/api/miners/6501) serves `B2B_IDENTITY_ENRICHMENT_GENERAL`. The [registered manifest](miner.yaml) selects `employee_count` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:18:28 UTC. To inspect both requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "company": "Salesforce"
}
```

The miner returned HTTP 200 in 3.752 seconds.

```json
{
  "company": "Salesforce",
  "employee_count": 83334,
  "industry": "intelligent agent, email marketing, software as a service, enterprise software, automation, cloud computing, analytics, customer relationship management, software industry",
  "employee_count_as_of": "2026-01-31",
  "source": "https://www.sec.gov/Archives/edgar/data/1108524/000110852426000060/crm-20260131.htm",
  "identity_source": "https://www.wikidata.org/wiki/Q941127",
  "domain": "salesforce.com",
  "headquarters": "Salesforce Tower, San Francisco"
}
```

The [Salesforce annual report](https://www.sec.gov/Archives/edgar/data/1108524/000110852426000060/crm-20260131.htm) reports 83,334 employees as of January 31, 2026. Follow `source` for the figure and `identity_source` for the company match. For Microsoft the miner returned 223,000 with year-level precision.

## Reproduce the result

Use Python 3.11 or later with its standard library and outbound HTTPS access. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/b2b-identity-enrichment
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.448 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. An upstream failure can return HTTP 503. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/b2b-identity-enrichment` and repeat the two calls.

## Evidence and limits

Three checks against company filings matched Salesforce, Docusign and Snowflake. A conflicting exchange and ticker triggered a refusal. A headcount can lag organizational changes. The second example identifies a Wikipedia revision as its source.

The registration was active and routable on December 26 with zero validator questions graded. Both direct examples returned HTTP 200 in 3.752 and 6.833 seconds. Both empty requests returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

The miner uses [SEC filings](https://www.sec.gov/edgar/search/), [Wikidata under CC0](https://www.wikidata.org/wiki/Wikidata:Licensing) and dated [Wikipedia revisions](https://en.wikipedia.org/w/index.php?oldid=1392726581) from Wikipedia contributors. Follow the revision history for attribution and reuse terms.

The [solver](B2B_IDENTITY_ENRICHMENT_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `f4d1a4d1d5582e2c09e6725484ad1396ad24b3ee953206cf692415c5e4f101ca`
