from CEX.GATE.gate_engine import GateGetPair
from DEX import settings
from DEX.dex_api import LiquidProviderToken
from pair_table import pair_name


def get_price(token_name):
    if token_name == "KEL":
        price = get_price_kel()
    else:
        price = get_price_cex(token_name)
    return price

def get_price_cex(token_name):
    try:
        price = GateGetPair(pair_name[token_name]).currency_pair()['asks'][0][0]
        return price
    except KeyError:
        return None

def get_price_kel():
    lp = LiquidProviderToken("lp", settings.PROVIDER_URL["eth"],"0x0f2156FBe6142c72c150d30C2522a5988110B013",settings.uni_v2_lp_abi)
    price =  lp.get_reserve()[1] /lp.get_reserve()[0]
    price_kel_to_eth = "{:.10f}".format(price)
    price = float(get_price_cex("ETH")) * float(price_kel_to_eth)
    return price

