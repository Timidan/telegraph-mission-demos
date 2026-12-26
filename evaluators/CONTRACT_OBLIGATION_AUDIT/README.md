# Contract compliance evaluator

Ranks compliance verdicts against a supplied agreement and performance record. It distinguishes an amended deadline from the original due date.

[Registration #1798](https://devnode.telegraphprotocol.com/api/wasm/1798) · [Sepolia transaction](https://sepolia.etherscan.io/tx/0x7501c30ba710d7b92bc76f02b42a5330422e1f9ec7ee51a32ee745aa67d2c577) · [Intent schema](https://devnode.telegraphprotocol.com/engine/v1/intents/CONTRACT_OBLIGATION_AUDIT_GENERAL) · [Adapter download](https://sanctions.eval.timidan.xyz/s2p2/adapters/CONTRACT_OBLIGATION_AUDIT.safetensors)

## Two-minute walkthrough

**1. Read a decision.** Did the supplier satisfy the sole notice obligation?

> Notice was originally due 10 March. Both parties signed an amendment on 6 March extending that deadline to 15 March. The supplier sent the required notice on 13 March.

The expected value for `verdict` is **Compliant**. The competing answer is **Non-compliant**. Use the effective deadline when reviewing whether a notice was late. This example is separate from the held-out benchmark.


On December 26, the live adapter selected Compliant on the public example. The reference supports Compliant. The empty batch returned HTTP 400. The scoring endpoint returned **Non-compliant** (-4.6879), **Compliant** (0.9242). Higher scores win. [Recorded scores](../Telegraph-canonical-replay-26.json) · [Run the comparison on Colab CPU](https://colab.research.google.com/github/Timidan/telegraph-mission-demos/blob/main/evaluators/Telegraph-canonical-replay-26.ipynb)

**2. Check the live record.** On December 26, 2026, Telegraph listed this adapter as **canonical, rank 1** for `CONTRACT_OBLIGATION_AUDIT` on Ethereum Sepolia. The node selected this family’s first canonical adapter at 26/30 against the foundation’s 24/30. Compare the registration’s `wasm_hash` with the Keccak-256 value in [the release evidence](evidence.json). The rank can change as the network evaluates new entries.

**3. Verify a real request.** The [batch endpoint](https://sanctions.eval.timidan.xyz/s2p2/CONTRACT_OBLIGATION_AUDIT/runnable) accepted the kit’s five-token sequence `[1, 100, 200, 300, 2]` on 2026-12-20. It returned HTTP 200 with score bits `0xbf8cb894` (3213670548 as an unsigned integer). The receipt includes the original request, input root and all three model identities. This fixed input checks the execution path. The pairwise comparison below measures answer quality.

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

On 192 held-out preference pairs the adapter ranked the supported answer first 173 times (90.1%), compared with 154 (80.2%) for the unchanged foundation. The adapter fixed 23 mistakes and introduced 4 new mistakes.

The comparison used identical prompts, references, answer pairs and tokenizer for both passes in PyTorch float32. Each answer gets the class-one logit minus the class-zero logit. Only a strictly higher score for the preferred answer counts as correct.

Synthetic clauses and observations exercise the four verdicts in the public schema. Correctness depends on the completeness of the supplied agreement and performance record.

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

The [registered package](https://sanctions.eval.timidan.xyz/s2p2/adapters/CONTRACT_OBLIGATION_AUDIT.safetensors) contains the learned deltas and reward head. Downloading the weights takes 3,162,936 bytes. The direct download and endpoint checks require no payment or wallet signature. Hosted model comparison uses Colab compute. The protocol registration used Sepolia test funds.

| Property | Value |
| --- | --- |
| Version | CONTRACT_OBLIGATION_AUDIT v1 · lora-v2 · judgment |
| Training | 1,152 training pairs, 192 development pairs, up to 2 epochs, learning rate 0.0001, seed 42 |
| Architecture | MiniCheck-DeBERTa-v3-Large, rank 8, alpha 16, query and value projections, 512 tokens |
| SHA-256 | `4a3e58f618b37d8daf9cefe83d0bf32b85609d5818b8d64f880245a0471eee8b` |
| Keccak-256 | `686b7ad93847dbb2a292823ffaf40973bfd8652637b00534fed2df01cc0f1225` |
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
