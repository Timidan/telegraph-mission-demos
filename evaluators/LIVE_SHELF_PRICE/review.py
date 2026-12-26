"""Verify a published package or compare a pair on a Google-hosted Colab GPU."""

import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

EVIDENCE = json.loads(Path(__file__).with_name("evidence.json").read_text(encoding="utf-8"))
EXAMPLE = EVIDENCE["public_illustration"]


def compare(package, path):
    import torch
    from float_runtime import train_adapter as kit
    from safetensors.torch import load
    from transformers import AutoModelForSequenceClassification

    rows = kit.read_pairs_jsonl(path) if path else [dict(EXAMPLE, margin=0.0)]
    if not rows or (path and len(rows) != len(path.read_text().splitlines())):
        raise ValueError("Provide one valid preference pair per line")
    base = Path("foundation/training-base")
    kit.verify_training_base(base)
    tokenizer = kit.load_foundation_tokenizer(base)
    kit.check_tokenizer(tokenizer)
    device = "cuda"
    torch.backends.cuda.matmul.allow_tf32 = False
    model = AutoModelForSequenceClassification.from_pretrained(
        base, num_labels=2, torch_dtype=torch.float32, attn_implementation="eager"
    ).to(device).eval()
    model.config.pad_token_id = tokenizer.pad_token_id
    batches = torch.utils.data.DataLoader(rows, batch_size=4, collate_fn=kit.PairCollator(tokenizer, 512))

    def evaluate():
        hits = []
        for batch in batches:
            def reward(side):
                return kit._reward(model, batch[side + "_input_ids"].to(device),
                                   batch[side + "_attention_mask"].to(device))
            gap = reward("chosen") - reward("rejected")
            if not torch.isfinite(gap).all():
                raise ValueError("Nonfinite score")
            hits.extend((gap > 0).tolist())
        return hits

    with torch.no_grad():
        before = evaluate()
        tensors = load(package)
        for index, layer in enumerate(model.deberta.encoder.layer):
            for name in ("query", "value"):
                key = f"lora.{index}.attn.{name}"
                projection = getattr(layer.attention.self, name + "_proj")
                a = tensors[key + ".A"].to(device)
                b = tensors[key + ".B"].to(device)
                projection.weight.add_((a @ b).T, alpha=16 / 8)
        model.classifier.weight.copy_(tensors["head.weight"].T)
        model.classifier.bias.copy_(tensors["head.bias"])
        after = evaluate()
    print("pairs", len(rows), "base", sum(before), "adapter", sum(after))
    print("gained", sum(y and not x for x, y in zip(before, after)),
          "lost", sum(x and not y for x, y in zip(before, after)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, help="Check a downloaded package")
    parser.add_argument("--compare", action="store_true", help="Score the public example on Colab")
    parser.add_argument("--pairs", type=Path, help="Use your own preference pairs on Colab")
    args = parser.parse_args()
    if args.package:
        data = args.package.read_bytes()
    else:
        with urlopen(EVIDENCE["artifact_url"], timeout=90) as response:
            data = response.read(EVIDENCE["bytes"] + 1)
    if hashlib.sha256(data).hexdigest() != EVIDENCE["sha256"]:
        raise SystemExit("Package SHA-256 mismatch")
    print(EVIDENCE["family"], "SHA-256", EVIDENCE["sha256"])
    if args.compare or args.pairs:
        import os
        if not os.environ.get("COLAB_RELEASE_TAG"):
            raise SystemExit("Open a Google-hosted Colab GPU runtime for comparisons.")
        compare(data, args.pairs)
