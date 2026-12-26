# UK government news search

Search UK government press releases for a business topic. Read up to three dated headlines and follow each finding to the issuing government page.

[Telegraph miner #7191](https://sepolia.etherscan.io/tx/0x22b1ba8908d3bdef7777d623e1e74422c352feb926eeb914a967e27faffe39d3) serves `NEWS_SEARCH_GENERAL`. The [manifest](miner.yaml) selects `brief` for scoring.

## Follow the recorded example

The hosted request started on December 26, 2026 at 03:52:46 UTC. To inspect the [full recording](demo.json) offline, run `python3 -m json.tool demo.json`.

```json
{
  "query": "energy"
}
```

The hosted miner returned HTTP 200 in 0.594 seconds. The recorded result includes these fields.

```json
{
  "brief": "Energy leads government’s drive to reindustrialise Britain.",
  "sources": [
    "https://www.gov.uk/government/news/energy-leads-governments-drive-to-reindustrialise-britain",
    "https://www.gov.uk/government/news/fosse-green-energy-development-consent-decision-announced",
    "https://www.gov.uk/government/news/energy-reforms-to-restore-public-control-to-bring-down-bills"
  ],
  "result_count": 3,
  "answer": "UK government press releases, newest first (UTC)\n2026-12-22 — Energy leads government’s drive to reindustrialise Britain\n2026-12-22 — Fosse Green Energy development consent decision announced\n2026-12-18 — Energy reforms to restore public control to bring down bills"
}
```

The energy query returned three announcements dated December 18–22. A second search found three NHS releases. The farming query matched a term in an official summary, which appears alongside its headline. The second request took 0.591 seconds.

## Reproduce the result

Use Python 3.11 or later with its standard library. A live lookup needs outbound HTTPS to GOV.UK. Start the loopback service in this directory.

```sh
python3 -B serve.py 8702
```

From a second terminal in this directory, send the [example](example.json) and then an empty request.

```sh
url=http://127.0.0.1:8702/news-search
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

Compare the dated answer, result_count and sources with demo.json. New releases can change the live result. The empty request returned HTTP 422 in 0.440 seconds.

```json
{
  "error": "Supply the documented, nonempty string parameters."
}
```

To repeat the direct hosted checks, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/news-search` and repeat both calls. Stop the local server with Ctrl+C.

## Evidence and limits

The search considers up to 100 public GOV.UK press releases in the preceding 30 days. It matches every topic term across the headline and summary and counts distinct cited releases from this one publisher. A malformed topic returned HTTP 422. Supply a short public topic because the query goes to GOV.UK. An empty match returns HTTP 422 and an unavailable search service returns HTTP 503. The scope is UK government press releases. The December 26 checks found no matching release about European Central Bank interest rates.

The [Sepolia registration](https://sepolia.etherscan.io/tx/0x22b1ba8908d3bdef7777d623e1e74422c352feb926eeb914a967e27faffe39d3) was included at block 12413990. The registered service minimum is 0.01 test USDC per request. Direct HTTPS checks bypass Telegraph billing.

## Sources and reuse

[GOV.UK Search API](https://docs.publishing.service.gov.uk/repos/search-api/using-the-search-api.html). Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). The [energy announcement](https://www.gov.uk/government/news/energy-leads-governments-drive-to-reindustrialise-britain) and the [NHS search result](https://www.gov.uk/government/news/sussex-review-sets-out-terms-of-reference-for-investigation) illustrate headline and summary matches.

The [solver](NEWS_SEARCH_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

[Hosted manifest](https://sanctions.eval.timidan.xyz/s2p2/manifests/timidan-news-search.yaml) · SHA-256 `c5beb1a2d802a3268749a9b28b633d503453f178288016bf07074658cc6c924c`
