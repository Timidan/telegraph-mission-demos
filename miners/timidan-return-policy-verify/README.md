# Standard US return windows

Check how opening an IKEA purchase changes the standard US return window, or look up Apple’s standard US retail period.

[Telegraph miner #6672](https://devnode.telegraphprotocol.com/api/miners/6672) serves `RETURN_POLICY_VERIFY_GENERAL`. The [registered manifest](miner.yaml) selects `return_window_days` for scoring.

Set `retailer` to `IKEA US (opened)`, `IKEA US (unopened)` or `Apple Store US`. Both `IKEA` and `IKEA US` default to new, unopened goods. If you do not know the item’s condition, check it before using the number of days. Read the returned conditions for proof of purchase and exceptions.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:31:02 UTC. To inspect the requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "retailer": "IKEA US (unopened)"
}
```

The miner returned HTTP 200 in 0.926 seconds.

```json
{
  "retailer": "IKEA US",
  "return_window_days": 365,
  "conditions": [
    "New and unopened items.",
    "Proof of purchase required. Separate mattress and excluded-item rules apply."
  ],
  "verified": true,
  "sources": [
    "https://www.ikea.com/us/en/customer-service/returns-claims/"
  ],
  "checked_at": "2026-12-26T03:31:03+00:00"
}
```

The two IKEA requests returned 365 days for new unopened goods and 180 for opened goods. Apple’s standard US window was 14 days from receipt.

## Reproduce the result

Use Python 3.11 or later with its standard library and outbound HTTPS access. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/return-policy-verify
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.466 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. An upstream failure can return HTTP 503. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/return-policy-verify` and repeat the two calls.

## Evidence and limits

The miner declined a mattress-specific request. IKEA treats mattresses separately. Apple can extend the deadline for eligible holiday purchases. Check exclusions and receipt requirements before setting a reminder.

The registration was active and routable on December 26 with zero validator questions graded. The first two examples here returned HTTP 200 in 0.926 and 0.795 seconds. The empty request returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

Compare each answer against [IKEA US returns](https://www.ikea.com/us/en/customer-service/returns-claims/) and [Apple US returns](https://www.apple.com/us/shop/help/returns_refund). The solver extracts standard periods from the merchants’ public policy pages. Seasonal extensions and special categories need separate review.

The [solver](RETURN_POLICY_VERIFY_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `4576a8e33c0d63121791753d2a0c6245f4d8e91af9db70dfb5374fbf56331510`
