# Patch and CI report verification

Check whether every required job passed for the exact revision named in a release request.

[Telegraph miner #6668](https://devnode.telegraphprotocol.com/api/miners/6668) serves `CODE_PATCH_VERIFY_GENERAL`. The [registered manifest](miner.yaml) selects `passed` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:31:02 UTC. To inspect the requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "patch": "kites/invoices@92b231e333f1d3908eb31ee71d46239937559d6c; required: build, unit, audit; approved CI record: kites/invoices@92b231e333f1d3908eb31ee71d46239937559d6c, release #23, completed success; build=pass, unit=pass, audit=success"
}
```

The miner returned HTTP 200 in 0.447 seconds.

```json
{
  "conclusion": "success",
  "passed": true,
  "commit": "92b231e333f1d3908eb31ee71d46239937559d6c",
  "pipeline": "release #23"
}
```

All three required checks passed for the requested commit. Changing the audit result and the overall conclusion to failure returned false. A successful report from another commit returned HTTP 422.

## Reproduce the result

Use Python 3.11 or later with its standard library. This example runs entirely offline. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/code-patch-verify
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.461 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/code-patch-verify` and repeat the two calls.

## Evidence and limits

The examples hold the target revision constant and vary the result or the report’s commit. Matching a complete list of required checks verifies the reported decision for one revision. It does not compare two test runs.

The registration was active and routable on December 26 with zero validator questions graded. The first two examples here returned HTTP 200 in 0.447 and 0.448 seconds. The empty request returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

The repository name, commit identifiers and CI reports are fictional. The solver reads an explicit, approved CI record supplied by the caller. It neither runs the patch nor authenticates the report. Use a trusted build system to obtain the original report.

The [solver](CODE_PATCH_VERIFY_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `5dfe8e199fc44d057ddfe36a40008283a35705f9c8b4712662b0181ba9fc208d`
