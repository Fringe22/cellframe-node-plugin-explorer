from price_pulse.price import get_price
from  price_pulse import pair_table
from  workGDB import *


def update_token_prices(gdb):
    for token in pair_table.tokens:
        price_data = get_price(token["ticker"])
        if price_data:
            price_to_usdt = price_data[token["ticker"]]
            gdb.set(token["contract"], {"ticker": token["ticker"],"comment": token["comment"],"price_to_usdt": price_to_usdt})
            return price_data
        else:
            return None

