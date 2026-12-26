"""Protocol help and bounded reference questions using published data."""
import http.client
import json
import re

EXAMPLE = {"question": "How do I register a miner on Telegraph?"}
_DOC = "https://anjoman.ai/docs/"
_CATALOG = "https://github.com/telegraphprotocol/bounties/blob/main/docs/INTENTS.md"
_RULES = "https://anjoman.ai/dashboard/hackathon/season-2/part-2/rules"

# Each row is a set of searchable question variants, a short answer, evidence and a source.
_ARTICLES = [
    ("telegraph|telegraph work|telegraph overview|telegraph about|telegraph architecture|telegraph system|telegraph platform",
     "Telegraph ranks competing AI providers for each task.",
     "A request maps to an intent. Miners supply answers, evaluators measure quality and validators finalize rankings. Anjoman gives people and agents access to the network.",
     "introduction"),
    ("anjoman|anjoman telegraph|anjoman work|anjoman platform",
     "Anjoman is the application that connects users to Telegraph.",
     "Use it to ask questions, compare providers by task, connect an agent through MCP or build an integration. Telegraph supplies the protocol and rankings underneath.",
     "introduction"),
    ("alexandria|intelligence layer",
     "The Telegraph catalog describes Alexandria as its intelligence layer.",
     "Alexandria is a product in the Telegraph ecosystem. The wider protocol routes requests to competing providers and ranks the results. The Explorer is the separate interface for signal search, a live feed and rankings.",
     _CATALOG),
    ("explorer|explorer work|explorer feature|explorer purpose",
     "The Explorer provides a leaderboard, a live feed and signal search.",
     "Use signal search to look up a specific signal, the feed for recent activity and the leaderboard to compare miners by intent. Check the public node for machine-readable rankings.",
     _CATALOG),
    ("app|app example|app built example|app built|ecosystem app|project built|application example",
     "The catalog names TruthWire, TrustFilter, ScholarGuard and ReviewRadar.",
     "These are examples of applications built on Telegraph. The entry describes their association with the network rather than their current availability.",
     _CATALOG),
    ("start|integrate|first request|getting started|start application|start agent",
     "Start by choosing an intent with available providers.",
     "Inspect the intent's input and output schema. Send a request through the Engine API or create a job from a contract. For wallet-free access, fund an Anjoman account and use an API key.",
     "using/consume-intelligence"),
    ("you|you help|you help me|your capabilities|you work",
     "I answer questions about Telegraph using its published documentation.",
     "I'm a Telegraph help assistant. Try asking how to register a miner or how scoring works. I also explain payment options and hackathon rules. Give me a public miner ID to look up its validation result. I cannot access your wallet or private account.",
     "introduction"),
    ("role|network role|role miner evaluator validator agent|participant|miner validator difference|miner evaluator difference",
     "Agents request work, miners supply it and validators finalize scores.",
     "A miner answers a request. An evaluator contributes an adapter or reference material to assess those answers. An agent can be a person, a program or a contract buying a result.",
     "protocol/roles"),
    ("miner|miner work|miner role|miner supply|miner api|miner bittensor",
     "A miner is a provider that answers requests for supported intents.",
     "A public YAML file describes how the node should call a model, API or tool. Providers compete by task and earn from paid use. A Bittensor subnet is optional.",
     "miners/miner-overview"),
    ("register miner|register miner api|register miner process|miner join|register miner step|register miner network|register miner service|register miner requirement|register miner yaml|register miner permission|become miner|miner onboarding|registerminer",
     "Register a miner through the Earn page with a wallet and its YAML.",
     "At https://anjoman.ai/dashboard/earn, test the endpoints and pin the configuration to IPFS. Review the bond and gas before signing registerMiner. Check the resulting registration ID for the node's verdict.",
     "miners/miner-registration"),
    ("miner bond|miner register bond price|register miner price|register miner price usdc|register miner fee|miner bond price|register miner bond intent|register miner bond test usdc|stake miner|miner collateral",
     "The first miner intent requires a bond of one test USDC.",
     "Across a miner's registrations, intents 2 through 9 add 0.10 USDC each and later ones add 0.07 each. A registration funds only the shortfall. Sepolia gas is separate.",
     "miners/miner-registration"),
    ("miner yaml|yaml|yaml field|miner yaml config|yaml config|yaml setup|miner yaml field|miner yaml include|miner yaml registry",
     "Miner YAML describes the API the network will call.",
     "The required top-level fields are version, kind, slug, name and base_url. Also set endpoints and semantics.supported_intents for routing. Use canonical intents. Keep secrets out of this public file.",
     "miners/yaml-config"),
    ("miner api key|miner auth|miner yaml api key|store api key miner|secret miner yaml",
     "Never put an API key in public miner YAML.",
     "Declare the authentication method there. After registration, install the key against the slug with the wallet that owns the registration. When ownership changes, the new owner supplies a key.",
     "miners/yaml-config"),
    ("miner id|register id|miner register id|miner id yaml|find miner id|update miner|change miner id|deregister miner|miner slug",
     "The on-chain registration number is the miner ID.",
     "The node ignores the YAML id. Read the id from the registration receipt or GET /engine/v1/miners. updateMiner keeps the ID. Deregistration reserves its slug and reregisterMiner restores the same ID.",
     "miners/miner-ids"),
    ("miner status|register miner status|check miner register|miner rejected|miner missing|miner pending|miner register rejected|miner activate|miner approval|check miner failed validation|fix rejected miner|fix miner failed validation",
     "Look up the registration by ID to see the node's decision.",
     "Use GET https://devnode.telegraphprotocol.com/api/miners/{registrationId} and inspect activation_status and rejection_reason. Append /validation for per-intent counts and reasons. Correct the cause and use updateMiner.",
     "miners/miner-registration"),
    ("validate miner|miner validate work|miner pass validate|miner validate threshold|register miner validate|miner validate score|check miner validate status|find miner validate result|miner validate queue",
     "The node checks each new miner on up to five questions per intent.",
     "At most 40% can go unanswered and at least 60% of graded questions must pass. A missing answer counts as a failure. On the main node all declared intents must pass before a new miner can activate. Later disqualification affects only the failing intent. Inspect GET /api/miners/{registration_id}/validation.",
     "miners/miner-validation"),
    ("disqualify miner|requalify miner|miner disqualify work|miner timeout|miner unreachable|requalifyminer",
     "Two unreachable epochs in a row disqualify a miner for that intent.",
     "Timeouts, HTTP 408, connection failures and 5xx responses count. Other 4xx responses score zero without counting as unreachable. Restore service, then call requalifyMiner or updateMiner.",
     "miners/requalify-miner"),
    ("miner earn|miner claim|miner reward|miner paid|miner earn usdc|miner paid usdc|claim miner earn|miner payout|earn money miner",
     "Miners earn a share of USDC from the requests they serve.",
     "The miner pool receives 40% of paid demand. After the ledger root activates and a later epoch commits the lifetime amount, claimMinerEntitlement sends the claimable USDC to the payout address.",
     "protocol/tokenomics"),
    ("split|payment split miner evaluator validator|split payment|split payment usdc|split fee|split reward|split payment miner evaluator validator|split usdc|split revenue|fee split miner validator evaluator|reward distribution|earn",
     "Paid demand splits 40% to miners, 40% to evaluators and 20% to Treasury.",
     "Of each payment, 15% is allocated to the adapter and 25% to evaluation material. The validator's 20% is owed to the Treasury. A share without an owner also goes to the Treasury.",
     "protocol/tokenomics"),
    ("tokenomics|token|machina|machina supply|token supply|native token|machina tokenomics|machina testnet",
     "MACHINA has a design cap of 21 million tokens.",
     "The design specifies no pre-mine and an initial daily emission of 7,200 MACHINA. The documented testnet Diamond has no MACHINA configured and uses USDC for payments and bonds.",
     "protocol/tokenomics"),
    ("price signal|price request|price work|miner price|price multiplier|price calculate|signal price calculate",
     "A signal's price depends on the miner floor and demand for its intent.",
     "The rolling 24-hour count sets the multiplier. It starts at 1 and rises to 1.5 at 1,000 requests, 2.5 at 10,000, 5 at 100,000 and 10 at one million.",
     "protocol/tokenomics"),
    ("intent|intent definition|canonical intent|intent work|intent family|intent family difference|intent prefix|intent prefix difference|intent example",
     "An intent names a task and defines its request and response fields.",
     "Many questions share one intent. For example, requests for the current EUR rate can use FX_NOW_EUR. FX_NOW is its family prefix and determines the scoring method. A miner has a separate ranking for each intent.",
     "protocol/how-it-works"),
    ("find intent|intent list|intent schema|find intent schema|browse intent|intent field|intent params|intent catalog|find intent params field|intent request response schema",
     "Use the public intent catalog to find the exact name and schema.",
     "GET https://devnode.telegraphprotocol.com/engine/v1/intents and select a canonical intent. Append /{intent} for request.params and response.fields. An unknown name can still return HTTP 200, so verify the catalog entry first.",
     "using/intent-schema"),
    ("miner ranking|find miner|find top miner|explorer leaderboard|list miner|leaderboard|find miner ranking intent|find leaderboard|explorer ranking|top miner find",
     "The leaderboard lists the last scored miner rankings by intent.",
     "Compare miners in the Explorer or use GET https://devnode.telegraphprotocol.com/leaderboard/miners for rank and score. GET /engine/v1/intents/{intent}/miners lists providers for a task. Unscored intents may be absent from the leaderboard.",
     "using/intent-schema"),
    ("route request|route request miner|miner select|miner rank|miner rank intent|miner select intent|route miner|miner rank work|ranking work|choose miner|route work|miner routing work|decide miner answer request|choose miner answer request|select miner answer request",
     "Routing uses the eligible ranking for the requested intent.",
     "The node classifies a plain-language request or uses the caller's explicit intent. Availability and evaluation results determine eligibility, so providers can rank differently on different tasks.",
     "protocol/how-it-works"),
    ("intent class|score intent|score miner|validator score miner answer|score answer|deterministic hybrid judgment|deterministic|hybrid|judgment|truth source",
     "The intent class determines how the node scores an answer.",
     "A deterministic check compares a value with a reference derived from up to three truth sources. Judgment uses a model and a reference answer. A hybrid combines a value check with model judgment.",
     "protocol/how-it-works"),
    ("consensus threshold|bft threshold|reduced quorum|reduced consensus threshold|validator threshold",
     "The quorum drops from 43 to 33 of 64 validators after three failed rounds.",
     "Telegraph's published BFT parameters set the normal threshold at 43 of 64. After 3 failed consensus rounds, the reduced threshold is 33 of 64.",
     "protocol/addresses-and-params"),
    ("validator|validator work|validator role|validator quorum|quorum|consensus|quorum validator work|validator sign",
     "Validators independently score an epoch and sign its state.",
     "The active set contains up to 64 validators selected by stake. Finalization needs more than two thirds of them, so 43 signatures suffice for a full set.",
     "protocol/how-it-works"),
    ("epoch|epoch duration testnet|epoch length testnet|epoch duration|epoch length|epoch testnet|epoch long|epoch last",
     "A Telegraph testnet epoch lasts three hours.",
     "The protocol parameters list this duration for the testnet. They do not specify a mainnet duration.",
     "protocol/addresses-and-params"),
    ("network|chain|network testnet chain|chain id|testnet|testnet contract address|contract address|chain network|diamond address|port contract|testnet network|testnet chain id|testnet port contract address|diamond contract address|usdc address|testnet usdc address",
     "The protocol testnet runs on Ethereum Sepolia, chain ID 11155111.",
     "The documented Port Diamond is 0x72a70e949362670Bf8bceAd24eFC5b8f950aa08b. Its test USDC is 0xcc194e1a843B658526D0D5C431f670028582Ae17. Check usdcToken() on the Diamond for the active token.",
     "protocol/addresses-and-params"),
    ("test usdc|testnet usdc|faucet|fund testnet|test token|testnet faucet|testnet gas",
     "Claim test USDC from the Anjoman faucet and use Sepolia ETH for gas.",
     "Sign in at https://anjoman.ai/dashboard/faucet for the protocol test token. Ethereum Sepolia transactions also need ETH from a Sepolia faucet.",
     "protocol/addresses-and-params"),
    ("engine|engine request|send request|ask question|call api|canonical request|ask miner|direct miner|call miner id|direct call miner|call specific miner|ask specific miner",
     "Send a question or typed intent parameters to POST /engine/v1/ask.",
     "No provider name is required. Send plain language in query, for example a forecast with a place and date, or supply intent and params. The Engine selects ranked providers by task. To choose a miner, append /{minerId}.",
     "using/engine-ask"),
    ("daemon|daemon feed|daemon engine difference|feed|signal search",
     "The Daemon publishes scheduled results while the Engine answers on demand.",
     "The testnet Daemon collects data, generates questions and stores the answers. Its read-only HTTP API starts at https://devnode.telegraphprotocol.com/daemon.",
     "using/daemon-signals"),
    ("websocket|stream signal|subscribe signal|signal feed|live feed|websocket endpoint",
     "WebSocket subscriptions deliver new Daemon signals without polling.",
     "Connect to wss://devnode.telegraphprotocol.com/engine/ws on testnet, authenticate and subscribe to the intents you need. Streaming uses escrow for settlement.",
     "using/websocket-signals"),
    ("x402|x402 payment|pay request|payment 402|x402 network|http 402|x402 work",
     "With x402, an HTTP 402 challenge tells the caller how to pay.",
     "Choose an offered payment method, authorize the quoted amount and retry with the payment header. The documented testnet exact-payment routes use Circle USDC on Base Sepolia or Solana Devnet.",
     "using/x402-inference"),
    ("escrow|escrow work|escrow x402 difference|payment method|payment option|pay escrow|pay x402 escrow",
     "Escrow lets repeated requests draw against a prepaid USDC balance.",
     "Fund the Port Contract once and authorize each call against that deposit. Epoch accounting settles the usage together. The exact x402 route instead settles each request individually.",
     "using/escrow-inference"),
    ("api key|create api key|config api key|api key setup|wallet need|without wallet|api key work|api authentication|pay api key",
     "An Anjoman API key lets software make calls using your account balance.",
     "Fund the account, create a key on the API keys page and keep it private. The backend at https://backend.telegraphprotocol.com uses escrow by default, so clients need no local signing wallet.",
     "using/api-keys"),
    ("mcp|mcp server|mcp server setup|install mcp server|setup mcp|install mcp|connect mcp|mcp client|integrate mcp|mcp agent",
     "The local Telegraph MCP server connects an AI agent to the network.",
     "Select your client at https://anjoman.ai/dashboard/integrations. Set TELEGRAPH_API_KEY to an Anjoman API key for wallet-free setup. Paid requests draw from your funded Anjoman account. For manual setup run npx -y @telegraphprotocol/telegraph-protocol-mcp@latest setup.",
     "using/mcp-server"),
    ("mcp discovery|mcp discovery tool|mcp discovery work|mcp discovery free|mcp discovery price|mcp discovery field|mcp discovery difference|mcp discovery without wallet|mcp discovery api key",
     "Telegraph MCP discovery is free and needs no API key or wallet.",
     "Search tasks with telegraph_find_intents. Inspect one task's parameters and answer fields with telegraph_intent. "
     "Use telegraph_find_miners for prices, endpoints, ranks and scores. For the most recent epoch's standings by intent, use telegraph_ranking.",
     "using/mcp-server"),
    ("mcp tool|mcp free|mcp price|mcp budget|mcp ask|mcp ask miner|mcp paid",
     "MCP discovery tools are free and asks use paid miner calls.",
     "Search with telegraph_find_intents and telegraph_find_miners. Use telegraph_ask for routing or telegraph_ask_miner for a direct call. TELEGRAPH_MAX_BUDGET_USDC sets the routed ask budget in micro-USDC.",
     "using/mcp-server"),
    ("job|onchain job|erc8183|smart contract|job refund|job callback|job work|contract request",
     "An ERC-8183 job lets a contract request a result by callback.",
     "The contract supplies an intent, parameters and budget. Once a validator quorum confirms failure, JobFailed reports the job ID and reason, the callback receives success=false and the refund goes to escrow. Invalid requests incur a fee of 2% of one call.",
     "using/erc8183-jobs"),
    ("adapter|evaluator|evaluator adapter|wasm|adapter work|evaluator role|lora|score module",
     "An evaluator adapter scores miner answers on a shared foundation model.",
     "It packages learned LoRA changes for a judgment or hybrid family. The node loads the weights for evaluation. Deterministic intents use the built-in checker.",
     "scoring/build-a-scoring-module"),
    ("register adapter|register wasm|register wasm evaluator|register evaluator adapter|adapter bond|wasm bond|register evaluator price|register wasm price",
     "Adapter registration uses registerWasm and a test USDC bond.",
     "Supply the package hash, download URL, correct intent family, payout address and a working runnable URL serving that package. The documented bond is 0.10 test USDC plus gas. Registration still requires node evaluation.",
     "scoring/build-a-scoring-module"),
    ("adapter win|adapter compete|adapter replace|adapter threshold|adapter canonical|adapter become canonical|adapter replace canonical|adapter promote|hidden round|adapter score",
     "The challenger must win at least two more pairs on the same sample.",
     "Validators compare candidates against the incumbent or the foundation on a hidden 30-pair round. For a family, each child with at least 10 scored pairs also needs 60% accuracy.",
     "scoring/build-a-scoring-module"),
    ("foundation model|minicheck|model evaluator|model score|model adapter|model token limit|foundation upgrade|model supported",
     "The supported foundation is a reference-aware 512-token MiniCheck model.",
     "Use the published fine-tune of MiniCheck-DeBERTa-v3-Large. Its weights and head differ from the previous foundation. Rebuild older adapters against the new release.",
     "scoring/current-models"),
    ("train adapter|train evaluator|build adapter|build evaluator adapter|train data|train format|train pair|adapter input",
     "Train on preference pairs with a reference answer for each question.",
     "Use JSONL rows with prompt, truth, chosen and rejected. The model sees the first 400 prompt characters and first 700 reference characters plus each answer, up to 512 tokens overall. Export a lora-v2 safetensors file.",
     "scoring/train-a-scoring-adapter"),
    ("pool|evaluation pool|evaluation pool work|evaluation pool data|evaluation material|add evaluation data|contribute evaluation pool|evaluation pair|submit pool|pool row|pool contributor",
     "Contributors sign evaluation material and upload it to a node.",
     "Submit one intent per JSONL upload. A preference pair needs prompt, truth, chosen and rejected. Deterministic checks use public truth sources. A pool needs at least three distinct qualifying contributors before use.",
     "scoring/contribute-evaluation-data"),
    ("bounty|bounty claim work|claim bounty|bounty work|submit bounty|bounty progress",
     "Claim an open Telegraph bounty in its GitHub issue with /claim.",
     "Check the acceptance criteria and reward terms, post meaningful /progress updates at least every 72 hours and provide reproducible evidence with /submit. Multiple contributors can claim the same issue.",
     "bounties/overview"),
    ("hackathon miner submit|hackathon miner submit limit|hackathon judge count miner submit|miner judge count submit|hackathon submit multiple miner|submit more than one miner|hackathon miner aliases count",
     "Part 2 counts distinct, independently tested miner services.",
     "You can enter multiple services. Show useful results and failure cases for each claimed intent. Aliases, extra wallets and substantially identical wrappers add no credit. One service with several intents is still one service.",
     _RULES),
    ("hackathon evaluator submit|hackathon evaluator submit limit|hackathon judge count evaluator submit|submit more than one evaluator|hackathon submit multiple evaluator|multiple versions same evaluator count|hackathon adapter versions count|adapter retrains count separately|multiple versions same adapter count|each version adapter count|each version evaluator count",
     "Part 2 counts distinct evaluation capabilities.",
     "You can submit multiple capabilities. Show substantial new coverage or a verified improvement with repeatable comparisons. Renaming, redeploying or making minor revisions to a single capability earns one count in total.",
     _RULES),
    ("evaluator qualify before activation|adapter qualify before activation|hackathon pending evaluator qualify|hackathon adapter require canonical activation|evaluator eligible without activation",
     "A Part 2 evaluator can qualify before canonical activation.",
     "Reviewers need to verify compatibility and value independently. Supply a versioned package, repeatable tests, valid references, integrity checks and a fair baseline or credible new coverage. Claim live rankings only with network evidence.",
     _RULES),
    ("hackathon miner register submit|hackathon evaluator register submit|hackathon automatically submit registered miner|difference register submit hackathon",
     "A network registration and a contest entry are separate steps.",
     "Use the registration ID to identify the work. File each intended contribution through the official submission workflow and check the recorded entry. An on-chain receipt alone proves registration.",
     "using/hackathon-submission-api"),
    ("hackathon|hackathon deadline|hackathon deadline date|hackathon date|hackathon prize|hackathon track|hackathon season|hackathon mission|hackathon track prize|s2p2",
     "Season II Part 2 closes on January 1, 2027 at 23:59 UTC.",
     "There are 18 missions and $3,000 across 13 awards. Miners have six $250 awards, adapters three $250 awards, evaluation material three $200 awards and private contract security one $150 award.",
     _RULES),
    ("hackathon requirement|hackathon submit entry|hackathon mcp proof|hackathon mcp|hackathon proof|qualify hackathon|hackathon enter|hackathon register|hackathon submit|hackathon mcp requirement|hackathon rule",
     "All three main tracks require evidence of meaningful Telegraph MCP use.",
     "Register for a mission and track. Document a reproducible mission request with the actual result, client and version, network and delivery or accounting evidence. Supply independent tests and disclose costs, sources and reuse.",
     _RULES),
    ("check yaml|validate yaml|test yaml|validate miner yaml|check miner endpoint|miner preflight|test miner endpoint",
     "Check the YAML and test the miner endpoints on Anjoman's Earn page.",
     "Use the free check at https://anjoman.ai/dashboard/earn before registering. It checks the schema first and then calls your endpoints in a sandbox. Inspect individual HTTP statuses because some 4xx replies pass. This neither registers the miner nor guarantees traffic.",
     "miners/validation-api"),
    ("result shape|field status|parsed v2|raw result|engine response",
     "Read result in the V2 Engine response.",
     "Use result_shape to distinguish intent fields from a raw provider response. Check field_status for individual fields. Do not treat HTTP 200 alone as proof that all fields were extracted.",
     "using/engine-ask"),
    ("invalid params|no compatible miner|engine errors",
     "Check the status code to distinguish input errors from availability.",
     "A 400 invalid_params rejects the input before provider selection or payment. There is no charge. Check the intent schema. For 503 no_compatible_miner, check which live providers support the requested intent and parameters. A direct request checks only its selected miner.",
     "using/engine-ask"),
    ("intent mapping|response path|unit conversion|yaml mapping",
     "Declare an intent_mapping in the miner YAML.",
     "Map each output field to its path in the response. Supply a supported source unit or a formula reading the numeric field. For example, multiply inches by 25.4 for millimetres. Unsupported units are rejected.",
     "miners/yaml-config"),
    ("same miner|miner fallback|direct request",
     "Use the previous response's miner_id to call that provider directly.",
     "POST /engine/v1/ask/{minerId} targets only that miner. A direct call fails if that miner is unavailable. Use automatic routing if you want another eligible provider to answer.",
     "using/engine-ask"),
    ("update miner yaml|replace miner yaml|change miner endpoint|update miner price|update miner intent",
     "Use updateMiner to change a registration while keeping its ID.",
     "Prepare the revised YAML, including the new base_url if you changed hosts. A local edit has no effect until the owner updates the registration on chain with updateMiner or relayed updateMinerFor. Deregistration is unnecessary.",
     "whats-new-v2"),
    ("evaluator intent family|miner evaluator prefix|register evaluator family",
     "Miners list specific intents and evaluators register for a family.",
     "A request routes to a concrete intent such as WEATHER_FORECAST_GENERAL. The shared prefix WEATHER_FORECAST identifies the scope of the evaluator. A prefix alone cannot route the miner's requests.",
     "whats-new-v2"),
]

# Prefer documented question variants before trying broader topic cues.
_SYNONYMS = {variant: root for root, variants in {
    "miner": "miners providers provider",
    "register": "registration registering registered signup",
    "intent": "intents", "price": "pricing cost costs priced charge charges",
    "validate": "validated validation validates validating",
    "disqualify": "disqualified disqualification banned",
    "role": "roles", "answer": "answers", "app": "apps applications", "step": "steps", "validator": "validators", "evaluator": "evaluators",
    "earn": "earnings earns earning", "pay": "pays paying",
    "reward": "rewards", "split": "divided distributed shared allocation breakdown",
    "payment": "payments", "fee": "fees", "request": "requests",
    "find": "lookup discover search locate view see inspect",
    "work": "works operates function functions", "agent": "agents",
    "rank": "ranked ranks", "ranking": "rankings", "signal": "signals",
    "route": "routes routed routing", "select": "selected chooses chosen picks picked",
    "job": "jobs", "adapter": "adapters", "train": "training",
    "field": "fields", "params": "parameters inputs", "tool": "tools", "evaluation": "eval evaluations",
    "class": "classes types kinds", "bounty": "bounties",
    "submit": "submission submitting submissions",
    "judge": "judges", "count": "counts counted", "versions": "version",
    "score": "scored scores scoring grade graded grades judging",
    "schema": "schemas", "option": "options", "contract": "contracts",
    "network": "blockchain", "client": "clients", "id": "ids", "duration": "frequency",
    "family": "families", "prefix": "prefixes", "requirement": "requirements required",
    "hackathon": "s2p2", "prize": "prizes awards", "deadline": "close closes end ends",
    "enter": "join entering", "claim": "claiming", "key": "keys", "example": "examples",
    "track": "tracks", "rule": "rules", "mission": "missions", "date": "dates",
    "api": "apis", "model": "models", "start": "started", "config": "configuration configure configuring",
    "difference": "vs versus differ compare", "pass": "passing", "quorum": "majority",
}.items() for variant in variants.split()}
_STOP = set("""
a an the and or for about on of at to from through by in into how what s is it this that
are does do can i we my me your our should may could would where when which who why
with between as per if there any all much many tell please explain describe give show
get have has need want go take run runs use using used new protocol different some
""".split())


def _terms(text):
    text = re.sub(r"(?<=[a-z])(?=[A-Z][a-z])", " ", text).lower()
    text = re.sub(r"^(?:i am|i['’]m) new to telegraph(?: protocol)?[,.! ]+", "", text)
    text = re.sub(r"\b(?:exactly|basically|simply)\b", "", text)
    # Preserve the MCP operation before underscores get split into ordinary words.
    text = re.sub(r"\btelegraph_(?:find_intents|intent|find_miners|ranking)\b", "mcp discovery", text)
    text = text.replace("telegraph_ask", "mcp ask")
    text = re.sub(r"season (ii|2)[ ,.-]+part (ii|2)", "s2p2", text)
    text = re.sub(r"erc[ -]8183", "erc8183", text)
    text = re.sub(r"on[ -]chain", "onchain", text)
    text = text.replace("set up", "setup")
    text = text.replace("sign up", "register")
    if re.search(r"\bregist(?:er\w*|ration)\b", text):
        text = re.sub(r"\bfirst (?=miner\b)", "", text)
    words = {_SYNONYMS.get(w, w) for w in re.findall(r"[^\W_]+", text) if w not in _STOP}
    if len(words) > 1:
        words.discard("telegraph")
    if len(words) > 1 and not words & {"capabilities", "help", "work"}:
        words.discard("you")
    return words


_INDEX = [(_terms(q), i) for i, row in enumerate(_ARTICLES) for q in row[0].split("|")]


def _conversational(query, question):
    # Route explanations by topic when a longer question contains incidental words.
    # Do not turn a request for a specific record or current fact into a generic answer.
    q = query
    if {"mcp", "discovery"} <= q:
        # An unsupported operation on a named tool must not fall back to setup advice.
        return set()
    if re.search(r"\b(?:balance|payout|earned|wallet address|private|secret|unpublished|hidden prompts|won|winner|top|best|accepted|approved|rejected|caused)\b|https?://", question, re.I):
        return set()
    if "signal" in q and q & {"find", "look"} and "id" in q and "where" in question.lower():
        return {"explorer"}
    if {"ask", "miner", "intent"} <= q and q & {"pick", "choose", "specify", "know"}:
        return {"engine"}
    if q & {"latest", "today", "yesterday", "current"}:
        return set()
    if q & {"consensus", "bft", "quorum"} and q & {"threshold", "reduced", "rounds", "signatures"} and not q & {"governance", "veto", "proposal", "deviation"}:
        return {"consensus", "threshold"}
    if q & {"family", "prefix"} and q & {"evaluator", "adapter", "wasm"}:
        return {"evaluator", "intent", "family"}
    if "miner" in q and q & {"yaml", "endpoint", "host", "url", "price", "intent"} and q & {"update", "change", "moving", "replace"}:
        return {"update", "miner", "yaml"}
    if q & {"parsed", "result"} and q & {"v2", "field", "shape", "raw", "response", "reply"}:
        return {"result", "shape"}
    if re.search(r"\b(?:invalid_params|no_compatible_miner)\b", question, re.I):
        return {"engine", "errors"}
    if q & {"response", "output", "yaml", "mapping"} and q & {"path", "nested", "convert", "conversion", "units"}:
        return {"intent", "mapping"}
    if {"contract", "job"} <= q and q & {"refund", "failed", "failure", "callback"}:
        return {"job", "callback"}
    if {"miner", "intent"} <= q and q & {"validate", "initial", "passes", "activation"}:
        return {"validate", "miner"}
    if "miner" in q and q & {"request", "ask", "call"} and q & {"straight", "directly", "same", "fallback"}:
        return {"same", "miner"}
    if re.search(r"\b\d+\b", question):
        return set()
    if re.search(r"\bwho (?:are you|am i (?:talking|speaking|chatting) (?:to|with))\b", question, re.I):
        return {"you"}
    if "alexandria" in q and q & {"ecosystem", "network", "layer", "product", "telegraph", "mean", "name", "refer", "purpose"}:
        return {"alexandria"}
    if "yaml" in q:
        if q & {"key", "auth", "password", "token"}:
            return set()
        if q & {"validate", "check", "test", "preflight", "try", "respond"}:
            return {"check", "yaml"}
        if q & {"registry", "file", "find", "config", "describe", "setup", "purpose"}:
            return {"miner", "yaml"}
    if "mcp" in q and q & {"miner", "intent", "ranking"} and q & {"browse", "list", "lists", "search", "find"}:
        return {"mcp", "discovery"}
    if "signal" in q and q & {"find", "browse", "look", "ranking", "leaderboard", "explorer"}:
        return {"explorer"}
    if "miner" in q and q & {"scoreboard", "leaderboard", "ranking"}:
        return {"miner", "ranking"}
    if {"miner", "evaluator"} <= q and q & {"role", "difference", "responsible"}:
        return {"miner", "evaluator", "difference"}
    if "intent" in q and q & {"params", "field", "schema", "inputs", "outputs"}:
        return {"intent", "schema"}
    if "intent" in q and q & {"definition", "mean", "question", "questions", "kind", "example", "concept"}:
        return {"intent"}
    if "miner" in q and q & {"ask", "request", "query", "call"} and q & {"name", "choose", "specify", "direct", "specific", "id"}:
        return {"engine"}
    if "miner" in q and q & {"route", "select", "decide"} and q & {"rank", "request", "answer", "intent"}:
        return {"route", "miner"}
    # Use distinctive terms from the same docs for common workflow questions.
    if "x402" in q:
        return {"escrow"} if "escrow" in q else {"x402"}
    if "mcp" in q and q & {"wallet", "key", "client", "connect", "setup"}:
        return {"mcp"}
    if "mcp" in q and q & {"tool", "free", "price", "budget", "ask", "paid", "find", "pay"}:
        return {"mcp", "tool"}
    if "daemon" in q and q & {"engine", "feed", "signal", "request"}:
        return {"daemon"}
    if "websocket" in q or ("signal" in q and q & {"stream", "subscribe", "polling"}):
        return {"websocket"}
    if {"api", "key"} <= q and q & {"wallet", "pay", "account", "auth", "client"}:
        return {"api", "key"}
    if "miner" in q and q & {"bond", "collateral", "stake"}:
        return {"miner", "bond"}
    if "miner" in q and "validate" in q and q & {"pass", "threshold", "questions", "unanswered", "minimum"}:
        return {"validate", "miner"}
    return set()


def _public_record(path, host="devnode.telegraphprotocol.com"):
    conn = http.client.HTTPSConnection(host, timeout=7)
    try:
        conn.request("GET", path)
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("No public record available for this ID.")
        record = json.loads(response.read(300000))
    finally:
        conn.close()
    return record, "https://" + host + path


def _reference(question):
    # Match complete questions and look up the requested field locally.
    # No user text is sent to either reference provider.
    q = " ".join(question.strip().rstrip("?.").split()).casefold()
    ask = r"(?:(?:what|which) is|what's|name|give me) (?:the )?"
    capital = re.fullmatch(ask + r"capital(?: city)? of (?:the )?(.+)", q)
    reverse = re.fullmatch(r"(.+) is the capital(?: city)? of (?:what|which) country", q)
    code_type = r"(two-letter|three-letter|iso 3166-1 alpha-[23]) (?:country )?code"
    code = re.fullmatch(ask + code_type + r" (?:for|of) (?:the )?(.+)", q)
    country = re.fullmatch(r"(?:what|which) country has (?:the )?" + code_type + r" ([a-z]{2,3})", q)
    element = re.fullmatch(r"(?:(?:which|what)|name the) (?:chemical )?element (?:has|with) "
                           r"(?:the )?(atomic number|(?:chemical )?symbol) ([a-z]{1,2}|[1-9]\d{0,2})", q)
    property_of = re.fullmatch(ask + r"(?:atomic number|(?:chemical )?symbol) (?:of|for) ([a-z]+)", q)
    if capital or reverse or code or country:
        info, url = _public_record("/v2/country?format=json&per_page=400", "api.worldbank.org")
        meta, countries = info
        if meta["pages"] != 1 or int(meta["total"]) != len(countries):
            raise ValueError("Incomplete World Bank country list.")
        lookup = capital or reverse or code or country
        term = lookup.groups()[-1]
        if code or country:
            field = "iso2Code" if lookup[1] in ("two-letter", "iso 3166-1 alpha-2") else "id"
            if country and len(term) != (2 if field == "iso2Code" else 3):
                raise ValueError("The code length disagrees with the requested field.")
        key = field if country else "capitalCity" if reverse else "name"
        if key == "name":
            term = {"uk": "united kingdom", "us": "united states", "usa": "united states"}.get(term, term)
        hits = [row for row in countries if row.get("capitalCity") and row.get("name")
                and row[key].casefold() == term]
        if len(hits) != 1:
            raise ValueError("Supply a unique country or capital in the World Bank list.")
        row = hits[0]
        label = row["name"]
        if label in ("United Kingdom", "United States", "Netherlands", "Philippines"):
            label = "the " + label
        if code or country:
            brief = f"The World Bank lists {row[field]} as the code for {label}."
        else:
            brief = f"The World Bank lists {row['capitalCity']} as the capital of {label}."
    elif element or property_of:
        table, url = _public_record("/rest/pug/periodictable/JSON", "pubchem.ncbi.nlm.nih.gov")
        if table["Table"]["Columns"]["Column"][:3] != ["AtomicNumber", "Symbol", "Name"]:
            raise ValueError("Unrecognized periodic table.")
        column = 2 if property_of else 0 if element[1] == "atomic number" else 1
        key = property_of[1] if property_of else element[2]
        hits = [r["Cell"][:3] for r in table["Table"]["Row"] if r["Cell"][column].casefold() == key]
        if len(hits) != 1:
            raise ValueError("Supply a unique element in the PubChem table.")
        number, symbol, name = hits[0]
        brief = f"{name} ({symbol}) has atomic number {number}."
    else:
        raise ValueError("Ask a documented protocol question or a supported reference lookup.")
    if len(brief) > 80:
        raise ValueError("The reference answer would exceed the brief field.")
    return {"answer": brief, "brief": brief, "knowledge_topic": "general", "sources": [url]}


def _evaluator_status(number, *, family_only=False):
    record, url = _public_record(f"/api/wasm/{number}")
    item = record.get("wasm") or {}
    status, stage, family = (item.get(k) or "" for k in ("activation_status", "stage", "intent_id"))
    if (item.get("registration_id") != int(number) or not re.fullmatch(r"[a-z_]{1,32}", status)
            or not re.fullmatch(r"[a-z_]{1,64}", stage) or not re.fullmatch(r"[A-Z0-9_]{1,80}", family)):
        raise ValueError("Incomplete evaluator status.")
    if family_only:
        brief = f"Evaluator {number} covers {family}."
        return {"answer": brief, "brief": brief if len(brief) <= 80 else family,
                "knowledge_topic": "telegraph", "sources": [url]}
    brief = f"Evaluator {number} is {status}."
    return {"answer": f"{brief} Its family is {family}. The node reports the stage {stage}.",
            "brief": brief, "knowledge_topic": "telegraph", "sources": [url]}


def _validation(number, counts=False):
    record, url = _public_record(f"/api/miners/{number}/validation")
    if record.get("registration_id") != int(number) or len(record.get("intents", [])) != 1:
        raise ValueError("Expected one verified miner intent.")
    item = record["intents"][0]
    status = record.get("activation_status")
    if (status, item.get("state")) == ("pending", "queued"):
        detail = "Validation is queued. No result is available yet."
    elif (status, item.get("state")) in {("active", "approved"), ("rejected", "rejected")}:
        asked, answered, graded, passed = (item.get(k) for k in ("asked", "answered", "graded", "passed"))
        if not (all(type(x) is int for x in (asked, answered, graded, passed))
                and 0 <= passed <= graded <= asked and passed <= answered <= asked):
            raise ValueError("Incomplete validation counts.")
        detail = f"It answered {answered} of {asked} questions and passed {passed} of {graded} graded questions."
    else:
        raise ValueError("No supported validation result.")
    brief = f"Miner {number} is {status}."
    answer = f"{brief} {detail}"
    if counts:
        brief = (f"Miner {number} is still queued." if status == "pending" else
                 f"Miner {number} answered {answered} of {asked} and passed {passed} of {graded} graded questions.")
        if len(brief) > 80:
            raise ValueError("Validation counts exceed the brief field.")
    return {"answer": answer, "brief": brief, "knowledge_topic": "telegraph",
            "sources": [url]}


def solve(question=None, **extra):
    if extra or not isinstance(question, str) or not question.strip() or len(question.encode()) > 256:
        raise ValueError("Supply one question of at most 256 UTF-8 bytes.")
    query = _terms(question)
    evaluator = re.search(r"\b(evaluator|adapter)\s+(?:registration\s+)?(?:id\s*[:#]?\s*|#\s*)?([1-9][0-9]{0,9})\b", question, re.I)
    if evaluator and not re.search(r"\b(?:when|why|will)\b", question, re.I):
        remaining = query - {evaluator[1].lower(), evaluator[2], "register", "id", "check", "current",
                             "today", "still", "qualification", "activation", "evaluation"}
        if remaining and remaining <= {"status", "stage", "pending", "active", "approved", "rejected"}:
            return _evaluator_status(evaluator[2])
        if remaining & {"intent", "family"} and remaining <= {"intent", "family", "assigned", "cover", "support", "was"}:
            return _evaluator_status(evaluator[2], family_only=True)
    if evaluator:
        raise ValueError("Ask for the current status or intent family of one public evaluator.")
    match = re.search(r"\bminer\s+(?:(?:registration )?id\s*[:#]?\s*|#\s*)?([1-9][0-9]{0,9})\b", question, re.I)
    if match:
        # Only the explicit public ID goes to the node. Never forward the question.
        remaining = query - {"miner", "register", "id", match[1], "did", "check", "find", "current", "today"}
        if remaining & {"status", "active", "approved", "rejected", "pending", "validate", "pass", "passed", "answer", "answered", "score"} and \
                remaining <= {"status", "active", "approved", "rejected", "pending", "validate", "pass", "answer",
                              "passed", "result", "questions", "answered", "score", "queue", "queued"}:
            return _validation(match[1], bool(remaining & {"questions", "score", "answer", "answered"}))
    # Prefer exact coverage. A lone keyword must be a topic of its own.
    for words in (query, _conversational(query, question)):
        hits = [(len(terms - words), i) for terms, i in _INDEX
                if words and words <= terms and (terms == words or len(words) >= 2)]
        if hits:
            break
    if not hits:
        return _reference(question)
    best = min(hits)[0]
    topics = {i for gap, i in hits if gap == best}
    if len(topics) != 1:
        raise ValueError("Ask about one specific Telegraph feature.")
    _, brief, detail, source = _ARTICLES[topics.pop()]
    return {"answer": f"{brief} {detail}", "brief": brief, "knowledge_topic": "telegraph",
            "sources": [source if source.startswith("https://") else _DOC + source]}
