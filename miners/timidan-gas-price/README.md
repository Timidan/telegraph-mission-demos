# Read the network’s suggested gas price

Check an execution node’s gas price suggestion in gwei on Ethereum, Arbitrum One, Polygon PoS or Base.

[Telegraph miner #6551](https://devnode.telegraphprotocol.com/api/miners/6551) handles `GAS_PRICE_GENERAL`. The [registered manifest](miner.yaml) maps the answer to `gas_price_gwei`.

## Follow a recorded request

Set `chain` to `ethereum`, `arbitrum`, `polygon` or `base`. The miner requests `eth_chainId` and `eth_gasPrice` together, checks that the returned network matches the request and converts wei to gwei.

This example ran against the hosted endpoint on December 26, 2026 at 03:15:57 UTC. The [complete recording](demo.json) includes the request, response, timings and error case. You can inspect it offline with `python3 -m json.tool demo.json`.

```json
{"chain": "ethereum"}
```

The miner returned HTTP 200 in 0.600 seconds. Here is the response.

```json
{
  "chain": "ethereum",
  "gas_price_gwei": 0.063424387,
  "as_of": "2026-12-26T03:15:58Z"
}
```

The Ethereum node suggested 0.063424387 gwei. The `as_of` field timestamps the lookup. The value is a per-unit suggestion. A total fee also depends on the gas used and any network-specific charges.

Sending an empty object returned HTTP 422 in 0.440 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

## Run a fresh lookup

Use Python 3.11 or later with its standard library and outbound HTTPS access. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

From a second terminal in the same directory, run the [example](example.json) and then the missing-field check.

```sh
url=http://127.0.0.1:8702/gas-price
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

To compare with the registered service, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/gas-price` and repeat the two requests. Live results change with the source data. HTTP 503 indicates an upstream service problem. Stop the local server with Ctrl+C.

## Quality and cost

The December 26 registration snapshot showed approved status. The miner answered 4 of 5 validator questions and passed 3 of 5 graded checks. Across seven direct checks on December 22 and 26, all seven examples returned HTTP 200 and all seven empty requests returned HTTP 422. Example latency ranged from 0.600 to 2.702 seconds, with a median of 1.608 seconds.

The registered minimum is 0.01 test USDC. The direct HTTP calls above bypass Telegraph billing. They measure endpoint behavior and latency only.

## Sources and reuse

The miner uses public, read-only [Ethereum JSON-RPC](https://ethereum.org/en/developers/apis/json-rpc/#eth_gasprice) calls via [PublicNode](https://publicnode.com/) or [dRPC](https://drpc.org/). [Network mapping](ledger_public.py) lists the exact hosts. No transaction is signed or broadcast.

The [solver](GAS_PRICE_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `e15a462659474919e4b1309c1b64ca917ca5db0e493ca72f3e6bd0f3e336763b`
