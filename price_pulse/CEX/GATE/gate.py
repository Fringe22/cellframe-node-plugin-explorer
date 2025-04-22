import time
from CEX.GATE.gate_engine import GateMyAccaunt, GateSpotOrders,GateGetMyOrders, GateStpGroup, GateGetPair, GateDeleteMyOrders
from CEX.GATE.settings_gate import keys, secrets

def max_amount_gate(ticker0, ticker1 , amount, trade):
    pair = GateGetPair(ticker0+'_'+ticker1)

    price, received_tokens = None, None

    if trade == 'buy':
        try:
            order_amount = pair.currency_pair()["asks"]
        except :
            pair = GateGetPair(ticker1 + '_' + ticker0)
            order_amount = pair.currency_pair()["asks"]

        for arr in order_amount:
            price = arr[0]
            count = arr[1]
            if (amount/float(price)) <= float(count):
                received_tokens = float(amount) / float(price)
                break

    elif trade == 'sell':
        try:
            order_amount = pair.currency_pair()["bids"]
        except :
            pair = GateGetPair(ticker1 + '_' + ticker0)
            order_amount = pair.currency_pair()["bids"]

        for arr in order_amount:
            price = float(arr[0])
            count = float(arr[1])
            print(amount,price,count)
            if amount * price <= count * price:
                print("heeeeeeeeeee")
                received_tokens = float(amount) * float(price)
                break


    return float(price), float(received_tokens)

def decimal_to_contract(amount, decimals):
    return int(amount * 10 ** decimals)
def open_order(ticker0, ticker1, side, amount, price):
    order = GateSpotOrders(keys, secrets)
    try:
        orders = order.open_order(ticker0 + '_' + ticker1, side, amount, price)
        return orders
    except:
        orders = order.open_order(ticker1 + '_' + ticker0, side, amount, price)
        return orders


def delete_order(order_id):
    order = GateDeleteMyOrders(keys, secrets)
    return order.delete_order(order_id)