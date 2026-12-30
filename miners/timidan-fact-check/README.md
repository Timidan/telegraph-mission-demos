# Check a country statistic

Compare a dated claim with the World Bank series for that country, year and unit.

[Telegraph miner #7192](https://sepolia.etherscan.io/tx/0x1dbfa7d6a2e7d04daa2fd5546c85484ff7c9e5dd43a0f9a86b2d70d7ba695a9c) · [Intent](https://devnode.telegraphprotocol.com/engine/v1/intents/FACT_CHECK_GENERAL) · [Manifest](miner.yaml) · [Recorded requests](demo.json)

## Follow the example

Canada’s population in 2023 is compared with 39 million. Open the first source for the reported number, then compare it with the threshold in the request. The second example tests a threshold above US life expectancy. Check both with [Statistics Canada](https://www150.statcan.gc.ca/n1/daily-quotidien/230927/dq230927a-eng.htm) and the [CDC](https://www.cdc.gov/nchs/products/databriefs/db492.htm). The national reports can differ in reference date. Both support the same decisions.

```json
{
  "claim": "In 2023, Canada's population exceeded 39 million people."
}
```

The HTTPS request returned HTTP 200 in 0.46 seconds. The registered label is `verdict`.

```json
{
  "claim": "In 2023, Canada's population exceeded 39 million people.",
  "verdict": "True",
  "reasoning": "World Bank WDI reports 40,049,088 people for Canada in 2023 (Population, total). Tested 40,049,088 > 39,000,000. Series updated 2026-12-16.",
  "sources": [
    "https://api.worldbank.org/v2/country/CAN/indicator/SP.POP.TOTL?format=json&date=2023&per_page=400&source=2",
    "https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL?format=json&date=2023&per_page=400&source=2"
  ]
}
```

## Try another country

Use one numerical assertion. For population, keep the year first and replace the country and threshold in the example below. A question starting with “Was” can return HTTP 422. Restate it in this format and compare the verdict with the cited series. The service requests the indicator and year from the World Bank.

```json
{"claim":"In 2022, Japan's population exceeded 120 million people."}
```

Replace the contents of `example.json` in your working copy or save the new request as `lookup.json` and use `@lookup.json` in the command below. In 2022, the World Bank reported 125,124,989 people for Japan. Raising the threshold to 130 million changes the result from True to False. On HTTP 503, wait and retry.

## Replay the requests

From this directory, start the local service with Python 3.11 or later. Live data requires outbound HTTPS.

```sh
python3 -B serve.py 8702
```

In a second terminal in this directory, send the example and an empty request.

```sh
url=http://127.0.0.1:8702/fact-check
curl -i -H 'Content-Type: application/json' --data-binary @example.json "$url"
curl -i -H 'Content-Type: application/json' --data '{}' "$url"
```

Use `https://sanctions.eval.timidan.xyz/s2p2/miners/fact-check` as the URL for the hosted endpoint. The empty request and the unsupported case in [demo.json](demo.json) both returned HTTP 422. The five direct checks ran on December 26, 2026 with three successful responses and two expected refusals. Direct requests bypass Telegraph billing. The minimum network price is 0.01 test USDC.

## Scope and reuse

Use one country, year and threshold. Supported indicators include population, life expectancy at birth, electricity access, urban population share and internet usage. A missing or ambiguous record can return Unverified. The World Bank revises historic series.

The solver and replay server are available for inspection and reproduction. The author retains rights to the code. Source material remains subject to its provider’s terms.
