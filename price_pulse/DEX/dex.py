from DEX.settings import (
                      uni_v2_lp_abi,
                      uni_v2_factory_abi,
                      erc20
)


from DEX.dex_api import Factory, LiquidProviderToken, ERC20


def get_reserve(token_0, token_1, exchange):
    factory = Factory(
            name="Factory",
            provider_url=exchange.url,
            contract_address=exchange.factory(),
            abi=uni_v2_factory_abi
        )

    pair_addr = factory.get_pair(token_0, token_1)

    if pair_addr is None:
        return None, None, None, None

    lp_contract = LiquidProviderToken(
        "LP",
        exchange.url,
        pair_addr,
        uni_v2_lp_abi
    )

    token0 = lp_contract.token0()
    token1 = lp_contract.token1()
    reserve = lp_contract.get_reserve()

    if token0 != token_0:
        reserve_new_0 = reserve[0]
        reserve_new_1 = reserve[1]

        reserve[0] = reserve_new_1
        reserve[1] = reserve_new_0

    return token0, token1, reserve[0], reserve[1]



def max_amount_exchanges_dex(amount_token, tokens, trade,  exchanges):
    max_amount = 0
    exchange_name = None
    for exchange in exchanges:
        factory = Factory(
            name="Factory",
            provider_url=exchange.url,
            contract_address=exchange.factory(),
            abi=uni_v2_factory_abi
        )
        pair = factory.get_pair(tokens[0], tokens[1])
        if pair is None:
            continue

        token0, token1, reserve0, reserve1 = get_reserve(tokens[0], tokens[1], exchange)
        try:
            if trade == 'in' and reserve0 != None:
                amount = exchange.get_amount_out(amount_token, reserve0, reserve1)
            elif trade == 'out' and reserve0 != None:
                amount = exchange.get_amount_out(int(amount_token), int(reserve0), int(reserve1))
            else:
                print("ERROR: trade value is either in or out")
                continue
        except:
            continue
        if amount > max_amount:
            max_amount = amount
            exchange_name = exchange

    token_0 = ERC20("token0",exchange_name.url, tokens[0], erc20)
    token_1 = ERC20("token1", exchange_name.url, tokens[1], erc20)


    decimals0 = token_0.decimals()
    decimals1 = token_1.decimals()


    return max_amount, exchange_name, decimals0, decimals1
