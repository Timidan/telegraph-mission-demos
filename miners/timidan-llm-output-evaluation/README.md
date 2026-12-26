# Citation accuracy for model answers

Grade an answer against labeled evidence and show which facts were attached to the wrong source.

[Telegraph miner #6505](https://devnode.telegraphprotocol.com/api/miners/6505) serves `LLM_OUTPUT_EVALUATION_GENERAL`. The [registered manifest](miner.yaml) selects `rating` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:30:57 UTC. To inspect the requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "task": "State the number of deliveries for each depot and cite its source. [1] East Depot completed 125 deliveries. [2] West Depot completed 78 deliveries.",
  "output": "East Depot completed 125 deliveries [1]. West Depot completed 78 deliveries [2]."
}
```

The miner returned HTTP 200 in 0.444 seconds.

```json
{
  "rating": "Excellent",
  "score": 10.0,
  "strengths": [
    "[1] supports “East Depot completed 125 deliveries”.",
    "[2] supports “West Depot completed 78 deliveries”."
  ],
  "errors": []
}
```

The answer credited 125 deliveries to East Depot and 78 to West Depot with the right references, scoring 10/10. Swapping the two citations scored 0/10 even though both numbers stayed correct.

## Reproduce the result

Use Python 3.11 or later with its standard library. This example runs entirely offline. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/llm-output-evaluation
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.423 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) includes both the swapped citations and the incorrect quantity. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/llm-output-evaluation` and repeat the two calls.

## Evidence and limits

Changing only the East count from 125 to 126 scored 5/10. The two equally weighted claims make this result easy to check by hand. Each label should introduce a single, explicit fact.

The registration was active and routable on December 26 with zero validator questions graded. The first two examples here returned HTTP 200 in 0.444 and 0.437 seconds. The empty request returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

The two fictional depot records are included in the request. The deterministic grader checks explicit statements and limited text normalization. It accepts supplied evidence and does not retrieve or authenticate the underlying documents.

The [solver](LLM_OUTPUT_EVALUATION_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `494eebb7d27e912b1fe4d9118af102bea51edac703c7e254fc246bce0e5c2971`
