# Verify a purchase order against its register

Compare the requested order and supplier with the approved supplier and amount recorded by the purchasing team.

[Telegraph miner #6506](https://devnode.telegraphprotocol.com/api/miners/6506) serves `PURCHASE_ORDER_VERIFY_GENERAL`. The [registered manifest](miner.yaml) selects `verified` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:18:30 UTC. To inspect both requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "po_number": "PO-8253",
  "vendor": "Cobalt Reed | ERP register: PO-8253 | Cobalt Ridge | approved | USD 990.00"
}
```

The miner returned HTTP 200 in 0.540 seconds.

```json
{
  "po_number": "PO-8253",
  "vendor": "Cobalt Ridge",
  "status": "approved",
  "amount": 990.0,
  "verified": false
}
```

The requester names Cobalt Reed, but order PO-8253 lists Cobalt Ridge. Approval alone cannot establish that supplier match. The second example pairs PO-8112 with Linden Tools and the USD 850 register entry. It returns `verified` as true.

## Reproduce the result

Use Python 3.11 or later with its standard library. This example runs entirely offline. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/purchase-order-verify
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.428 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/purchase-order-verify` and repeat the two calls.

## Evidence and limits

The follow-up parser preserved 43 earlier HTTP responses, including rejected inputs. Use an explicit register heading and include the order ID, vendor, status and amount. A bare ID cannot substantiate an order.

The registration was active and routable on December 26 with zero validator questions graded. Both direct examples returned HTTP 200 in 0.540 and 0.447 seconds. Both empty requests returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

Both records are fictional. This checks consistency within the supplied evidence. The miner has no access to a purchasing system.

The [solver](PURCHASE_ORDER_VERIFY_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `bba48a13fcab7b84f81a6461b6869391112028c412e3a60a76d7d0d157584090`
