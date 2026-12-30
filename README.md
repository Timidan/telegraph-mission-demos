# Telegraph mission records

[Open the interactive demo](https://timidan.github.io/telegraph-mission-demos/) · [Trace the MCP receipts](mcp/) · [Compare the evaluator scores](evaluators/Telegraph-canonical-replay-26.json)

A buyer checking an invoice needs to know which amount cleared. A reviewer needs to know whether the answer matches the evidence. These examples follow both sides of that decision on Telegraph II, from a request to a structured response and a comparison between two answers.

## Try three checks

1. [Reconcile an invoice](https://timidan.github.io/telegraph-mission-demos/#miner-6504). Compare the recorded request with its response, then choose **Missing input**. Open **Run this miner** for instructions, inputs and recovery steps.
2. [Review a headcount](https://timidan.github.io/telegraph-mission-demos/#eval-1804). Pick the subsidiary or the group. The score reveals which answer the evaluator preferred and how that decision compares with the reference. Across the seven canonical adapters, five picked the supported answer in a fresh example. Headcount and latitude exposed errors. All seven rejected empty batches.
3. [Trace a water-level check](mcp/#san-francisco-water-level-on-december-26). Match the network signal to NOAA at the same station, time and datum. The December 19 index separately covers 22 matched deliveries from third-party miners.

The interactive demo reads recorded data without a wallet or a network call. Download the repository and open `index.html` to use it offline. To repeat a request, open a directory below. A live provider may return newer data. The standalone miners use Python 3.11 or later. Run model comparisons on Google-hosted Colab.

## Registrations

Status reflects the December 26, 2026 Ethereum Sepolia snapshot except where a later check is dated. Active, ungraded miners answered direct checks and had no graded validator decisions. The records marked Registered on Sepolia link to their transactions. They show service checks separately from validator grades. The EUR and SEK endpoints share a reciprocal pricing method. The comparison table in each evaluator example uses the same held-out decisions for both scorers. The new public examples are separate. The [second run](evaluators/Telegraph-adapters-replay-26.json) preserves all 24 comparisons, including seven errors. The six additional walkthroughs show how to reproduce individual decisions from registered weights. Network status is shown separately from the hosted result. The football services check different outputs for a completed match and a yes/no assertion about an event.

### Miners

| Walkthrough | Registration | Intent |
| --- | --- | --- |
| [Clinical literature search](miners/timidan-academic-search/) | [Approved · #6500](https://timidan.github.io/telegraph-mission-demos/#miner-6500) | `ACADEMIC_SEARCH_GENERAL` |
| [Dated company headcount](miners/timidan-b2b-identity-enrichment/) | [Active, ungraded · #6501](https://timidan.github.io/telegraph-mission-demos/#miner-6501) | `B2B_IDENTITY_ENRICHMENT_GENERAL` |
| [Invoice and payment reconciliation](miners/timidan-invoice-ledger-reconcile/) | [Active, ungraded · #6504](https://timidan.github.io/telegraph-mission-demos/#miner-6504) | `INVOICE_LEDGER_RECONCILE_GENERAL` |
| [Purchase order verification](miners/timidan-purchase-order-verify/) | [Active, ungraded · #6506](https://timidan.github.io/telegraph-mission-demos/#miner-6506) | `PURCHASE_ORDER_VERIFY_GENERAL` |
| [SEC filing monitor](miners/timidan-regulatory-filing-monitor/) | [Active, ungraded · #6507](https://timidan.github.io/telegraph-mission-demos/#miner-6507) | `REGULATORY_FILING_MONITOR_GENERAL` |
| [Structured task grading](miners/timidan-task-execution-quality/) | [Active, ungraded · #6509](https://timidan.github.io/telegraph-mission-demos/#miner-6509) | `TASK_EXECUTION_QUALITY_GENERAL` |
| [Legal entity status lookup](miners/timidan-corporate-registry-lookup/) | [Active, ungraded · #6548](https://timidan.github.io/telegraph-mission-demos/#miner-6548) | `CORPORATE_REGISTRY_LOOKUP_GENERAL` |
| [Coinbase USD trade check](miners/timidan-crypto-price-usd/) | [Approved · #6549](https://timidan.github.io/telegraph-mission-demos/#miner-6549) | `CRYPTO_PRICE_USD` |
| [Receipt currency conversion](miners/timidan-currency-exchange-convert/) | [Approved · #6550](https://timidan.github.io/telegraph-mission-demos/#miner-6550) | `CURRENCY_EXCHANGE_CONVERT` |
| [Network gas price in gwei](miners/timidan-gas-price/) | [Approved · #6551](https://timidan.github.io/telegraph-mission-demos/#miner-6551) | `GAS_PRICE_GENERAL` |
| [US equity session price](miners/timidan-stock-price-us-equity/) | [Approved · #6554](https://timidan.github.io/telegraph-mission-demos/#miner-6554) | `STOCK_PRICE_US_EQUITY` |
| [Local temperature check](miners/timidan-weather-check-temperature/) | [Approved · #6557](https://timidan.github.io/telegraph-mission-demos/#miner-6557) | `WEATHER_CHECK_TEMPERATURE` |
| [Delivery promise in business days](miners/timidan-delivery-window-verify/) | [Active, ungraded · #6649](https://timidan.github.io/telegraph-mission-demos/#miner-6649) | `DELIVERY_WINDOW_VERIFY_GENERAL` |
| [Completed game result](miners/timidan-game-result/) | [Active, ungraded · #6651](https://timidan.github.io/telegraph-mission-demos/#miner-6651) | `GAME_RESULT_GENERAL` |
| [Published overnight rates](miners/timidan-loan-interest-rate-quote/) | [Active, ungraded · #6652](https://timidan.github.io/telegraph-mission-demos/#miner-6652) | `LOAN_INTEREST_RATE_QUOTE_GENERAL` |
| [Regression check for test runs](miners/timidan-regression-verify/) | [Active, ungraded · #6654](https://timidan.github.io/telegraph-mission-demos/#miner-6654) | `REGRESSION_VERIFY_GENERAL` |
| [Service uptime audit](miners/timidan-sla-compliance/) | [Active, ungraded · #6674](https://timidan.github.io/telegraph-mission-demos/#miner-6674) | `SLA_COMPLIANCE_GENERAL` |
| [USD to EUR reciprocal quote check](miners/timidan-fx-now-eur/) | [Approved · #6703](https://timidan.github.io/telegraph-mission-demos/#miner-6703) | `FX_NOW_EUR` |
| [USD to CAD order book midpoint](miners/timidan-fx-now-cad/) | [Approved · #6704](https://timidan.github.io/telegraph-mission-demos/#miner-6704) | `FX_NOW_CAD` |
| [USD to SEK reciprocal quote check](miners/timidan-fx-now-sek/) | [Approved · #6705](https://timidan.github.io/telegraph-mission-demos/#miner-6705) | `FX_NOW_SEK` |
| [US public law PDF verification](miners/timidan-document-authenticity/) | [Active, ungraded · #6707](https://timidan.github.io/telegraph-mission-demos/#miner-6707) | `DOCUMENT_AUTHENTICITY_GENERAL` |
| [Shipment delay frequency](miners/timidan-shipment-delay-risk/) | [Active, ungraded · #6709](https://timidan.github.io/telegraph-mission-demos/#miner-6709) | `SHIPMENT_DELAY_RISK_GENERAL` |
| [Python correctness review](miners/timidan-code-review/) | [Active, ungraded · #6712](https://timidan.github.io/telegraph-mission-demos/#miner-6712) | `CODE_REVIEW_GENERAL` |
| [Pooled audit rates](miners/timidan-research-synthesis/) | [Active, ungraded · #6714](https://timidan.github.io/telegraph-mission-demos/#miner-6714) | `RESEARCH_SYNTHESIS_GENERAL` |
| [Bitcoin hashprice by block](miners/timidan-mining-hashprice-verify/) | [Active, ungraded · #6884](https://timidan.github.io/telegraph-mission-demos/#miner-6884) | `MINING_HASHPRICE_VERIFY_GENERAL` |
| [Parcel handoff verification](miners/timidan-package-status/) | [Active, ungraded · #7030](https://timidan.github.io/telegraph-mission-demos/#miner-7030) | `PACKAGE_STATUS_GENERAL` |
| [Football outcome resolution](miners/timidan-event-outcome-resolution/) | [Active, ungraded · #6503](https://timidan.github.io/telegraph-mission-demos/#miner-6503) | `EVENT_OUTCOME_RESOLUTION_GENERAL` |
| [Citation accuracy for model answers](miners/timidan-llm-output-evaluation/) | [Active, ungraded · #6505](https://timidan.github.io/telegraph-mission-demos/#miner-6505) | `LLM_OUTPUT_EVALUATION_GENERAL` |
| [Telegraph validation lookup](miners/timidan-telegraph-knowledge/) | [Active, ungraded · #6510](https://timidan.github.io/telegraph-mission-demos/#miner-6510) | `TELEGRAPH_KNOWLEDGE_GENERAL` |
| [Postal service area check](miners/timidan-carrier-serviceability/) | [Active, ungraded · #6667](https://timidan.github.io/telegraph-mission-demos/#miner-6667) | `CARRIER_SERVICEABILITY_GENERAL` |
| [Patch and CI report verification](miners/timidan-code-patch-verify/) | [Active, ungraded · #6668](https://timidan.github.io/telegraph-mission-demos/#miner-6668) | `CODE_PATCH_VERIFY_GENERAL` |
| [Standard US return windows](miners/timidan-return-policy-verify/) | [Active, ungraded · #6672](https://timidan.github.io/telegraph-mission-demos/#miner-6672) | `RETURN_POLICY_VERIFY_GENERAL` |
| [Regional Steam price lookup](miners/timidan-live-shelf-price/) | [Active, ungraded · #6697](https://timidan.github.io/telegraph-mission-demos/#miner-6697) | `LIVE_SHELF_PRICE_GENERAL` |
| [NASA animation provenance](miners/timidan-video-verification/) | [Active, ungraded · #6706](https://timidan.github.io/telegraph-mission-demos/#miner-6706) | `VIDEO_VERIFICATION_GENERAL` |
| [Vendor name and VAT verification](miners/timidan-vendor-verify/) | [Active, ungraded · #6710](https://timidan.github.io/telegraph-mission-demos/#miner-6710) | `VENDOR_VERIFY_GENERAL` |
| [Support ticket outcomes](miners/timidan-customer-ticket-resolution/) | [Registered on Sepolia · #7189](https://timidan.github.io/telegraph-mission-demos/#miner-7189) | `CUSTOMER_TICKET_RESOLUTION_GENERAL` |
| [Consumer feedback sentiment](miners/timidan-sentiment-analysis/) | [Registered on Sepolia · #7190](https://timidan.github.io/telegraph-mission-demos/#miner-7190) | `SENTIMENT_ANALYSIS_GENERAL` |
| [UK government news search](miners/timidan-news-search/) | [Registered on Sepolia · #7191](https://timidan.github.io/telegraph-mission-demos/#miner-7191) | `NEWS_SEARCH_GENERAL` |
| [Check a country statistic](miners/timidan-fact-check/) | [Registered on Sepolia · #7192](https://timidan.github.io/telegraph-mission-demos/#miner-7192) | `FACT_CHECK_GENERAL` |
| [Look up an exoplanet measurement](miners/timidan-research-query/) | [Registered on Sepolia · #7193](https://timidan.github.io/telegraph-mission-demos/#miner-7193) | `RESEARCH_QUERY_GENERAL` |
| [Compare Lightning cable features](miners/timidan-product-authenticity/) | [Registered on Sepolia · #7194](https://timidan.github.io/telegraph-mission-demos/#miner-7194) | `PRODUCT_AUTHENTICITY_GENERAL` |
| [One ETH quote in USDC](miners/timidan-optimal-execution-route/) | [Active, ungraded · #7023 · Dec 30, 2026](https://timidan.github.io/telegraph-mission-demos/#miner-7023) | `OPTIMAL_EXECUTION_ROUTE_GENERAL` |
| [Pool reserves in USD](miners/timidan-liquidity-depth-verify/) | [Active, ungraded · #6700 · Dec 30, 2026](https://timidan.github.io/telegraph-mission-demos/#miner-6700) | `LIQUIDITY_DEPTH_VERIFY_GENERAL` |
| [FAA departure delay notices](miners/timidan-travel-disruption/) | [Active, ungraded · #6511 · Dec 30, 2026](https://timidan.github.io/telegraph-mission-demos/#miner-6511) | `TRAVEL_DISRUPTION_GENERAL` |
| [Driving time between public landmarks](miners/timidan-route-eta/) | [Active, ungraded · #6553 · Dec 30, 2026](https://timidan.github.io/telegraph-mission-demos/#miner-6553) | `ROUTE_ETA_GENERAL` |
| [Aave supply APY in basis points](miners/timidan-crypto-yield-rate/) | [Active, ungraded · #6647 · Dec 30, 2026](https://timidan.github.io/telegraph-mission-demos/#miner-6647) | `CRYPTO_YIELD_RATE_GENERAL` |
| [Bitcoin and Ether market caps](miners/timidan-financial-data/) | [Active, ungraded · #6650 · Dec 30, 2026](https://timidan.github.io/telegraph-mission-demos/#miner-6650) | `FINANCIAL_DATA_GENERAL` |
| [MLB home score by fixture date](miners/timidan-sports-score/) | [Active, ungraded · #6655 · Dec 30, 2026](https://timidan.github.io/telegraph-mission-demos/#miner-6655) | `SPORTS_SCORE_GENERAL` |
| [Ethereum token balance in whole units](miners/timidan-wallet-balance-check/) | [Active, ungraded · #6656 · Dec 30, 2026](https://timidan.github.io/telegraph-mission-demos/#miner-6656) | `WALLET_BALANCE_CHECK_GENERAL` |
| [Amtrak private room refunds](miners/timidan-fare-rule-verify/) | [Active, ungraded · #6670 · Dec 30, 2026](https://timidan.github.io/telegraph-mission-demos/#miner-6670) | `FARE_RULE_VERIFY_GENERAL` |
| [Raspberry Pi stock by SKU](miners/timidan-sku-in-stock/) | [Active, ungraded · #6696 · Dec 30, 2026](https://timidan.github.io/telegraph-mission-demos/#miner-6696) | `SKU_IN_STOCK_GENERAL` |
| [CAISO hourly power prices](miners/timidan-grid-power-price/) | [Active, ungraded · #6698 · Dec 30, 2026](https://timidan.github.io/telegraph-mission-demos/#miner-6698) | `GRID_POWER_PRICE_GENERAL` |
| [Hourly forecast highs and lows](miners/timidan-weather-forecast/) | [Active, ungraded · #6702 · Dec 30, 2026](https://timidan.github.io/telegraph-mission-demos/#miner-6702) | `WEATHER_FORECAST_GENERAL` |
| [Circle USDC reserve reports](miners/timidan-asset-reserve-attestation/) | [Active, ungraded · #6713 · Dec 30, 2026](https://timidan.github.io/telegraph-mission-demos/#miner-6713) | `ASSET_RESERVE_ATTESTATION_GENERAL` |
| [Receipt and payment reconciliation](miners/timidan-commerce-purchase-verify/) | [Active, ungraded · #7031 · Dec 30, 2026](https://timidan.github.io/telegraph-mission-demos/#miner-7031) | `COMMERCE_PURCHASE_VERIFY_GENERAL` |
| [DNS response status](miners/timidan-email-security/) | [Active, ungraded · #7025 · Dec 30, 2026](https://timidan.github.io/telegraph-mission-demos/#miner-7025) | `EMAIL_SECURITY_GENERAL` |

### Evaluators

| Walkthrough | Registration | Intent |
| --- | --- | --- |
| [Company headcount evaluator](evaluators/B2B_IDENTITY_ENRICHMENT/) | [Canonical · #1804](https://timidan.github.io/telegraph-mission-demos/#eval-1804) | `B2B_IDENTITY_ENRICHMENT_GENERAL` |
| [Contract compliance evaluator](evaluators/CONTRACT_OBLIGATION_AUDIT/) | [Canonical · #1798](https://timidan.github.io/telegraph-mission-demos/#eval-1798) | `CONTRACT_OBLIGATION_AUDIT_GENERAL` |
| [Rack power evaluator](evaluators/DATACENTER_TELEMETRY_VERIFY/) | [Canonical · #1898](https://timidan.github.io/telegraph-mission-demos/#eval-1898) | `DATACENTER_TELEMETRY_VERIFY_GENERAL` |
| [Delivery window evaluator](evaluators/DELIVERY_WINDOW_VERIFY/) | [Canonical · #1709](https://timidan.github.io/telegraph-mission-demos/#eval-1709) | `DELIVERY_WINDOW_VERIFY_GENERAL` |
| [Claim evidence evaluator](evaluators/FACT_CHECK/) | [Canonical · #1807](https://timidan.github.io/telegraph-mission-demos/#eval-1807) | `FACT_CHECK_GENERAL` |
| [IP latitude evaluator](evaluators/IP_GEOLOCATION/) | [Canonical · #1883](https://timidan.github.io/telegraph-mission-demos/#eval-1883) | `IP_GEOLOCATION_GENERAL` |
| [Parcel delivery evaluator](evaluators/PACKAGE_STATUS/) | [Canonical · #1716](https://timidan.github.io/telegraph-mission-demos/#eval-1716) | `PACKAGE_STATUS_GENERAL` |
| [Multi-source research evaluator](evaluators/RESEARCH_SYNTHESIS/) | [Awaiting material · #1997](https://timidan.github.io/telegraph-mission-demos/#eval-1997) | `RESEARCH_SYNTHESIS_GENERAL` |
| [Shelf price evaluator](evaluators/LIVE_SHELF_PRICE/) | [Network rejected · #1820](https://timidan.github.io/telegraph-mission-demos/#eval-1820) | `LIVE_SHELF_PRICE_GENERAL` |
| [Research finding evaluator](evaluators/RESEARCH_QUERY/) | [Network rejected · #1899](https://timidan.github.io/telegraph-mission-demos/#eval-1899) | `RESEARCH_QUERY_GENERAL` |
| [Web source selection evaluator](evaluators/WEB_SEARCH/) | [Network rejected · #1900](https://timidan.github.io/telegraph-mission-demos/#eval-1900) | `WEB_SEARCH_GENERAL` |
| [Annual unemployment evaluator](evaluators/MACRO_ECONOMIC_INDICATOR/) | [Network rejected · #1977](https://timidan.github.io/telegraph-mission-demos/#eval-1977) | `MACRO_ECONOMIC_INDICATOR_GENERAL` |
| [Vessel speed evaluator](evaluators/VESSEL_TELEMETRY_VERIFY/) | [Network rejected · #1916](https://timidan.github.io/telegraph-mission-demos/#eval-1916) | `VESSEL_TELEMETRY_VERIFY_GENERAL` |
