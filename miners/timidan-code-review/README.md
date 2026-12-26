# Catch two Python mistakes before merging

Check a short Python snippet for concrete correctness issues without running it.

[Telegraph miner #6712](https://devnode.telegraphprotocol.com/api/miners/6712) serves `CODE_REVIEW_GENERAL`. The [registered manifest](miner.yaml) selects `verdict` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:18:48 UTC. To inspect both requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "code": "def labels():\n    return {'active': 'Active', 'active': 'Archived'}"
}
```

The miner returned HTTP 200 in 0.475 seconds.

```json
{
  "verdict": "Request changes",
  "findings": [
    "Line 2: duplicate key 'active' overwrites the value from line 2."
  ],
  "summary": "Checked dictionary keys and fallbacks, mutable defaults and literal identity comparisons."
}
```

The example repeats the dictionary key `active`. The value `Archived` overwrites `Active` even though both entries are visible in the source. The second snippet uses a mutable list as a default argument, sharing state between calls.

## Reproduce the result

Use Python 3.11 or later with its standard library. This example runs entirely offline. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/code-review
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.480 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/code-review` and repeat the two calls.

## Evidence and limits

Each finding identifies a line and a specific behavior. A clean example returns a comment with no findings. This limited check covers dictionary keys and fallbacks, mutable defaults and literal identity comparisons.

The registration was active and routable on December 26 with zero validator questions graded. Both direct examples returned HTTP 200 in 0.475 and 0.445 seconds. Both empty requests returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

The miner uses Python’s standard syntax tree parser on supplied text. The examples are original, short snippets. Send only code you can share with the service.

The [solver](CODE_REVIEW_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `4ae443eae651d2492e3259da9781bcd151a00df2b0bec31faf8aef85588fd8ae`
