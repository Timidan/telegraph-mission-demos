# Shelf price evaluator

Checks a shelf price by store and package size, including conversion from cents and separation of checkout discounts.

[Registration #1820](https://devnode.telegraphprotocol.com/api/wasm/1820) · [Sepolia transaction](https://sepolia.etherscan.io/tx/0x59c251080de6debcdc8bbc19c52fd010049a085045f34b9c386d2bdeef6d70df) · [Intent schema](https://devnode.telegraphprotocol.com/engine/v1/intents/LIVE_SHELF_PRICE_GENERAL) · [Adapter download](https://sanctions.eval.timidan.xyz/s2p2/adapters/LIVE_SHELF_PRICE.safetensors)

## Two-minute walkthrough

**1. Review the reference.** What is the regular shelf price in USD for one 750 ml bottle of Reed oil at West Road?

> West Road shelf labels show 465 cents for 750 ml and 530 cents for one litre. A coupon lowers the 750 ml price to 395 cents at checkout. The shopper wants the shelf label before coupons.

The scored field is `price`. The supported answer is **4.65**. The alternative is **3.95**. Use the 750 ml shelf label. Converting 465 cents into dollars gives 4.65. This fictional example is separate from the held-out benchmark.


On December 26, the live adapter selected 4.65 on the public example. The reference supports 4.65. The empty batch returned HTTP 400. The scoring endpoint returned **3.95** (-6.7228), **4.65** (-6.2247). Higher scores win. [Recorded scores](../Telegraph-adapters-replay-26.json) · [Run the comparison on Colab CPU](https://colab.research.google.com/github/Timidan/telegraph-mission-demos/blob/main/evaluators/Telegraph-adapters-replay-26.ipynb)

**2. Inspect the evaluation.** Open the registration linked above and compare its `wasm_hash` with the Keccak-256 in [the evidence file](evidence.json). On December 26, 2026, the registry listed registration #1820 as `rejected` on Ethereum Sepolia. On the network’s matched sample the adapter got 23/24 correct against 22/24 for incumbent #1603. Promotion required a two-pair lead. This version led by one.

**3. Replay the endpoint check.** The [batch endpoint](https://sanctions.eval.timidan.xyz/s2p2/LIVE_SHELF_PRICE/runnable) returned HTTP 200 on 2026-12-21 for the kit input `[1, 100, 200, 300, 2]`. The recorded float32 score bits were `0xbfee9280` (3220083328 as an unsigned integer). The input checks the runtime identity. Answer quality is measured separately.

Open a Google-hosted Colab runtime and upload `review.py` and `evidence.json`. This cell verifies the package, repeats the recorded request and then demonstrates the method error observed on December 26.

~~~python
import json, requests, subprocess, sys
from pathlib import Path

subprocess.run([sys.executable, "review.py"], check=True)
record = json.loads(Path("evidence.json").read_text())
probe = record["probe"]
url = record["endpoint"]
reply = requests.post(url, json=probe["request"], timeout=120)
print(reply.status_code, reply.text)
assert reply.status_code == 200 and reply.json() == probe["response"]

failure = requests.get(url, timeout=30)
print(failure.status_code, failure.text)
assert failure.status_code == 405 and failure.json() == record["method_check"]["response"]
~~~

The second call returns HTTP 405 and `{"error":"POST a batch request"}`. A batch accepts 1–100 token sequences. If another request holds this family, wait for it to finish before retrying a 429.

## Evaluation

On 160 held-out preference pairs the adapter ranked the supported answer first 160 times (100.0%), compared with 156 (97.5%) for the unmodified foundation. The adapter corrected 4 errors and introduced 0 compared with the foundation.

Both PyTorch float32 runs used identical prompts, references, candidate answers and tokenizer. Each score is the class-one logit minus the class-zero logit. The preferred answer must score strictly higher to earn credit.

Store, date, currency and package size need to agree between the offer and reference.

## Reproduce the comparison

For this step, select a Google-hosted Colab GPU runtime. Run this cell from the directory containing both files. It retrieves the pinned [Telegraph kit](https://github.com/telegraphprotocol/telegraph-wasm-baseline/tree/702b82c89e62d7811e9764179a8ab7d2333a083a) and the verified [foundation release](https://github.com/telegraphprotocol/telegraph-foundation/releases/tag/minicheck-deberta-v3-large-512-with-ref-v1-with-training-base). The foundation download includes about 1.7 GB of training weights in addition to the runtime files.

~~~bash
%%bash
set -euo pipefail
mkdir -p kit
curl -fsSL https://github.com/telegraphprotocol/telegraph-wasm-baseline/archive/702b82c89e62d7811e9764179a8ab7d2333a083a.tar.gz | tar -xz -C kit --strip-components=1
python3 -m pip install -r kit/requirements.txt
cd kit
bash scripts/download-foundation.sh foundation --training-base
PYTHONPATH=. python3 ../review.py --compare
~~~

The last line reports correct pairs for the foundation and the adapter on the public illustration. For fresh cases, replace it with `PYTHONPATH=. python3 ../review.py --pairs /content/pairs.jsonl`. Supply one JSON object per line with `prompt`, `reference`, `chosen` and `rejected` strings. Vary the reference and reverse the preference to test whether the ranking follows the evidence. The comparison keeps the text in the hosted runtime.

## Release and costs

The [registered artifact](https://sanctions.eval.timidan.xyz/s2p2/adapters/LIVE_SHELF_PRICE.safetensors) contains the learned deltas and reward head in 3,162,928 bytes. Direct download and endpoint checks require no payment or wallet signature. Hosted comparisons use Colab compute. Registration used Sepolia test funds.

| Property | Value |
| --- | --- |
| Version | LIVE_SHELF_PRICE v1 · lora-v2 · judgment |
| Training | 1,120 training pairs, 160 development pairs, up to 2 epochs, learning rate 0.0002, seed 42 |
| Architecture | MiniCheck-DeBERTa-v3-Large, rank 8, alpha 16, query and value projections, 512 tokens |
| SHA-256 | `785cf22f75431e7cd0e06079c10ea7ef2353ef5a7e581235c3a010866ef44846` |
| Keccak-256 | `b36073c07e178263bd07204fcce524782ce6eb8f9e5880346e1fb570082953f6` |
| Foundation SHA-256 | `ec915083f2861de46875bfafee1a9c93070d81d71a91cb22689a4adb4705b726` |

## Sources and licenses

Telegraph supplies the [MIT-licensed kit](https://github.com/telegraphprotocol/telegraph-wasm-baseline/blob/702b82c89e62d7811e9764179a8ab7d2333a083a/LICENSE) and its reference-aware foundation. The model derives from [MiniCheck-DeBERTa-v3-Large](https://huggingface.co/lytang/MiniCheck-DeBERTa-v3-Large/tree/2f2d01a54fa022a7ffadb76260e1ea8bc88c82bb) by Liyan Tang and the MiniCheck authors, *MiniCheck: Efficient Fact-Checking of LLMs on Grounding Documents* (EMNLP 2024), based on Microsoft DeBERTa-v3-large.

<details>
<summary>Upstream MiniCheck model license (MIT)</summary>

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

</details>
