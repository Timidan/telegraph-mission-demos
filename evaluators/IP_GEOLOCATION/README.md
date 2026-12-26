# IP latitude evaluator

Checks whether the reported latitude matches a supplied address record. A correct magnitude with an inverted sign puts a location in the wrong hemisphere.

[Registration #1883](https://devnode.telegraphprotocol.com/api/wasm/1883) · [Sepolia transaction](https://sepolia.etherscan.io/tx/0x6d20a2daa5a02429fb091b9abb975e0c664eff188d7887d4969726aeb998da8c) · [Intent schema](https://devnode.telegraphprotocol.com/engine/v1/intents/IP_GEOLOCATION_GENERAL) · [Adapter download](https://sanctions.eval.timidan.xyz/s2p2/adapters/IP_GEOLOCATION.safetensors)

## Two-minute walkthrough

**1. Read a decision.** Which signed latitude belongs to 192.0.2.71 in the June directory?

> This fictional directory lists 192.0.2.71 at 28.6 degrees south and 13.2 degrees east. Its May record is obsolete.

The expected value for `latitude` is **-28.6**. The competing answer is **28.6**. Check the hemisphere before using the coordinate in a regional availability map. This example is separate from the held-out benchmark.


On December 26, the live adapter selected 28.6 on the public example. The reference supports -28.6. The empty batch returned HTTP 400. The scoring endpoint returned **28.6** (4.0248), **-28.6** (3.4709). Higher scores win. [Recorded scores](../Telegraph-canonical-replay-26.json) · [Run the comparison on Colab CPU](https://colab.research.google.com/github/Timidan/telegraph-mission-demos/blob/main/evaluators/Telegraph-canonical-replay-26.ipynb)

**2. Check the live record.** On December 26, 2026, Telegraph listed this adapter as **canonical, rank 1** for `IP_GEOLOCATION` on Ethereum Sepolia. The node recorded 27/28 for this adapter and 25/28 for incumbent #1501. Compare the registration’s `wasm_hash` with the Keccak-256 value in [the release evidence](evidence.json). The rank can change as the network evaluates new entries.

**3. Verify a real request.** The [batch endpoint](https://sanctions.eval.timidan.xyz/s2p2/IP_GEOLOCATION/runnable) accepted the kit’s five-token sequence `[1, 100, 200, 300, 2]` on 2026-12-21. It returned HTTP 200 with score bits `0xbfa23876` (3215079542 as an unsigned integer). The receipt includes the original request, input root and all three model identities. This fixed input checks the execution path. The pairwise comparison below measures answer quality.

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

On 208 held-out preference pairs the adapter ranked the supported answer first 199 times (95.7%), compared with 105 (50.5%) for the unchanged foundation. The total includes 48 independently authored decisions. The adapter got 40 right, compared with 27 for the foundation.

The comparison used identical prompts, references, answer pairs and tokenizer for both passes in PyTorch float32. Each answer gets the class-one logit minus the class-zero logit. Only a strictly higher score for the preferred answer counts as correct.

A separate two-answer endpoint check returned 2.856 for the preferred answer and 0.468 for the alternative. It preferred the supported answer.

The synthetic directory uses controlled records and coordinate conversions. An IP estimate cannot identify the physical position of a user.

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

The [registered package](https://sanctions.eval.timidan.xyz/s2p2/adapters/IP_GEOLOCATION.safetensors) contains the learned deltas and reward head. Downloading the weights takes 3,162,928 bytes. The direct download and endpoint checks require no payment or wallet signature. Hosted model comparison uses Colab compute. The protocol registration used Sepolia test funds.

| Property | Value |
| --- | --- |
| Version | IP_GEOLOCATION v1 · lora-v2 · judgment |
| Training | 1,120 training pairs, 160 development pairs, up to 2 epochs, learning rate 0.0002, seed 42 |
| Architecture | MiniCheck-DeBERTa-v3-Large, rank 8, alpha 16, query and value projections, 512 tokens |
| SHA-256 | `6e6dc7c1c59d1477c99f6ebb297fce35527a61eb0a64e5cdbd196fc6dd6114e9` |
| Keccak-256 | `5aa4056269b2b45b081d7f1aae51ae1facfa52e463c80a142a937b19f3dc2ab8` |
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
