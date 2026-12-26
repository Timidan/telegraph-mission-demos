# Find the papers behind a clinical question

Which studies looked at appointment reminders? A clinic can start with one query and get article titles, links and a count of matching records.

[Telegraph miner #6500](https://devnode.telegraphprotocol.com/api/miners/6500) handles `ACADEMIC_SEARCH_GENERAL`. The [registered manifest](miner.yaml) maps the answer to `brief`.

## Follow a recorded request

Ask for one to ten papers in `query`. Include a publication window or study design to narrow the search. The miner filters Europe PMC for PubMed journal articles with DOIs, excludes indexed retractions and ranks candidates by title coverage.

This example ran against the hosted endpoint on December 26, 2026 at 03:15:53 UTC. The [complete recording](demo.json) includes the request, response, timings and error case. You can inspect it offline with `python3 -m json.tool demo.json`.

```json
{"query": "Find 3 papers on hospital appointment reminders published since 2021"}
```

The miner returned HTTP 200 in 1.352 seconds. The following excerpt shows the scored field.

```json
{
  "brief": "Europe PMC found 51 articles on hospital appointment reminders."
}
```

The search found 51 matching records. It returned the requested three papers. Pair each item in `paper_titles` with the DOI at the same index in `dois`. The [first paper](https://doi.org/10.1080/08998280.2025.2563478) concerns appointment attendance among diabetes patients. The total counts publications, which can include multiple reports of one study.

Sending an empty object returned HTTP 422 in 0.456 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

## Run a fresh lookup

Use Python 3.11 or later with its standard library and outbound HTTPS access. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

From a second terminal in the same directory, run the [example](example.json) and then the missing-field check.

```sh
url=http://127.0.0.1:8702/academic-search
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

To compare with the registered service, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/academic-search` and repeat the two requests. Live results change with the source data. HTTP 503 indicates an upstream service problem. Stop the local server with Ctrl+C.

## Quality and cost

The December 26 registration snapshot showed approved status. The miner answered 5 of 5 validator questions and passed 4 of 5 graded checks. Across seven direct checks on December 22 and 26, all seven examples returned HTTP 200 and all seven empty requests returned HTTP 422. Example latency ranged from 1.352 to 5.001 seconds, with a median of 2.536 seconds.

The registered minimum is 0.01 test USDC. The direct HTTP calls above bypass Telegraph billing. They measure endpoint behavior and latency only.

## Sources and reuse

[Europe PMC](https://europepmc.org/RestfulWebService) supplies publication metadata. Use public search terms. The returned titles and links support literature review. Consult the papers for findings and any reuse conditions. [EMBL-EBI terms](https://www.ebi.ac.uk/about/terms-of-use/)

The [solver](ACADEMIC_SEARCH_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `fc2aad35c442564796a0066d7c8b5da9d971c41191e3d094a2a019628cf5b09a`
