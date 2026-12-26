# Grade a structured result against a source table

Check a submitted JSON answer against an explicit rubric and the row that meets a stated selection rule.

[Telegraph miner #6509](https://devnode.telegraphprotocol.com/api/miners/6509) serves `TASK_EXECUTION_QUALITY_GENERAL`. The [registered manifest](miner.yaml) selects `verdict` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:18:31 UTC. To inspect both requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "task": "Return arrivals and departures from the row with the highest demand as JSON. Award 5 points per correct numeric field.\nsite,arrivals,departures,demand\nA,19,25,8\nB,33,16,10\nC,20,17,4",
  "result": "{\"departures\":16,\"arrivals\":33}"
}
```

The miner returned HTTP 200 in 0.653 seconds.

```json
{
  "verdict": "satisfies",
  "reason": "10/10 points earned for demand = 10.",
  "score": 10.0
}
```

Site B has the highest demand, 10. Its 33 arrivals and 16 departures earn five points apiece. The second request changes the table. The matching result now has three arrivals and five departures. The earlier partial-credit example earns five points for one correct field.

## Reproduce the result

Use Python 3.11 or later with its standard library. This example runs entirely offline. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/task-execution-quality
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.428 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/task-execution-quality` and repeat the two calls.

## Evidence and limits

The table grader matched 12 explicit tasks and six separate follow-ups. Twelve ambiguous or unsupported examples were declined. If the maximum is tied, supply a tie-break rule before asking for a single record.

The registration was active and routable on December 26 with zero validator questions graded. Both direct examples returned HTTP 200 in 0.653 and 0.424 seconds. Both empty requests returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

The examples contain fictional operations data and an explicit grading rule. Only supplied values are scored. This is a deterministic check for supported tasks.

The [solver](TASK_EXECUTION_QUALITY_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `21b4d011eac58263381bf239accaf3f39f8dfdae91f1acf5b66b73711c94167e`
