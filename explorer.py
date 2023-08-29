import DAP
from DAP.Core import AppContext, Math, logIt
from DAP.Network import ServerCore, HttpSimple
from CellFrame.Network import Net
from CellFrame.Chain import ChainAddr, Mempool
from CellFrame import AppCliServer
from cfhelpers.cellframenet import WalletInfo
from cfhelpers.helpers import json_dump
import common
import workDag
import workTx
import workBlock
from urllib.parse import parse_qs




def http_hundler(http, code):
    api_methods = {
                "w_addr": total_balance,
                "dagListCount": workDag.http_handler_dag_list_count,
                "dagListLimited": workDag.http_handler_dag_list_limited,
                "dag": workDag.http_handler_dag_info,
                "txListLimited": workTx.http_handler_list,
                "txListMempool": workTx.http_handler_tx_list_mempool,
                "txListCount": workTx.http_handler_list_count,
                "tx": workTx.http_handler_tx,
                "txValidation": workTx.http_handler_tx_validation,
                "blockListLimited": workBlock.http_handler_block_list,
                "blockListCount": workBlock.http_handler_block_list_count,
                "block": workBlock.http_handler_block,
                "extractTxBlock": workBlock.http_handler_extract_tx_from_block
            }

    query = parse_qs(http.query)
    if not query or "method" not in query.keys():
        http.replyAdd(json.dumps("Hello world! This is API for staking service"))
        code.set(200)
        return

    method = query["method"][0]

    if method not in api_methods.keys():
        http.replyAdd(json_dump({"error": "API method not defined", "code": 2}))
        code.set(200)
        return

    res, rcode = api_methods[method](query)
    http.replyAdd(json_dump(res))
    code.set(rcode)


def total_balance(args):
    wallet_info = WalletInfo(args.get('addr'))
    return wallet_info.total_balance(args)


nets = Net.getNets()


def cache_reload(argv, indexStrReply):
    if argv[1] is "reload":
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
