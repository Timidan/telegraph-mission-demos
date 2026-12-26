# Calculate historical Bitcoin revenue at a block height

Normalize the actual block payout and mining difficulty to satoshis per petahash per second over one day.

[Telegraph miner #6884](https://devnode.telegraphprotocol.com/api/miners/6884) serves `MINING_HASHPRICE_VERIFY_GENERAL`. The [registered manifest](miner.yaml) selects `hashprice_sats_per_ph_day` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:20:08 UTC. To inspect both requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "block_height": 840000
}
```

The miner returned HTTP 200 in 2.281 seconds.

```json
{
  "block_height": 840000,
  "hashprice_sats_per_ph_day": 948924.848225,
  "hashrate_eh_s": 618.393392
}
```

At block 840,000 the subsidy was 312,500,000 satoshis and fees were 3,762,561,499 satoshis. Divide the total payout by `difficulty × 2^32`, then multiply by `86,400 × 10^15`. With difficulty 86,388,558,925,171.02 the result is 948,924.848225. The second example gives 49,790.19665 at height 900,000.

## Reproduce the result

Use Python 3.11 or later with its standard library and outbound HTTPS access. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/mining-hashprice-verify
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.444 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. An upstream failure can return HTTP 503. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/mining-hashprice-verify` and repeat the two calls.

## Evidence and limits

Five historical heights including the halving matched separately checked fee and subsidy totals. Provider response time varies. An unusually large fee total can dominate a single observation. The output describes one block and excludes electricity, pool fees and future market changes.

The registration was active and routable on December 26 with zero validator questions graded. Both direct examples returned HTTP 200 in 2.281 and 2.966 seconds. Both empty requests returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

[Blockstream Esplora](https://github.com/Blockstream/esplora/blob/master/API.md) supplies the block, coinbase transaction and difficulty. Compare the [halving block](https://blockstream.info/block/0000000000000000000320283a032748cef8227873ff4872689bf23f1cda83a5) with the result.

The [solver](MINING_HASHPRICE_VERIFY_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `f16a5891ce5a9ad434c5a5ef71bc3ca4b26a103a762b2dd2fa2ecd8c7d0c248f`
