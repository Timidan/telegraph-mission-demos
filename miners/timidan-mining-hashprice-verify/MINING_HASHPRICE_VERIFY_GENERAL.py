"""One-block subsidy plus actual fees, normalized to one PH/s for a day."""
from decimal import Decimal
import re
from urllib.request import build_opener
from quote_reads import NoRedirects, fetch

EXAMPLE={"block_height":"900000"}


def solve(*,block_height):
    if not re.fullmatch(r"(0|[1-9]\d{0,8})",str(block_height)) or int(block_height)>100000000:
        raise ValueError("Provide a Bitcoin block height.")
    height=int(block_height)
    api = "https://blockstream.info/api"
    blocks = fetch(f"{api}/blocks/{height}")
    if not isinstance(blocks, list) or not blocks or blocks[0].get("height") != height:
        raise ValueError("Missing block at the requested height.")
    block = blocks[0]
    block_id = block.get("id", "")
    if not re.fullmatch(r"[0-9a-f]{64}", block_id) or type(block.get("difficulty")) not in (int, float):
        raise ValueError("Incomplete block economics.")
    difficulty = Decimal(str(block["difficulty"]))
    # Read just the coinbase, since unrelated transactions can exceed the response cap.
    with build_opener(NoRedirects()).open(f"{api}/block/{block_id}/txid/0", timeout=7) as response:
        txid = response.read(65).decode("ascii")
    if not re.fullmatch(r"[0-9a-f]{64}", txid):
        raise ValueError("Missing coinbase transaction ID.")
    coinbase = fetch(f"{api}/tx/{txid}")
    if not isinstance(coinbase, dict) or coinbase.get("txid") != txid:
        raise ValueError("Missing coinbase transaction.")
    status = coinbase.get("status", {})
    inputs = coinbase.get("vin", [])
    outputs = coinbase.get("vout", [])
    if (status.get("confirmed") is not True or status.get("block_hash") != block_id
            or status.get("block_height") != height or len(inputs) != 1
            or inputs[0].get("is_coinbase") is not True or not outputs
            or any(type(o.get("value")) is not int or o["value"] < 0 for o in outputs)):
        raise ValueError("Cannot verify the block reward.")
    reward = sum(o["value"] for o in outputs)
    if reward < (5000000000 >> (height // 210000)) or not difficulty.is_finite() or difficulty <= 0:
        raise ValueError("Invalid block economics.")
    work=difficulty*(2**32)
    revenue=Decimal(reward)*86400*10**15/work
    if not 1<=revenue<=10**9:
        raise ValueError("Block hashprice is outside the supported range.")
    return dict(block_height=height,hashprice_sats_per_ph_day=float(round(revenue,6)),
                hashrate_eh_s=float(round(work/(600*10**18),6)))
