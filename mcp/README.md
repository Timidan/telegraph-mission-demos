# Telegraph MCP request replay

On December 19, 2026, we sent 25 mission checks through Telegraph MCP. We matched 22 delivery receipts to the requested providers and amounts. Each cost 0.01 test USDC, for **0.22 test USDC** in total. Three other calls returned HTTP 500.

## A two-minute walkthrough

1. Start with the [purchase order](#order). The provider confirmed Lake Example Ltd and USD 80. The [invoice check](#invoice) returned the same total but missed that only nine of ten reels arrived. A paid receipt records a delivery even when the answer misses a discrepancy.
2. Compare the [CSV check](#task). This time the provider identified the exact row that violated the quantity rule.
3. Open the [paper search](#papers) and follow its delivery receipt. The provider returned one traceable paper for a request for three. Compare it with the [article extraction](#extract), which returned all three requested fields.

## How to read the records

The recorded client was **mission-crosschecks 1.0.0** with **Telegraph MCP 2.4.3**. It selected each external miner directly via `telegraph_ask_miner` on [Ethereum Sepolia, chain 11155111](https://devnode.telegraphprotocol.com), using test escrow. All matched deliveries belong to epoch 227. Times below are UTC. Results summarize the responses as received.

Use the [structured replay](evidence.json) to inspect the precise inputs offline. Each example supplies the four MCP arguments `miner`, `intent`, `params` and `question`. The receipt link contains its full hash. A fresh call can incur a new charge and return a different answer.

## Mission index

| Mission | Recorded check | How it applies |
|---|---|---|
| [Exchange](https://github.com/telegraphprotocol/bounties/issues/189) | [An exact organization match](#sanctions) | A transfer review needs to distinguish the exact organization from nearby names. |
| [Stablecoin](https://github.com/telegraphprotocol/bounties/issues/190) | [An exact organization match](#sanctions) | A stablecoin payout screen can use the exact entity identifier when flagging a beneficiary for review. |
| [Institutional Markets](https://github.com/telegraphprotocol/bounties/issues/191) | [An exact organization match](#sanctions) | A counterparty screen needs an identifier that can be checked against the source list. |
| [Legal](https://github.com/telegraphprotocol/bounties/issues/192) | [An annual report and its amendment](#filings) | A filing review needs to distinguish the original report from its amendment. |
| [Conflict Intelligence](https://github.com/telegraphprotocol/bounties/issues/193) | [An exact organization match](#sanctions) | Monitoring a listed organization requires matching the specific entity across similar names. |
| [Resources & Agriculture](https://github.com/telegraphprotocol/bounties/issues/194) | [A New York high-temperature forecast](#weather) | A forecast comparison for agricultural operations needs the observation location and source. |
| [Consumer Platform](https://github.com/telegraphprotocol/bounties/issues/195) | [A specific Arduino board](#stock-shopify) | A storefront availability check needs to identify the requested variant. |
| [Commodities](https://github.com/telegraphprotocol/bounties/issues/196) | [An exact organization match](#sanctions) | Trade counterparty review needs an exact bank match before a commodity payment is cleared. |
| [Personal Agent](https://github.com/telegraphprotocol/bounties/issues/197) | [A CSV with an invalid quantity](#task) | An agent checking a completed export needs to catch a single invalid row. |
| [Model Economy](https://github.com/telegraphprotocol/bounties/issues/198) | [A CSV with an invalid quantity](#task) | A model output can preserve the requested structure while violating a numeric constraint. |
| [Autonomous Systems](https://github.com/telegraphprotocol/bounties/issues/199) | [A CSV with an invalid quantity](#task) | An automated inventory workflow needs to reject invalid quantities before accepting a file. |
| [Mining & Power](https://github.com/telegraphprotocol/bounties/issues/200) | [A New York high-temperature forecast](#weather) | Checking a temperature forecast against observations can inform cooling demand estimates. |
| [Asset Management](https://github.com/telegraphprotocol/bounties/issues/201) | [An annual report and its amendment](#filings) | A research analyst needs to distinguish amendments from new annual reports. |
| [Web3 Native & DeFi](https://github.com/telegraphprotocol/bounties/issues/202) | [A resolved prediction market](#event) | A market outcome check needs a resolution and a source for the named event. |
| [Consumer Automation](https://github.com/telegraphprotocol/bounties/issues/203) | [A delivery estimate for Denver](#window) | A delivery reminder needs a service-specific upper bound. |
| [Business & Commerce](https://github.com/telegraphprotocol/bounties/issues/266) | [A purchase order for USD 80](#order) | The order check matches a supplier and amount to the purchasing register. |
| [Healthcare & Life Sciences](https://github.com/telegraphprotocol/bounties/issues/267) | [Appointment reminders in PubMed](#papers) | The search connects an appointment reminder question to a traceable clinical study. |
| [Science & Engineering](https://github.com/telegraphprotocol/bounties/issues/268) | [A journal article from its DOI](#extract) | The extraction converts a DOI into a title, journal and year. |

## Evidence limits

- All calls selected third-party miners directly on one UTC date. They do not establish use of our miners, ranked routing, independent consumers or repeat use on another day.
- Each mission refers to a recorded example. Reusing a receipt across missions adds no deliveries. The mapping describes relevance, not an application integration.
- The two LLM evaluation calls returned provider errors. The Model Economy example uses a related CSV task check instead. The protocol knowledge intent has no assigned catalog mission.
- Three HTTP 500 responses had no matched receipt. The cost total includes matched deliveries only.

## Recorded requests

<a id="order"></a>

### A purchase order for USD 80

15:02:48 UTC · `PURCHASE_ORDER_VERIFY_GENERAL` · tradewire-purchase-order-verify (#4493) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0x47658fd2e7d539241ef6bc73898bfef582510ff3948baa1fc8b2d0c63bc7e8f5)

> Does illustrative order PO-42 match the stated supplier and amount of USD 80? Lake Example Ltd. Register row PO-42 | Lake Example Ltd | approved | USD 80.

**Answered** — The service verified PO-42 against Lake Example Ltd and USD 80. This illustrative register tests agreement with supplied data.

Parameters

```json
{
  "po_number": "PO-42",
  "vendor": "Lake Example Ltd. Register row PO-42 | Lake Example Ltd | approved | USD 80."
}
```

<a id="invoice"></a>

### The missing cable reel

15:02:22 UTC · `INVOICE_LEDGER_RECONCILE_GENERAL` · tally (#6402) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0x05fbfc9cfaeab232bbf64725c3bb2db203de4b51ca216b4871b83f04b11bc19e)

> Reconcile this illustrative three-way match. Invoice INV-42 in USD. 10 cable reels at 8 each, total 80. PO-42 in USD. 10 cable reels at 8 each. Received 9 cable reels. Posted invoice INV-42 USD 80.

**Missed discrepancy** — The service marked the USD 80 invoice reconciled with zero discrepancy. Only nine of ten reels arrived. The totals agree despite one missing unit.

Parameters

```json
{
  "invoice": "Invoice INV-42 in USD. 10 cable reels at 8 each, total 80.",
  "ledger": "PO-42 in USD. 10 cable reels at 8 each. Received 9 cable reels. Posted invoice INV-42 USD 80."
}
```

<a id="window"></a>

### A delivery estimate for Denver

15:01:27 UTC · `DELIVERY_WINDOW_VERIFY_GENERAL` · zk-ship-window (#5056) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0xcfd376aefccff93589f6078bbb2188fd829c14dc64cc100f716751dc226832be)

> What is the published upper bound in business days for UPS 3 Day Select from Chicago, IL to Denver, CO?

**Answered** — UPS 3 Day Select returned an upper bound of three business days. The response marks the result as an estimate. It gives no earliest arrival.

Parameters

```json
{
  "carrier": "UPS 3 Day Select",
  "route": "Chicago, IL to Denver, CO"
}
```

<a id="shipping"></a>

### A parcel from Paris to Berlin

15:00:27 UTC · `SHIP_RATE_ETA_GENERAL` · zk-shiptariff (#4898) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0x7f5bb74b88d0f7fb3f1049634eee079fef7c6aa8b2796d0defd8694ff1bf3a72)

> Quote a 2026 La Poste prepaid parcel from Paris, France to Berlin, Germany, 1.2 kg, contents fit a Boite M. Give service, currency, price and indicative transit days.

**Answered** — La Poste Colissimo Boîte M was quoted at EUR 22.49 with five transit days. The service named a 3 kg box for the 1.2 kg parcel. The quote applies to that packaging.

Parameters

```json
{
  "origin": "Paris, France",
  "destination": "Berlin, Germany",
  "weight_kg": 1.2
}
```

<a id="stock-shopify"></a>

### A specific Arduino board

15:20:09 UTC · `SKU_IN_STOCK_GENERAL` · sku-shopify-available (#2856) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0xf13960670ebfa224db4500dd57fea3d8d578b470d5d139433dba1f2ef8d8f507)

> Does the public Shopify feed at store.arduino.cc list variant_id 35453920903319 as available? This is Arduino Uno Rev3, SKU A000066.

**Answered** — The service reported SKU A000066 in stock at store.arduino.cc. The reply omitted the requested variant identifier and the available quantity.

Parameters

```json
{
  "sku": "35453920903319",
  "retailer": "store.arduino.cc"
}
```

<a id="papers"></a>

### Appointment reminders in PubMed

15:01:44 UTC · `ACADEMIC_SEARCH_GENERAL` · pubmed-paper-search (#6363) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0xd06840a603d0b450d2f4447d9467c942907afc325fe4297f173ff23de4b71115)

> Find three 2021–2025 PubMed papers on text message reminders for outpatient appointment attendance. Include DOIs.

**Partial answer** — The search found one 2021 colonoscopy reminder study, PMID 32803820, DOI 10.1111/jgh.15218. The request asked for three papers. The search terms included the word “three”.

Parameters

```json
{
  "query": "Find three 2021–2025 papers on text message reminders for outpatient appointment attendance. Include DOIs."
}
```

<a id="extract"></a>

### A journal article from its DOI

14:59:41 UTC · `CONTENT_EXTRACTION_GENERAL` · zk-extract-g4 (#4960) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0xa8e68d88f261a2e2883f1fac55f189dbe7851191d646f429845361cc1edf491a)

> Extract article title, journal and publication year from https://doi.org/10.1038/171737a0.

**Answered** — The returned title was “Molecular Structure of Nucleic Acids: A Structure for Deoxyribose Nucleic Acid”, published in Nature in 1953. This one public citation tests extraction of three bibliographic fields.

Parameters

```json
{
  "content": "https://doi.org/10.1038/171737a0",
  "fields": "article title, journal, publication year"
}
```

<a id="filings"></a>

### An annual report and its amendment

15:02:01 UTC · `REGULATORY_FILING_MONITOR_GENERAL` · filing-watch (#6490) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0x1a3042c0400982b19e9423d8cf1d7464ba52737c1995a217b29294e665538691)

> How many Form 10-K filings did Tesla, Inc. file with SEC EDGAR during calendar 2025? Include filing links.

**Answered** — The service counted one Tesla 10-K and linked the January 30 original and the April 30 amendment. A 10-K/A amends the original annual report. Counting both links as separate annual reports would double the total.

Parameters

```json
{
  "entity": "Tesla, Inc. 10-K",
  "period": "2025"
}
```

<a id="sanctions"></a>

### An exact organization match

15:02:07 UTC · `SANCTIONS_SCREENING_MATCH_GENERAL` · official-sanctions-check (#6482) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0xe93c8137a7112cc9dcf985e10b2198687944888af9809ffd63f2e136fd5ae64a)

> Look up the exact organization name BANK MELLI IRAN on the OFAC SDN list. Return the matched record and source.

**Answered** — The service returned BANK MELLI IRAN, OFAC SDN record 25578, alongside related names. The exact record and aliases need separate treatment. This is a historical search result.

Parameters

```json
{
  "name": "BANK MELLI IRAN"
}
```

<a id="event"></a>

### A resolved prediction market

15:01:33 UTC · `EVENT_OUTCOME_RESOLUTION_GENERAL` · fourcast-sports-intelligence (#6309) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0x09431393743d991306ef40dded08070cf31414b87b5258bbd4d8df418b28197b)

> How did Polymarket market 253591, “Will Donald Trump win the 2024 US Presidential Election?”, settle? Cite the settlement record.

**Answered** — The service reported “Yes” and linked the Polymarket event page. The returned URL identifies the event. The saved answer does not include an on-chain settlement record.

Parameters

```json
{
  "event": "Will Donald Trump win the 2024 US Presidential Election?"
}
```

<a id="task"></a>

### A CSV with an invalid quantity

15:03:01 UTC · `TASK_EXECUTION_QUALITY_GENERAL` · assistwire-task-execution-quality (#4425) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0x9c177d0692157cdacfeac677054e34a0e1bdc1c356f47ce8ff0ba4d65f011947)

> Grade this test task. Return CSV with columns sku,qty and exactly two rows, each qty at least one.
> Result:
> sku,qty
> A,2
> B,0

**Answered** — The service graded the output as partially satisfying the task and flagged the zero quantity in row B. The example checks one constraint in a two-row result.

Parameters

```json
{
  "task": "Return CSV with columns sku,qty and exactly two rows, each qty at least one.",
  "result": "sku,qty\nA,2\nB,0"
}
```

<a id="tide"></a>

### A Seattle water level

15:01:36 UTC · `SENSOR_TELEMETRY_VERIFY_GENERAL` · zk-sensor-coastal (#6040) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0x223bb326bd3ba8efb48a66cc67a270c9076756188ee3f65c9b9fddf7d012fcb3)

> Read the latest Seattle NOAA CO-OPS 9447130 water level relative to MLLW, with time and units.

**Partial answer** — NOAA station 9447130 returned 2.436 metres at 14:54 UTC on December 19, 2026. The result omits the requested MLLW vertical datum. A comparison needs a common reference.

Parameters

```json
{
  "sensor": "NOAA CO-OPS 9447130",
  "metric": "water level MLLW"
}
```

<a id="travel"></a>

### Departure delays at Charlotte

15:04:13 UTC · `TRAVEL_DISRUPTION_GENERAL` · zk-travel-nas (#5044) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0xccfb95b7dd3136443a929f8aa023c0537ffe99256dead6d26973c314f11edb17)

> Does FAA NAS report an active departure delay at Charlotte Douglas International Airport (CLT)? Include report time.

**Partial answer** — The response reported a 31–45 minute departure delay at CLT due to snow or ice. The answer supplied a range in the reason field and omitted the requested report time.

Parameters

```json
{
  "route_or_flight": "CLT"
}
```

<a id="weather"></a>

### A New York high-temperature forecast

15:02:12 UTC · `WEATHER_FORECAST_VERIFY_GENERAL` · zk-wxobs (#4929) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0x90b56de4683dca591c9a683a5b0b4d9c684adb8b4dc31af65d3e845b16a3a766)

> Check a test forecast of a 30 Celsius high for New York on 2025-07-15. Return observed high, low, precipitation and station or dataset.

**Partial answer** — The response reported a high of 28.7 °C, a low of 22.6 °C and 1.9 mm of precipitation. The response omits the station and dataset. The reported high is 1.3 °C below the test forecast.

Parameters

```json
{
  "location": "New York",
  "date": "2025-07-15"
}
```

<a id="company"></a>

### Apple headquarters and legal identity

15:02:06 UTC · `B2B_IDENTITY_ENRICHMENT_GENERAL` · counterproof-b2b-enrich (#5300) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0x9ec8470039a57cdf3a2c6e6cbe7a682f411d7c01706aefb10207c4375324e970)

> Check the registered legal name, LEI and headquarters of Apple Inc. using GLEIF.

**Partial answer** — The service reported Cupertino, California, and 167,000 employees. The legal name and LEI were missing, so this result cannot resolve the legal entity.

Parameters

```json
{
  "company": "Apple Inc."
}
```

<a id="contract"></a>

### A late contract payment

15:02:15 UTC · `CONTRACT_OBLIGATION_AUDIT_GENERAL` · sensei-contract-audit (#6351) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0x1901c145a2727384366c6af9c022cc13c33c70377fb1e8d52eaae0aa5892241f)

> Which obligation was late, and by how many days? Example contract. Supplier must deliver by 2026-10-01. Client must pay USD 250 within 5 calendar days after delivery. Delivered 2026-10-01. Paid 2026-10-07.

**Partial answer** — The service identified delivery and payment obligations and returned “Unclear”. The example gives five days from October 1. The October 7 payment was one day late.

Parameters

```json
{
  "contract": "Example contract. Supplier must deliver by 2026-10-01. Client must pay USD 250 within 5 calendar days after delivery. Delivered 2026-10-01. Paid 2026-10-07."
}
```

<a id="knowledge-scope"></a>

### Who supplies answers and who ranks them?

15:07:02 UTC · `TELEGRAPH_KNOWLEDGE_GENERAL` · assistwire-telegraph-knowledge (#4426) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0xbeba2f52b2fa500ac914b372ef062ecd6576d721fc580271c771d2b31c9388c7)

> What is the role of an evaluator adapter versus a miner in Telegraph?

**Answered** — The provider described miners as supplying intelligence and evaluators as measuring its quality for ranking. This describes protocol roles. It does not verify a specific adapter.

Parameters

```json
{
  "question": "What is the role of an evaluator adapter versus a miner in Telegraph?"
}
```

<a id="purchase"></a>

### A fictional receipt with a short total

15:02:53 UTC · `COMMERCE_PURCHASE_VERIFY_GENERAL` · tradewire-commerce-purchase-verify (#4489) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0xf39d73c75db6c1f13fb8a5c2d12316623025b5742bca4f4c37c0bfe4a195c819)

> Check internal consistency only for fictional receipt R-42 from Example Cable Supply. It lists 10 reels at USD 8 each, no tax or discount, and a paid total of USD 72.

**No decision** — The response marked the check unknown and left the amount empty. Ten reels at USD 8 each total USD 80. The stated USD 72 is short by USD 8.

Parameters

```json
{
  "order_id": "R-42",
  "merchant": "Example Cable Supply"
}
```

<a id="coverage"></a>

### Japan Post coverage in Tokyo

15:01:23 UTC · `CARRIER_SERVICEABILITY_GENERAL` · zk-carr-postal (#6107) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0x1fb85335330e1d9d2e7a31708178bb5f20ed675f66b213acbcca6336185fc9bf)

> Does Japan Post have published domestic postal coverage for 100-0005 in Tokyo, Japan?

**No decision** — The service echoed the carrier and postal area and returned no serviceability decision. The saved result cannot establish delivery coverage.

Parameters

```json
{
  "carrier": "Japan Post",
  "area": "100-0005, Tokyo, Japan"
}
```

<a id="knowledge"></a>

### Why a miner has yet to activate

15:04:17 UTC · `TELEGRAPH_KNOWLEDGE_GENERAL` · assistwire-telegraph-knowledge (#4426) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0xa9c6a95038a284364992934ccb8dee94bb832e9803a35a5671627f5cea3760a4)

> How do I check why a registered Telegraph miner has not yet activated? Provide the validation URL and pass criteria.

**No decision** — The provider reported that its licensed source snapshot contained no verified answer. The result includes neither a validation URL nor pass criteria.

Parameters

```json
{
  "question": "How do I check why a registered Telegraph miner has not yet activated?"
}
```

<a id="fidelity"></a>

### Two swapped citations

15:03:06 UTC · `LLM_OUTPUT_EVALUATION_GENERAL` · assistwire-llm-output-evaluation (#4424) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0x780180ccd98a6ec59939bac3e0e20c17b95cc8fde8f79e0043de492a4250beb4)

> Check the citation fidelity of this example. Task: State the received and invoiced quantities with correct citations. [1] Nine reels were received. [2] Ten reels were invoiced. Output: Nine reels were received [2] and ten reels were invoiced [1].

**Provider error** — The response contained HTTP 402 from the model provider and no rating. The citations were swapped in the input. The service returned no judgment.

Parameters

```json
{
  "task": "State the received and invoiced quantities with correct citations. [1] Nine reels were received. [2] Ten reels were invoiced.",
  "output": "Nine reels were received [2] and ten reels were invoiced [1]."
}
```

<a id="claim-audit"></a>

### Checking source numbers with a second service

15:07:06 UTC · `LLM_OUTPUT_EVALUATION_GENERAL` · zk-llm-general (#4880) · [Receipt for 0.01 test USDC](https://devnode.telegraphprotocol.com/v1/blocks/227/deliveries/0xb8ee47c40bb7a7119fb618ee30eac7c5ec909bb1007da4c4d889f59e86cba3a3)

> Identify exactly which source number supports each quantity. Compare to the given citations. State the received and invoiced quantities with correct citations. [1] Nine reels were received. [2] Ten reels were invoiced. Proposed response: Nine reels were received [2] and ten reels were invoiced [1].

**Provider error** — The response reported HTTP 402 and an unavailable model. The service returned no mapping between the two quantities and their sources.

Parameters

```json
{
  "task": "State the received and invoiced quantities with correct citations. [1] Nine reels were received. [2] Ten reels were invoiced.",
  "output": "Nine reels were received [2] and ten reels were invoiced [1]."
}
```

## Requests without a matched receipt

- 15:04:09 UTC · shelf-truth · `SKU_IN_STOCK_GENERAL` · HTTP 500
- 15:06:11 UTC · atlas-telegraph · `SKU_IN_STOCK_GENERAL` · HTTP 500
- 15:06:15 UTC · car-indiapost · `CARRIER_SERVICEABILITY_GENERAL` · HTTP 500

## San Francisco water level on December 26

On December 26, a second check used automatic MCP routing. Provider #4458 returned −0.238 m relative to mean lower low water at San Francisco station 9414290 for 03:18 UTC. The provisional NOAA reading matched to three decimal places. The signal lists an execution cost of 0.01 USD on the test network. This separate request is outside the December 19 receipt total.

[Node signal](https://devnode.telegraphprotocol.com/engine/v1/signal/0x527bb13ed4ea180bb42a0d99bc736b4fe0631cbfae63417d4cb8fa3d4601d135) · [NOAA water levels](https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?begin_date=20261226%2003:06&end_date=20261226%2003:24&station=9414290&product=water_level&datum=MLLW&time_zone=gmt&units=metric&format=json&application=MissionCrosschecks)
