# Raspberry Pi stock by SKU

Check the exact memory variant of a Raspberry Pi 5 against the retailer’s public stock record. [Telegraph miner #6696](https://devnode.telegraphprotocol.com/api/miners/6696) returns `in_stock` for this check.

## Run the check

Open a terminal with curl. These read-only HTTPS requests are free and need no wallet. Use only public retailer names and product codes. The registered minimum for a request routed through Telegraph on Sepolia is 0.01 test USDC.

```sh
url=https://sanctions.eval.timidan.xyz/s2p2/miners/sku-in-stock
curl -sS -i -H 'Content-Type: application/json' --data '{"sku":"9701","retailer":"RaspberryPi.dk"}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{}' "$url"
curl -sS -i -H 'Content-Type: application/json' --data '{"sku":"9702","retailer":"RaspberryPi.dk"}' "$url"
```

Expect 200, 422, 200. Read in_stock and product. SKU 9701 identifies the 1 GB board. SKU 9702 identifies the 2 GB board. Stock can change. On HTTP 503, retry later.

## Check the source

Compare [9701](https://raspberrypi.dk/wp-json/wc/store/v1/products?sku=9701) with [9702](https://raspberrypi.dk/wp-json/wc/store/v1/products?sku=9702). Match the SKU, product name and is_in_stock value. RaspberryPi.dk receives the product code. A single simple product with consistent availability and no backorder is required. If a code is ambiguous, copy the exact SKU from the listing. A successful lookup checks stock without reserving an item.

[Registered manifest](https://sanctions.eval.timidan.xyz/s2p2/manifests/timidan-sku-in-stock.yaml) · [Intent](https://devnode.telegraphprotocol.com/engine/v1/intents/SKU_IN_STOCK_GENERAL)
