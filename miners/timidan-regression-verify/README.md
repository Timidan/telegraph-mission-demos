# Distinguish a new test failure from an existing one

Compare two completed runs of the same test suite and identify which failures are new.

[Telegraph miner #6654](https://devnode.telegraphprotocol.com/api/miners/6654) serves `REGRESSION_VERIFY_GENERAL`. The [registered manifest](miner.yaml) selects `regression_found` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:18:40 UTC. To inspect both requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "change": "Payments CI, same test suite. Before: 117 passed, 0 failed. After: 115 passed, 2 failed."
}
```

The miner returned HTTP 200 in 0.451 seconds.

```json
{
  "regression_found": true,
  "verdict": "fail",
  "failing_tests": [],
  "summary": "At least 2 previously passing tests now fail. Only aggregate counts for 117 tests were supplied."
}
```

All 117 tests passed before the change. Two now fail, which proves a regression without identifying the individual tests. In the second example `report.print` newly fails while `email.send` was already failing. Only the new failure belongs in `failing_tests`.

## Reproduce the result

Use Python 3.11 or later with its standard library. This example runs entirely offline. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/regression-verify
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.439 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/regression-verify` and repeat the two calls.

## Evidence and limits

The aggregate and named-test examples establish different facts. Identical failure counts alone cannot rule out a new failure replacing a fixed one. The earlier refusal in the recording demonstrates that ambiguity.

The registration was active and routable on December 26 with zero validator questions graded. Both direct examples returned HTTP 200 in 0.451 and 0.457 seconds. Both empty requests returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

The examples are fictional CI summaries. The miner reads supplied counts or status transitions and never executes the code under review.

The [solver](REGRESSION_VERIFY_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `eede126e0390af1c523c8cf441465f330a2abb1a47d15a95c6aa8ac67d9212e5`
