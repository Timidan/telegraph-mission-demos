# Telegraph validation lookup

Ask how a registered miner performed and see separate counts for questions answered and graded decisions passed.

[Telegraph miner #6510](https://devnode.telegraphprotocol.com/api/miners/6510) serves `TELEGRAPH_KNOWLEDGE_GENERAL`. The [registered manifest](miner.yaml) selects `knowledge_topic` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:30:57 UTC. To inspect the requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "question": "How many questions did miner 6500 pass?"
}
```

The miner returned HTTP 200 in 1.372 seconds.

```json
{
  "answer": "Miner 6500 is active. It answered 5 of 5 questions and passed 4 of 5 graded questions.",
  "brief": "Miner 6500 answered 5 of 5 and passed 4 of 5 graded questions.",
  "knowledge_topic": "telegraph",
  "sources": [
    "https://devnode.telegraphprotocol.com/api/miners/6500/validation"
  ]
}
```

Miner 6500 answered five questions and passed four of five graded checks. Miner 6549 answered three and passed two of three. Both results matched the corresponding public node records.

## Reproduce the result

Use Python 3.11 or later with its standard library and outbound HTTPS access. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/telegraph-knowledge
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.479 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. An upstream failure can return HTTP 503. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/telegraph-knowledge` and repeat the two calls.

## Evidence and limits

An ambiguous question combining the two registrations returned HTTP 422. The scored field identifies the topic. Read answer and sources for the counts. The node updates those totals as it processes new checks.

The registration was active and routable on December 26 with zero validator questions graded. The first two examples here returned HTTP 200 in 1.372 and 1.385 seconds. The empty request returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

Compare the [public validation record for 6500](https://devnode.telegraphprotocol.com/api/miners/6500/validation) with [6549](https://devnode.telegraphprotocol.com/api/miners/6549/validation). Only aggregate counts appear in these examples. The software also answers selected protocol questions using documented references. For current status, follow the node link in the response.

The [solver](TELEGRAPH_KNOWLEDGE_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `6126acec015b2e9fe29f4d792228884d450800222a9d9c76c6dca0eb7ada7c2c`
