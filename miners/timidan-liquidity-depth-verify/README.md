# Compare two USDC/WETH pools by their reported reserves

Two Ethereum pools can trade the same tokens and hold very different amounts. [Telegraph miner #6700](https://devnode.telegraphprotocol.com/api/miners/6700) reads the total USD value reported for one exact pool. Use `liquidity_usd` to compare reserves. A trade of a particular size needs a separate quote.

## Try both pools

Run these read-only requests in a terminal with curl. They use public pool identifiers and bypass Telegraph billing. The direct endpoint needs no wallet or key. A request routed through Telegraph on Sepolia has a registered minimum of 0.01 test USDC.

```sh
url=https://sanctions.eval.timidan.xyz/s2p2/miners/liquidity-depth-verify
curl -sS -i -H 'Content-Type: application/json' --data '{"chain":"ethereum","pool":"0xb4e16d0168e52d35cacd2c6185b44281ec28c9dc"}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{"chain":"ethereum","pool":"WETH/USDC"}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{"chain":"eip155:1","pool":"https://dexscreener.com/ethereum/0x8ad599c3a0ff1de082011efddc58f1908eb6e6d8"}' "$url"
```

1. The first request uses the [v2 address](https://dexscreener.com/ethereum/0xb4e16d0168e52d35cacd2c6185b44281ec28c9dc). HTTP 200 returns a number in US dollars.
2. The ticker pair alone produces HTTP 422 because it identifies more than one pool.
3. The last request supplies a [v3 pool link](https://dexscreener.com/ethereum/0x8ad599c3a0ff1de082011efddc58f1908eb6e6d8) and Ethereum chain ID. Compare its `liquidity_usd` with the first result. Values change over time.

## Check the source

Use only public pool addresses or DEX Screener pair links. The service sends the chain and extracted address to DEX Screener. For the first pool, check the [source response](https://api.dexscreener.com/latest/dex/pairs/ethereum/0xb4e16d0168e52d35cacd2c6185b44281ec28c9dc). Match `chainId` and `pairAddress` before reading `liquidity.usd`. The response does not date the underlying reserve observation.

If the chain and link disagree, correct the chain or copy the matching pool address and retry. HTTP 503 means the source could not supply a usable response. Retry later and leave the amount unknown until a lookup succeeds.

[Registered manifest](https://sanctions.eval.timidan.xyz/s2p2/manifests/timidan-liquidity-depth-verify-v6.yaml) · [Intent](https://devnode.telegraphprotocol.com/engine/v1/intents/LIQUIDITY_DEPTH_VERIFY_GENERAL)
