# Circle USDC reserve reports

Compare the reported US dollar value of USDC reserve assets on two October 2026 examination dates. [Telegraph miner #6713](https://devnode.telegraphprotocol.com/api/miners/6713) returns `attested_reserve` for this check.

## Run the check

Open a terminal with curl. These read-only HTTPS requests are free and need no wallet. Use public report dates only. Read the integer with full precision. The registered minimum for a request routed through Telegraph on Sepolia is 0.01 test USDC.

```sh
url=https://sanctions.eval.timidan.xyz/s2p2/miners/asset-reserve-attestation
curl -sS -i -H 'Content-Type: application/json' --data '{"asset":"USDC 2026-10-30"}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{"asset":"USDC 2026-10-23"}' "$url"
```

Expect 200, 422, 200. Divide attested_reserve by 1,000,000 for USD. October 30 gives $70,531,865,375. October 23 gives $71,629,188,599. On HTTP 503, retry later.

## Check the source

Open [Circle’s October examination report](https://6778953.fs1.hubspotusercontent-na1.net/hubfs/6778953/USDCAttestationReports/2026/2026%20USDC_Examination%20Report%20October%2026.pdf). Find the fair value of assets held in the USDC reserve. Match the report date and 23:59 UTC cutoff before comparing columns. The service uses stored historical values for these requests. Use integer arithmetic to preserve the microdollar units. For present reserves or a balance at a particular wallet, consult a current source.

[Registered manifest](https://sanctions.eval.timidan.xyz/s2p2/manifests/timidan-asset-reserve-attestation-v2.yaml) · [Intent](https://devnode.telegraphprotocol.com/engine/v1/intents/ASSET_RESERVE_ATTESTATION_GENERAL)
