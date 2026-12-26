# Combine audit counts without averaging percentages

Compute a pooled rate from disjoint samples while preserving the numerator, denominator and spread of the original sources.

[Telegraph miner #6714](https://devnode.telegraphprotocol.com/api/miners/6714) serves `RESEARCH_SYNTHESIS_GENERAL`. The [registered manifest](miner.yaml) selects `brief` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:18:48 UTC. To inspect both requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "question": "Pool disjoint samples for first-pass yield:\n[West audit] 39/40\n[Central audit] 8/10\n[North audit] 55/60"
}
```

The miner returned HTTP 200 in 0.501 seconds.

```json
{
  "answer": "first-pass yield. Pooling the disjoint samples gives 102/110 (92.73%). The spread is 17.50 percentage points. By source: West audit 39/40 (97.50%), North audit 55/60 (91.67%), Central audit 8/10 (80.00%).",
  "source_count": 3,
  "sources": [
    "West audit",
    "North audit",
    "Central audit"
  ],
  "brief": "Pooling the disjoint samples gives 102/110 (92.73%)."
}
```

The audits report 39/40, 8/10 and 55/60. Adding the counts gives 102/110, or 92.73%. The second request returns 78/100. The recorded comparison without a disjointness statement reports the separate rates instead of pooling them.

## Reproduce the result

Use Python 3.11 or later with its standard library. This example runs entirely offline. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/research-synthesis
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.470 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/research-synthesis` and repeat the two calls.

## Evidence and limits

The top rate in the first sample is 97.50% and the bottom is 80%, a gap of 17.50 percentage points. Give every source a unique name and pool only disjoint samples. Duplicate labels trigger a refusal.

The registration was active and routable on December 26 with zero validator questions graded. Both direct examples returned HTTP 200 in 0.501 and 0.447 seconds. Both empty requests returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

The examples use fictional audit records included in the request. Only the supplied numbers enter the calculation.

The [solver](RESEARCH_SYNTHESIS_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `079947ac0bf9e7d667c18e6be22b478ffbbb6ced5003ed9746d10582e87cf8e4`
