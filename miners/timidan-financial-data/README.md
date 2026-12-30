# Bitcoin and Ether market caps

Look up reported market capitalization in US dollars and the observation time for Bitcoin or Ether.

Enter only public asset names. The service sends the resolved asset identifier to CoinPaprika. No account or portfolio data is needed.

## Try two examples

Use a terminal with curl. Direct read-only HTTPS is free. No wallet or key is required. A routed request through Telegraph on Sepolia has a registered minimum of 0.01 test USDC.

```sh
url=https://sanctions.eval.timidan.xyz/s2p2/miners/financial-data
curl -sS -i -H 'Content-Type: application/json' --data '{"asset":"Bitcoin"}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{"asset":"Ethereum"}' "$url"
```

The first and third calls should return HTTP 200. The empty request between them should return HTTP 422. Check asset and as_of before reading market_cap_usd. The separate volume_24h_usd field measures trading activity. Values and times change.

## Verify the result

CoinPaprika’s [Bitcoin record](https://api.coinpaprika.com/v1/tickers/btc-bitcoin) and [Ethereum record](https://api.coinpaprika.com/v1/tickers/eth-ethereum). Compare last_updated with as_of and quotes.USD.market_cap with market_cap_usd.

The service resolves the supported asset name to its CoinPaprika ID, checks the returned ID and reads market_cap from the USD quote. It rejects observations older than one hour.

On December 30, 2026 CoinPaprika matched both observed values and times. Bitcoin was $981,009,905,135 at 21:57:05 UTC and Ethereum was $191,771,207,373 at 21:58:05 UTC. The two observations were a minute apart.

## Recover from an error

For HTTP 422, check the request fields. Restore the asset field with the exact supported name. If the source record is stale, retry after the next update. For HTTP 503, wait and retry. Leave the result unknown until the request succeeds.

[Telegraph miner #6650](https://devnode.telegraphprotocol.com/api/miners/6650) · [Registered manifest](https://sanctions.eval.timidan.xyz/s2p2/manifests/timidan-financial-data-v4.yaml) · [Intent](https://devnode.telegraphprotocol.com/engine/v1/intents/FINANCIAL_DATA_GENERAL)
