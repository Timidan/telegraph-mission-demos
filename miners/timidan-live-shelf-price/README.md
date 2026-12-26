# Regional Steam price lookup

Check the current advertised price and currency of a Steam product for an explicit market and app ID.

[Telegraph miner #6697](https://devnode.telegraphprotocol.com/api/miners/6697) serves `LIVE_SHELF_PRICE_GENERAL`. The [registered manifest](miner.yaml) selects `price` for scoring.

## Follow the recorded example

The first lookup started on December 26, 2026 at 03:31:04 UTC. To inspect the requests and the full responses offline, run `python3 -m json.tool demo.json`.

```json
{
  "product": "Steam app 620",
  "store": "Steam US"
}
```

The miner returned HTTP 200 in 0.821 seconds.

```json
{
  "price": 1.99,
  "currency": "USD",
  "product": "Portal 2",
  "store": "Steam US",
  "date": "2026-12-26"
}
```

Steam app 620 showed USD 1.99 in the US and GBP 1.63 in Great Britain. Both values and currency codes matched the storefront pages during this check.

## Reproduce the result

Use Python 3.11 or later with its standard library and outbound HTTPS access. From this directory, start the server on the loopback interface.

```sh
python3 -B serve.py 8702
```

In a second terminal, send the [example](example.json), then an empty request.

```sh
url=http://127.0.0.1:8702/live-shelf-price
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

The empty request returned HTTP 422 in 0.435 seconds.

```json
{"error": "Supply the documented, nonempty string parameters."}
```

The [recording](demo.json) also includes a nonempty request that the miner refused with HTTP 422. An upstream failure can return HTTP 503. Stop the local server with Ctrl+C. To check the hosted endpoint, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/live-shelf-price` and repeat the two calls.

## Evidence and limits

App 730 had a zero base price. The miner refused it because its price check covers only positive paid listings. Regional pricing and promotions can change. The output covers the listed product only.

The registration was active and routable on December 26 with zero validator questions graded. The first two examples here returned HTTP 200 in 0.821 and 0.908 seconds. The empty request returned HTTP 422. The registered minimum is 0.01 test USDC. Direct HTTP requests bypass Telegraph billing.

## Sources and reuse

The miner reads Steam’s public app details. Compare the recorded examples with the [US listing](https://store.steampowered.com/app/620/Portal_2/?cc=us&l=english), [British listing](https://store.steampowered.com/app/620/Portal_2/?cc=gb&l=english) and [free product](https://store.steampowered.com/app/730/CounterStrike_2/?cc=us&l=english). No account or purchase is needed to run the lookup.

The [solver](LIVE_SHELF_PRICE_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

Manifest SHA-256 `808ff3ca132b2976d4ecd09c199fdf649f0e153fdbc726316c78fcac895ac502`
