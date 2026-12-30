# Ethereum token balance in whole units

Check USDC and USDT at a public Ethereum address with the correct decimal scale for each token.

Only use an address appropriate for public disclosure. The examples use the public burn address. Ethereum PublicNode receives the token contract and address. Never enter a key or recovery phrase.

## Try two examples

Use a terminal with curl. Direct read-only HTTPS is free. No wallet or key is required. A routed request through Telegraph on Sepolia has a registered minimum of 0.01 test USDC.

```sh
url=https://sanctions.eval.timidan.xyz/s2p2/miners/wallet-balance-check
curl -sS -i -H 'Content-Type: application/json' --data '{"address":"0x000000000000000000000000000000000000dead","chain":"ethereum","token":"USDC"}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{"address":"0x000000000000000000000000000000000000dead","chain":"ethereum","token":"USDT"}' "$url"
```

The first and third calls should return HTTP 200. The empty request between them should return HTTP 422. Confirm address, chain and token_symbol before reading balance. The value is already in whole token units. Both examples use the public burn address.

## Verify the result

[Ethereum PublicNode](https://ethereum-rpc.publicnode.com) supplies Ethereum state. Compare the contract’s balanceOf value divided by 10 raised to its decimals. Ethereum USDC and USDT both use six decimals. Balances can change between blocks.

The service resolves the ERC-20 contract and reads balanceOf and decimals using Ethereum RPC. Whole token units can include fractional amounts. The as_of field records the read time. The response does not identify a block.

Both Ethereum responses identified the public burn address and requested token. In a separate offline replay, two providers’ archived USDC replies agreed at Ethereum block 26681868. The handler’s result exactly matched the integer balance divided by 1,000,000. A separate read at Ethereum block 26745993 returned USDC 57,716.884795 and USDT 27,265.212357, matching both displayed amounts after applying six decimals.

## Recover from an error

For HTTP 422, check the request fields. Restore the full hexadecimal address, chain and token symbol. Keep the token field explicit. Omitting it requests the native balance. For HTTP 503, wait and retry. Leave the result unknown until the request succeeds.

[Telegraph miner #6656](https://devnode.telegraphprotocol.com/api/miners/6656) · [Registered manifest](https://sanctions.eval.timidan.xyz/s2p2/manifests/timidan-wallet-balance-check-v6.yaml) · [Intent](https://devnode.telegraphprotocol.com/engine/v1/intents/WALLET_BALANCE_CHECK_GENERAL)
