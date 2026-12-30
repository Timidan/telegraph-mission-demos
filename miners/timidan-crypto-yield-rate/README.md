# Aave supply APY in basis points

Compare reported USDC and USDT supply APYs for Aave v3 on Ethereum and identify the underlying pools.

Use the project slug, public token symbol and chain. The service reads the public pool list and matches locally. It can reuse the list for two minutes.

## Try two examples

Use a terminal with curl. Direct read-only HTTPS is free. No wallet or key is required. A routed request through Telegraph on Sepolia has a registered minimum of 0.01 test USDC.

```sh
url=https://sanctions.eval.timidan.xyz/s2p2/miners/crypto-yield-rate
curl -sS -i -H 'Content-Type: application/json' --data '{"project":"aave-v3","symbol":"USDC","chain":"Ethereum"}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{"project":"aave-v3","symbol":"USDT","chain":"Ethereum"}' "$url"
```

The first and third calls should return HTTP 200. The empty request between them should return HTTP 422. Read pool_id and underlying_token. Divide supply_apy by 100 for percent APY. On December 30, 2026 the checks returned 345.332 and 312.257 basis points. Rates change.

## Verify the result

[DefiLlama pool feed](https://yields.llama.fi/pools). Match the returned pool_id with the feed’s pool field. Check underlyingTokens and the apy percentage. The service provides no pool observation timestamp.

The service requires one matching single-asset pool, rejects flagged outliers and requires positive liquidity. It multiplies the reported percent APY by 100, preserving fractional basis points.

The DefiLlama pool IDs, underlying contracts, project, symbol and chain matched both single-asset pools. The USDC percentage of 3.45332 converted to 345.332 basis points and USDT at 3.12257 converted to 312.257 basis points.

## Recover from an error

For HTTP 422, check the request fields. Restore the project, symbol and chain. If a market is ambiguous, include its exact provider market label in parentheses after the project slug. For HTTP 503, wait and retry. Leave the result unknown until the request succeeds.

[Telegraph miner #6647](https://devnode.telegraphprotocol.com/api/miners/6647) · [Registered manifest](https://sanctions.eval.timidan.xyz/s2p2/manifests/timidan-crypto-yield-rate-v6.yaml) · [Intent](https://devnode.telegraphprotocol.com/engine/v1/intents/CRYPTO_YIELD_RATE_GENERAL)
