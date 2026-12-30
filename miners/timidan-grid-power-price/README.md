# CAISO hourly power prices

Look up the day-ahead price for a California trading hub and settlement hour in US dollars per megawatt-hour. [Telegraph miner #6698](https://devnode.telegraphprotocol.com/api/miners/6698) returns `lmp_usd_per_mwh` for this check.

## Run the check

Open a terminal with curl. These read-only HTTPS requests are free and need no wallet. Use public CAISO node identifiers and whole hours with explicit UTC offsets. The registered minimum for a request routed through Telegraph on Sepolia is 0.01 test USDC.

```sh
url=https://sanctions.eval.timidan.xyz/s2p2/miners/grid-power-price
curl -sS -i -H 'Content-Type: application/json' --data '{"node_or_zone":"TH_NP15_GEN-APND","interval_start":"2026-12-17T12:00:00Z"}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{"node_or_zone":"TH_SP15_GEN-APND","interval_start":"2026-12-17T17:00:00Z"}' "$url"
```

Expect 200, 422, 200. Read lmp_usd_per_mwh. On December 17, 2026 the NP15 price at 12:00 UTC was 48.9779 and the SP15 price at 17:00 UTC was 16.96567. On HTTP 503, retry later.

## Check the source

In [CAISO OASIS](https://oasis.caiso.com/), select day-ahead locational marginal prices for December 17, 2026. Match NODE, MARKET_RUN_ID DAM, LMP_TYPE LMP and INTERVALSTARTTIME_GMT before reading the price. The examples are 04:00 and 09:00 Pacific standard time. The service reads archived hourly reports and can request a public node and hour from OASIS outside the archive. A different market or a missing offset changes the question.

[Registered manifest](https://sanctions.eval.timidan.xyz/s2p2/manifests/timidan-grid-power-price-v3.yaml) · [Intent](https://devnode.telegraphprotocol.com/engine/v1/intents/GRID_POWER_PRICE_GENERAL)
