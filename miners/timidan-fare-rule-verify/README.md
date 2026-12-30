# Amtrak private room refunds

Check whether cancelling a private room returns money to the original payment method or leaves a travel voucher. [Telegraph miner #6670](https://devnode.telegraphprotocol.com/api/miners/6670) returns `refundable` for this check.

## Run the check

Open a terminal with curl. These read-only HTTPS requests are free and need no wallet. Use public fare rules only. Leave out passenger details and booking references. The registered minimum for a request routed through Telegraph on Sepolia is 0.01 test USDC.

```sh
url=https://sanctions.eval.timidan.xyz/s2p2/miners/fare-rule-verify
curl -sS -i -H 'Content-Type: application/json' --data '{"fare":"Amtrak private room, 10 days before departure"}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{"fare":"Amtrak private room, 15 days before departure"}' "$url"
```

Expect 200, 422, 200. Read refundable and rules together. Ten days before departure gives voucher credit, so refundable is false. At 15 days, some money returns to the card and the field is true. On HTTP 503, retry later.

## Check the source

For a reserved private room bought directly by card, assume voluntary cancellation before departure and more than 24 hours after purchase. Compare the [Amtrak private room rules](https://www.amtrak.com/refund-and-exchange-policy). In both examples 25% is forfeited. The remaining 75% takes a different form. The initial 24-hour refund window has separate rules. The miner applies stored terms checked December 19, 2026. Check the carrier for policy updates.

[Registered manifest](https://sanctions.eval.timidan.xyz/s2p2/manifests/timidan-fare-rule-verify-v2.yaml) · [Intent](https://devnode.telegraphprotocol.com/engine/v1/intents/FARE_RULE_VERIFY_GENERAL)
