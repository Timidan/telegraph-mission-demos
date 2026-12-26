"""Read gas prices and verify the chain ID on the same RPC endpoint."""
from datetime import datetime, timezone

import json

import re

from urllib.request import build_opener, HTTPRedirectHandler, Request

CHAINS = {
    "ethereum": (1, "ethereum-rpc.publicnode.com", "ETH"),
    "polygon": (137, "polygon.drpc.org", "POL"),
    "arbitrum": (42161, "arbitrum-one-rpc.publicnode.com", "ETH"),
    "base": (8453, "base-rpc.publicnode.com", "ETH"),
}

NAMES = {"eth":"ethereum", "ethereum mainnet":"ethereum", "polygon pos":"polygon",
         "matic":"polygon", "arb":"arbitrum", "arbitrum one":"arbitrum", "base mainnet":"base"}

def chain_name(text):
    name=" ".join(text.lower().split())
    name=NAMES.get(name,name)
    if name not in CHAINS:
        raise ValueError("Use Ethereum, Polygon PoS, Arbitrum One or Base mainnet.")
    return name

def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")

class DirectOnly(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def read_json(url,body=None):
    req=Request(url,headers={"Accept":"application/json","User-Agent":"LedgerChecks/1.0"})
    if body is not None:
        req.add_header("Content-Type","application/json")
        req.data=json.dumps(body).encode()
    with build_opener(DirectOnly()).open(req,timeout=7) as response:
        data=response.read(1048577)
    if len(data)>1048576:
        raise OSError("Provider response too large.")
    return json.loads(data)

def quantity(value):
    if not isinstance(value,str) or not re.fullmatch("0x[0-9a-fA-F]{1,64}",value):
        raise ValueError("Invalid RPC quantity.")
    return int(value,16)

BLOCK_READS = {
    "ethereum": (1, "eth-mainnet.g.alchemy.com/public"),
    "arbitrum": (42161, "arb-mainnet.g.alchemy.com/public"),
    "optimism": (10, "mainnet.optimism.io"),
    "bsc": (56, "bsc-dataseed.bnbchain.org"),
}

def rpc(chain,*calls,block_read=False):
    if block_read and chain in BLOCK_READS:
        expected,host=BLOCK_READS[chain]
    else:
        expected,host,_=CHAINS[chain]
    batch=[dict(id=n,jsonrpc="2.0",method=method,params=args)
           for n,(method,*args) in enumerate([("eth_chainId",),*calls],1)]
    reply=read_json("https://"+host,batch)
    if not isinstance(reply,list) or len(reply)!=len(batch):
        raise OSError("Provider did not return a full RPC batch.")
    results={}
    for item in reply:
        if (not isinstance(item,dict) or item.get("jsonrpc")!="2.0" or "error" in item
            or "result" not in item or type(item.get("id")) is not int):
            raise OSError("Requested chain data unavailable from the public provider.")
        results[item["id"]]=item["result"]
    if set(results)!=set(range(1,len(batch)+1)) or quantity(results[1])!=expected:
        raise OSError("Unverified RPC request or network.")
    return [results[n] for n in range(2,len(batch)+1)]
