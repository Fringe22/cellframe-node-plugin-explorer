import DAP
from DAP.Core import AppContext, Math, logIt
from DAP.Network import ServerCore, HttpSimple
from CellFrame.Network import Net
from CellFrame.Chain import ChainAddr, Mempool
from CellFrame import AppCliServer
from apscheduler.schedulers.background import BackgroundScheduler
from price_pulse.price import get_price
from price_pulse import pair_table
from workGDB import *
import common
import workDag
import workTx
import workBlock
import json

scheduler = BackgroundScheduler()
token_prices = GDBTable("token_prices")


class httpHandler:
    class Handler:
        def __init__(self, method, func):
            self.method = method
            self.handler = func

    def __init__(self):
        self.arr = []
    def add(self, method, func):
        self.arr.append(self.Handler(method, func))
    def processor(self, sh, httpCode):
        pre_args = sh.query.split("&")
        if pre_args[0] == sh.query:
            logIt.dap("sh.query is not method")
            ret_str = "Hello world! This is API for blockchain explorer"
            sh.replyAdd(ret_str.encode('utf-8'))
            httpCode.set(200)
            return
        args = dict()
        for item in pre_args:
            tmp = item.split("=")
            args[tmp[0]] = tmp[1]
        method = args.get("method", None)
        ret_str = "Hello world! This is API for blockchain explorer"
        for mth in self.arr:
            if mth.method == method:
                ret_str = mth.handler(args)
                sh.replyAdd(ret_str.encode('utf-8'))
                httpCode.set(200)
                return


# def parting(xs, parts):
#     part_len = ceil(len(xs)/parts)
#     return [xs[part_len*k:part_len*(k+1)] for k in range(parts)]




def walletInfo(args):
    val = common.is_valid_args(args, False, False, True)
    if val[0] is False:
        res = json.dumps(val[1])
    else:
        # ret_str = json.dumps(process_walletInfo(addr))
        addr = ChainAddr.fromStr(args.get('addr'))
        if addr is None:
            return json.dumps({
                "error": {
                    "code": 24,
                    "msg": "Failed to get node address from "+str(args.get('addr'))+" string representation."
                }
            })
        net_id = addr.getNetId()
        chain_net = Net.byId(net_id)
        ledger = chain_net.getLedger()
        tokens = ledger.addrGetTokenTickerAllFast(addr)
        arr_tokens = []
        if len(tokens) > 0:
            for token in tokens:
                balance = ledger.calcBalance(addr, token)
                arr_tokens.append({'token':token, 'coins': balance.coins, 'datoshi':str(balance)})
        res = {'addr': str(addr), "net": chain_net.getName(), "balance": arr_tokens}
        return json.dumps(res)

def update_token_prices():
    results = {}
    for token in pair_table.tokens:
        price_data = get_price(token["ticker"])
        if price_data:
            price_to_usdt = price_data[token["ticker"]]
            token_prices.set(token["contract"], {
                "ticker": token["ticker"],
                "comment": token["comment"],
                "price_to_usdt": price_to_usdt
            })
            results[token["ticker"]] = price_data
        else:
            logIt.notice(f"Token price {token['ticker']} not found.")
    return json.dumps(results)

def get_filtered_prices(args):

    ticker = args.get("ticker")
    min_price = float(args.get("min_price", 0))
    max_price = float(args.get("max_price", float('inf')))


    all_prices = token_prices.group_list()

    filtered_data = [
        token for token in all_prices
        if (ticker is None or token['ticker'] == ticker) and
           min_price <= token['price_to_usdt'] <= max_price
    ]

    return json.dumps(filtered_data)




nets = Net.getNets()
hhttp = httpHandler()
hhttp.add("w_addr", walletInfo)
hhttp.add("dagListCount", workDag.http_handler_dag_list_count)
hhttp.add("dagListLimited", workDag.http_handler_dag_list_limited)
hhttp.add("dag", workDag.http_handler_dag_info)
hhttp.add("txListLimited", workTx.http_handler_list)
hhttp.add("txListMempool", workTx.http_handler_tx_list_mempool)
hhttp.add("txListCount", workTx.http_handler_list_count)
hhttp.add("tx", workTx.http_handler_tx)
hhttp.add("txValidation", workTx.http_handler_tx_validation)
hhttp.add("blockListLimited", workBlock.http_handler_block_list)
hhttp.add("blockListCount", workBlock.http_handler_block_list_count)
hhttp.add("block", workBlock.http_handler_block)
hhttp.add("extractTxBlock", workBlock.http_handler_extract_tx_from_block)
hhttp.add("get_filtered_prices", get_filtered_prices)



def cache_reload(argv, indexStrReply):
    if argv[1] == "reload":
        subargv = argv[2:]
        net = None
        chain = None
        en_tx = False
        for i in range(0, len(subargv)):
            if subargv[i] == "-net":
                net = subargv[i + 1]
            if subargv[i] == "-chain":
                chain = subargv[i + 1]
            if subargv[i] == "-txs":
                en_tx = True

        if en_tx == True:
            workTx.cache_load(net)
            AppCliServer.setReplyText("Cache transactions reload from net "+net, indexStrReply)
        else:
            if chain == "zerochain":
                workDag.load_cache(net, "zerochain")
            elif chain == "main":
                workBlock.load_cache(net, "main")
            else:
                AppCliServer.setReplyText("You have entered an unsupported caching chain.", indexStrReply)
                return
            AppCliServer.setReplyText("Cache reload from net "+net+" chain "+chain, indexStrReply)
    else:
        AppCliServer.setReplyText("Action for command cache_explorer unknown", indexStrReply)


def init():
    cache_enable = DAP.configGetItemDefault("explorer", "cache", "false")
    AppCliServer.cmdItemCreate("cache_explorer", cache_reload, "Work with cache explorer",
   """
    This function is needed to work with the explorer cache.
        reload - reload cache additional options -net <net_name> -chain <chain_name> or -txs
   """)
    scheduler.add_job(update_token_prices, 'interval', minutes=30)
    scheduler.start()
    if cache_enable == "true":
        logIt.notice("Start writing cache")
        for net in nets:
            logIt.notice("Cache load for net: "+str(net))
            workTx.cache_load(str(net))
            chains = net.chains
            for chain in chains:
                name_cs = chain.getCSName()
                if name_cs == "dag_poa":
                    workDag.load_cache(str(net), str(chain))
                    logIt.notice("The initial build of the DAG events cache on the "+str(net)+" network and the "+str(chain)+" chain has been completed.")
                    chain.addAtomNotify(workDag.insert_dag_cache, net)
                elif name_cs == "block_ton":
                    workBlock.load_cache(str(net), str(chain))
                    logIt.notice("The initial build of the blocks cache on the "+str(net)+" network and the primary "+str(chain)+" has been completed.")
                    chain.addAtomNotify(workBlock.insert_block_cache, net)
            ledger = net.getLedger()
            ledger.txAddNotify(workTx.insert_tx_cache, net)
    else:
        logIt.notice("Cache explorer dissabled")
    sc = ServerCore()
    AppContext.getServer(sc)
    HttpSimple.addProc(sc, "/expl", 96000, hhttp.processor)
    return 0
