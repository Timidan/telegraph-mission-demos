# Compare Lightning cable features

Assess whether reported details at both connectors match Apple’s visual examples for Lightning to USB-A cables.

[Telegraph miner #7194](https://sepolia.etherscan.io/tx/0x80295d7d77a2043fb472ab3c7f8a1f22f75cb134dd375ef76009cbfa9253ed79) · [Intent](https://devnode.telegraphprotocol.com/engine/v1/intents/PRODUCT_AUTHENTICITY_GENERAL) · [Manifest](miner.yaml) · [Recorded requests](demo.json)

## Follow the example

Compare both ends with [Apple’s guide](https://support.apple.com/en-us/111103). The first report includes rounded contacts and trapezoidal interlocks. The second describes inconsistent manufacturing features. The verdict records a visual judgment.

```json
{
  "product": "Apple Lightning to USB-A cable; Lightning: one piece, rounded gold contacts, gray insert; USB-A: trapezoidal interlocks, gold contacts, flat shell"
}
```

The HTTPS request returned HTTP 200 in 0.481 seconds. The scored field is `verdict`.

```json
{
  "product": "Apple-branded Lightning to USB-A cable",
  "verdict": "Likely authentic",
  "authentic": true,
  "evidence": [
    "Lightning end: one piece, rounded gold contacts, gray insert",
    "USB-A end: trapezoidal interlocks, gold contacts, flat shell",
    "Reported features agree with Apple's original examples.",
    "Visual comparison only. It cannot certify a particular unit.",
    "https://support.apple.com/en-us/111103"
  ]
}
```

## Replay the requests

From this directory, start the local service with Python 3.11 or later. This service works offline.

```sh
python3 -B serve.py 8702
```

In a second terminal in this directory, send the example and an empty request.

```sh
url=http://127.0.0.1:8702/product-authenticity
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

Use `https://sanctions.eval.timidan.xyz/s2p2/miners/product-authenticity` as the URL for the hosted endpoint. The empty request and the unsupported case in [demo.json](demo.json) both returned HTTP 422. The five direct checks ran on December 26, 2026 with three successful responses and two expected refusals. Direct requests bypass Telegraph billing. The minimum network price is 0.01 test USDC.

## Scope and reuse

At least two distinct consistent features are needed at each end of a cable sold as Apple-branded. A serial number, one connector or a conflicting report cannot settle this question. The Boolean reflects the visual comparison. It cannot establish physical provenance.

The solver and replay server are available for inspection and reproduction. The author retains rights to the code. Source material remains subject to its provider’s terms.
