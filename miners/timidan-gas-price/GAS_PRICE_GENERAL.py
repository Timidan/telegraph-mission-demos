"""Current execution-node gas price suggestion in Gwei."""
from ledger_public import chain_name, quantity, rpc, timestamp

EXAMPLE={"chain":"ethereum"}


def solve(*,chain):
    network=chain_name(chain)
    price,=rpc(network,("eth_gasPrice",))
    gwei=quantity(price)/10**9
    if gwei>100000:
        raise ValueError("Price exceeds registry range.")
    return {"chain":network,"gas_price_gwei":gwei,"as_of":timestamp()}
