from web3 import Web3, HTTPProvider
from DEX.dex_api import DEX_V2

with open('DEX/abi_dex/UniswapV2Router.json') as f:
    uni_v2_abi = f.read()

with open('DEX/abi_dex/ERC20.json') as f:
    erc20 = f.read()

with open('DEX/abi_dex/UniswapV2Factory.json') as f:
    uni_v2_factory_abi = f.read()

with open('DEX/abi_dex/UniswapV3Router.json') as f:
    uni_v3_abi = f.read()

with open('DEX/abi_dex/UniswapV2Lp.json') as f:
    uni_v2_lp_abi = f.read()


PROVIDER_URL = {
    "mumbai": "https://polygon-mumbai.g.alchemy.com/v2/YTmO7r3U4yYqWlVmX1XB9iwauMFsMcZS",
    "bsc_test": "https://data-seed-prebsc-1-s1.binance.org:8545/",
    "bsc_main": "https://bsc-dataseed1.binance.org/",
    "eth": "https://mainnet.infura.io/v3/32746458372a430ab30fd0cf2b660a76"
}

w3 = {
    "bsc_test": Web3(HTTPProvider(PROVIDER_URL['bsc_test'], request_kwargs={'timeout': 60})),
    "bsc_main": Web3(HTTPProvider(PROVIDER_URL['bsc_main'], request_kwargs={'timeout': 60})),
    "mumbai": Web3(HTTPProvider(PROVIDER_URL['mumbai'], request_kwargs={'timeout': 60})),
}

