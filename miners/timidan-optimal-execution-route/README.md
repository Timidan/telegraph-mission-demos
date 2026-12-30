# Compare quotes for selling one ETH for USDC

[Telegraph miner #7023](https://devnode.telegraphprotocol.com/api/miners/7023) requests Ethereum mainnet quotes from KyberSwap and Velora for exactly one ETH. It returns the largest valid USDC output received. If only one provider supplies a valid quote, that quote is used. The service neither signs nor submits a swap.

## Read a quote

Run these requests in a terminal with curl. The direct HTTPS endpoint is free. Telegraph routing on Sepolia has a registered minimum of 0.01 test USDC. The only input is the public pair string. No account, key or wallet is needed.

```sh
url=https://sanctions.eval.timidan.xyz/s2p2/miners/optimal-execution-route
curl -sS -i -H 'Content-Type: application/json' --data '{"pair":"ETH/USDC"}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{"pair":"USDC/ETH"}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{"pair":"ETH/USDC"}' "$url"
```

The first and third requests should return HTTP 200. Divide the integer `amount_out` by 1,000,000 to read USDC. For example, a December 30, 2026 check returned `1556426674`, or 1,556.426674 USDC. A new quote can differ.

The reversed direction returns HTTP 422. Use exactly `ETH/USDC` without a size, chain or extra fields. HTTP 503 means neither provider produced a usable quote. Retry later. A failed request gives no price.

## Check the sources

The service sends the fixed sell size of 1,000,000,000,000,000,000 wei and the Ethereum asset identifiers to both providers. Compare the integer output from [KyberSwap](https://aggregator-api.kyberswap.com/ethereum/api/v1/routes?tokenIn=0xeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee&tokenOut=0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48&amountIn=1000000000000000000) at `data.routeSummary.amountOut` with [Velora](https://api.paraswap.io/prices?srcToken=0xeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee&destToken=0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48&amount=1000000000000000000&srcDecimals=18&destDecimals=6&side=SELL&network=1&version=6.2) at `priceRoute.destAmountAfterFee` or, if absent, `priceRoute.destAmount`. Request the quotes close together because prices move.

The output reports an indicative amount. It carries no route instructions, timestamp or guaranteed fill. It does not deduct the caller’s gas cost.

[Registered manifest](https://sanctions.eval.timidan.xyz/s2p2/manifests/timidan-optimal-execution-route.yaml) · [Intent](https://devnode.telegraphprotocol.com/engine/v1/intents/OPTIMAL_EXECUTION_ROUTE_GENERAL)
