# Reconcile an invoice with posted payments

Compare an invoice amount with postings for the same reference and currency. The signed difference helps a reviewer distinguish an underpayment from an overpayment.

[Telegraph miner #6504](https://devnode.telegraphprotocol.com/api/miners/6504) serves `INVOICE_LEDGER_RECONCILE_GENERAL`. The [registered manifest](miner.yaml) selects `reconciled` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:18:28 UTC. To inspect both requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "invoice": "INV-3064 USD 843.19",
  "ledger": "invoice,currency,amount,status\nINV-3064,USD,843.18,posted"
}
```

The miner returned HTTP 200 in 0.448 seconds.

```json
{
  "reconciled": false,
  "discrepancy": 0.01,
  "explanation": "INV-3064 USD 843.19 compared with 1 posting net 843.18. invoice minus ledger 0.01."
}
```

Invoice INV-3064 shows USD 843.19. The ledger records USD 843.18. The missing cent makes `reconciled` false. In the second example, two postings of USD 65 and USD 103 settle the USD 168 invoice exactly.

## Reproduce the result

Use Python 3.11 or later with its standard library. This example runs entirely offline. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/invoice-ledger-reconcile
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.419 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/invoice-ledger-reconcile` and repeat the two calls.

## Evidence and limits

An earlier development replay matched all 26 invoice cases. A posting with an unclear status or reference triggers a refusal. The supplied data must identify which invoice, currency and posted amounts belong together.

The registration was active and routable on December 26 with zero validator questions graded. Both direct examples returned HTTP 200 in 0.448 and 0.443 seconds. Both empty requests returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

The examples use fictional invoices and ledger entries. All calculations use the records in the request. No account access is needed.

The [solver](INVOICE_LEDGER_RECONCILE_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `f02932a68170a2f48b076cc000e77d0b399db63b0383b5304452716c942538d9`
