from web3 import Web3, HTTPProvider
from web3.middleware import geth_poa_middleware

class Contracts:
    def __init__(self, name, provider_url, contract_address, abi):
        self.name = name
        self.w3 = Web3(HTTPProvider(provider_url, request_kwargs={'timeout': 60}))
        self.w3.middleware_onion.inject(geth_poa_middleware, layer=0)
        self.contract = self.w3.eth.contract(address=contract_address, abi=abi)
        self.contract_address = contract_address
        self.abi = abi
        self.url = provider_url
        self.functions = self.contract.functions  # shortcut

    def send_transaction(self, private_key, transaction):
        signed_txn = self.w3.eth.account.signTransaction(transaction, private_key=private_key)
        tx_hash = self.w3.eth.sendRawTransaction(signed_txn.rawTransaction)
        self.w3.eth.waitForTransactionReceipt(tx_hash)

    def build_transaction(self, private_key, func_name, args):
        pubkey = self.w3.eth.account.from_key(private_key)
        address_from = pubkey.address

        tx = {
            'from': address_from,
            'gasPrice': self.w3.eth.gasPrice,
            'nonce': self.w3.eth.getTransactionCount(address_from)
        }

        if hasattr(self.functions, func_name):
            contract_function = getattr(self.functions, func_name)
            transaction = contract_function(*args).buildTransaction(tx)
        else:
            print(f"Function '{func_name}' not found in the contract.")
        return transaction


class LiquidProviderToken(Contracts):
    def __init__(self, name, provider_url, contract_address, abi):
        super().__init__(name, provider_url, contract_address, abi)
        self._token0 = self.functions.token0().call()
        self._token1 = self.functions.token1().call()
        self._reserve = self.functions.getReserves().call()


    def token0(self):
        return self._token0
    def token1(self):
        return self._token1
    def get_reserve(self):
        return self._reserve
    def get_total_supply(self):
        return self.functions.totalSupply().call()

class ERC20(Contracts):
    def __init__(self, name, provider_url, contract_address, abi):
        super().__init__(name, provider_url, contract_address, abi)
        self._symbol = self.functions.symbol().call()
        self._decimals = self.functions.decimals().call()
    def balance(self, address):
        return self.functions.balanceOf(address).call()

    def ticker(self):
        return self._symbol

    def decimals(self):
        return self._decimals
class Factory(Contracts):
    def get_pair(self, token0, token1):
        pair = self.functions.getPair(token0, token1).call()
        if pair == "0x0000000000000000000000000000000000000000":
            return None
        return pair


class DEX_V2(Contracts):
    def factory(self):
        factory_addr = self.functions.factory().call()
        return factory_addr
    def get_amount_out(self, amount_in, reserve_in, reserve_out):
        return self.functions.getAmountOut(amount_in, reserve_in, reserve_out).call()

    def get_amount_in(self, amount_out, reserve_in, reserve_out):
        return self.functions.getAmountIn(amount_out, reserve_in, reserve_out).call()

