# Receipt and payment reconciliation

Check that a dated itemized receipt adds up and matches the captured payment for the same order. [Telegraph miner #7031](https://devnode.telegraphprotocol.com/api/miners/7031) returns `verified` for this check.

## Run the check

Open a terminal with curl. These read-only HTTPS requests are free and need no wallet. Use fictional records only. Omit customer and card details. The registered minimum for a request routed through Telegraph on Sepolia is 0.01 test USDC.

```sh
url=https://sanctions.eval.timidan.xyz/s2p2/miners/commerce-purchase-verify
curl -sS -i -H 'Content-Type: application/json' --data '{"order_id":"R-1042","merchant":"Lime Books; receipt R-1042 2026-12-17 confirmed USD 36.20; items: 2 x 12.50 + 1 x 8.00; tax 3.20; payment R-1042 captured USD 36.20"}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{"order_id":"R-1042","merchant":"Lime Books; receipt R-1042 2026-12-17 confirmed USD 36.20; items: 2 x 12.50 + 1 x 8.00; tax 3.20; payment R-1042 captured USD 30.20"}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{"order_id":"EX-51","merchant":"Paper Birch; receipt EX-51 2026-12-15 confirmed USD 20.40; items: 2 x 7.50 + 1 x 4.00; tax 1.40; payment EX-51 captured USD 20.40"}' "$url"
```

Expect 200, 422, 200. Read verified, amount and currency. The second request deliberately understates the payment by USD 6.00. The last request supplies a consistent new receipt. On HTTP 503, retry later.

## Check the records

For R-1042, two items at $12.50 plus $8.00 and $3.20 tax total $36.20. A payment for $30.20 conflicts with that receipt. Check the order ID, currency and captured amount in the original records before retrying. For EX-51, two items at $7.50 plus $4.00 and $1.40 tax total $20.40. The service compares supplied records locally. It cannot prove a bank transfer settled or place an order.

[Registered manifest](https://sanctions.eval.timidan.xyz/s2p2/manifests/timidan-commerce-purchase-verify-v2.yaml) · [Intent](https://devnode.telegraphprotocol.com/engine/v1/intents/COMMERCE_PURCHASE_VERIFY_GENERAL)
