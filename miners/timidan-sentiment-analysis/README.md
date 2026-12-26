# Consumer feedback sentiment

Separate praise, complaints, neutral reviews and mixed feedback. Inspect the words and phrases behind each label and signed score.

[Telegraph miner #7190](https://sepolia.etherscan.io/tx/0x131526df0a6f86852facf12311b36ebec33737460f3a7c2b3863c04371a6e434) serves `SENTIMENT_ANALYSIS_GENERAL`. The [manifest](miner.yaml) selects `sentiment` for scoring.

## Follow the recorded example

The hosted request started on December 26, 2026 at 03:52:43 UTC. To inspect the [full recording](demo.json) offline, run `python3 -m json.tool demo.json`.

```json
{
  "text": "Friendly helpful and answered everything I needed."
}
```

The hosted miner returned HTTP 200 in 0.436 seconds. The recorded result includes these fields.

```json
{
  "sentiment": "Positive",
  "score": 1.0,
  "reason": "Matched friendly, helpful."
}
```

A council service comment praised friendly, helpful staff. The miner labeled it Positive with a score of 1.0. The second comment combined poor service with helpful staff and returned Mixed at 0.0. The second request took 0.444 seconds.

## Reproduce the result

Use Python 3.11 or later with its standard library. The local service works offline. Start the loopback service in this directory.

```sh
python3 -B serve.py 8702
```

From a second terminal in this directory, send the [example](example.json) and then an empty request.

```sh
url=http://127.0.0.1:8702/sentiment-analysis
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

Compare sentiment, score and the reported evidence with demo.json. The empty request returned HTTP 422 in 0.444 seconds.

```json
{
  "error": "Supply the documented, nonempty string parameters."
}
```

To repeat the direct hosted checks, set `url` to `https://sanctions.eval.timidan.xyz/s2p2/miners/sentiment-analysis` and repeat both calls. Stop the local server with Ctrl+C.

## Evidence and limits

An item falling apart after two days received Negative at −1.0. A question asking whether the service was good returned HTTP 422 because it expressed no opinion. The signed score summarizes matched English phrases and their context. A zero can reflect either neutral wording or offsetting praise and criticism. Read the label and reason together. Review phrases can flag a concern, while product defects and authenticity require separate evidence.

The [Sepolia registration](https://sepolia.etherscan.io/tx/0x131526df0a6f86852facf12311b36ebec33737460f3a7c2b3863c04371a6e434) was included at block 12413989. The registered service minimum is 0.01 test USDC per request. Direct HTTPS checks bypass Telegraph billing.

## Sources and reuse

[Torbay Council customer feedback](https://www.torbay.gov.uk/council/customer-services-and-call-centre/), published feedback about the contact centre.

The [solver](SENTIMENT_ANALYSIS_GENERAL.py) and [local server](serve.py) are provided for inspection and reproduction. The author retains rights to the code. Third-party data remains subject to its providers’ terms.

[Hosted manifest](https://sanctions.eval.timidan.xyz/s2p2/manifests/timidan-sentiment-analysis.yaml) · SHA-256 `289a9b93b7ac72d4e584944e60dbae1ed536338cdda48c02a2070e839000f881`
