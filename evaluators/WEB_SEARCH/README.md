# Web source selection evaluator

Checks whether a one-sentence answer uses current public hours when members have earlier access.

[Registration #1900](https://devnode.telegraphprotocol.com/api/wasm/1900) · [Sepolia transaction](https://sepolia.etherscan.io/tx/0x01d3d73b663a0ee41b5ddfee601fe2397a9c8950bc5c97251da14762e0a6290b) · [Intent schema](https://devnode.telegraphprotocol.com/engine/v1/intents/WEB_SEARCH_GENERAL) · [Adapter download](https://sanctions.eval.timidan.xyz/s2p2/adapters/WEB_SEARCH.safetensors)

## Two-minute walkthrough

**1. Review the reference.** What time does the Ridge museum open to the public on Saturdays?

> The museum’s current visitor page gives public Saturday hours of 10:30 to 17:00. Its member page allows members in from 09:30. The previous summer timetable is archived.

The processed field is `brief`. The schema allows one sentence of up to 80 characters. The supported answer is **The museum opens to the public at 10:30 on Saturdays.** The alternative is **The museum opens to the public at 09:30 on Saturdays.** Early entry at 09:30 is restricted to members. This fictional example is separate from the held-out benchmark.


On December 26, the live adapter selected The museum opens to the public at 10:30 on Saturdays. on the public example. The reference supports The museum opens to the public at 10:30 on Saturdays.. The empty batch returned HTTP 400. The scoring endpoint returned **The museum opens to the public at 10:30 on Saturdays.** (3.5615), **The museum opens to the public at 09:30 on Saturdays.** (-4.3293). Higher scores win. [Recorded scores](../Telegraph-adapters-replay-26.json) · [Run the comparison on Colab CPU](https://colab.research.google.com/github/Timidan/telegraph-mission-demos/blob/main/evaluators/Telegraph-adapters-replay-26.ipynb)

**2. Inspect the evaluation.** Open the registration linked above and compare its `wasm_hash` with the Keccak-256 in [the evidence file](evidence.json). On December 26, 2026, the registry listed registration #1900 as `rejected` on Ethereum Sepolia. On the network’s matched sample the adapter got 28/29 correct against 27/29 for incumbent #964. Promotion required a two-pair lead. This version led by one.

**3. Replay the endpoint check.** The [batch endpoint](https://sanctions.eval.timidan.xyz/s2p2/WEB_SEARCH/runnable) returned HTTP 200 on 2026-12-22 for the kit input `[1, 100, 200, 300, 2]`. The recorded float32 score bits were `0xc00201fb` (3221357051 as an unsigned integer). The input checks the runtime identity. Answer quality is measured separately.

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

On 208 held-out preference pairs the adapter ranked the supported answer first 207 times (99.5%), compared with 163 (78.4%) for the unmodified foundation. On 48 separately authored decisions within this total, the adapter got 47 correct against 40 for the foundation.

Both PyTorch float32 runs used identical prompts, references, candidate answers and tokenizer. Each score is the class-one logit minus the class-zero logit. The preferred answer must score strictly higher to earn credit.

An earlier endpoint check on a different pair returned -3.968 for the preferred answer and -6.969 for the alternative. The supported answer ranked first.

Source currency depends on the supplied capture dates.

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

The [registered artifact](https://sanctions.eval.timidan.xyz/s2p2/adapters/WEB_SEARCH.safetensors) contains the learned deltas and reward head in 3,162,920 bytes. Direct download and endpoint checks require no payment or wallet signature. Hosted comparisons use Colab compute. Registration used Sepolia test funds.

| Property | Value |
| --- | --- |
| Version | WEB_SEARCH v1 · lora-v2 · judgment |
| Training | 1,120 training pairs, 160 development pairs, up to 2 epochs, learning rate 0.0002, seed 42 |
| Architecture | MiniCheck-DeBERTa-v3-Large, rank 8, alpha 16, query and value projections, 512 tokens |
| SHA-256 | `62a0738d4fc751f4f60489e9c753cdd77c4bdec44f1a664100fb2a2b91b76f9e` |
| Keccak-256 | `b683b70d0e33a6cdaf82537afd031d6888d981c03c7dac3c853091aa6ace0d07` |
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
