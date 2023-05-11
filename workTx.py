import DAP
from common import *
from DAP.Core import logIt
from CellFrame.Network import Net
from DAP.Crypto import HashFast
from CellFrame.Consensus import Block, DAG
from CellFrame.Chain import Mempool
import workDatum
import json, math
import cacher


def cache_load(net_name):
    logIt.notice("Relaod cache transactions")
    cache = cacher.Cacher("Transactions_" + net_name)
    net = Net.byName(net_name)
    ledger = net.getLedger()
    count_tx = ledger.countFromTo()
    cache.insert("count", str(count_tx).encode("utf-8"))
    datums_tx = ledger.getTransactions(count_tx, 1, True)
    transactions = []
    if datums_tx is not None:
        for tx in datums_tx:
            inf_tx = info(tx, net, True, True, True, True, True)
            cache.insert(inf_tx['hash'], json.dumps(inf_tx).encode("utf-8"))
            transactions.append(inf_tx)
    transactions = sorting(transactions, 'dateTime')
    cache.insert("transactions", json.dumps(transactions).encode("utf-8"))


def insert_tx_cache(ledger, tx, argv):
    cache = cacher.Cacher("Transactions_" + str(argv))
    txs = json.loads(cache.search("transactions"))
    inf_tx = info(tx, argv, True, True, True, True, True)
    txs.insert(0, inf_tx)
    cache.insert(str(tx.hash), json.dumps(inf_tx).encode("utf-8"))
    cache.insert("count", str(len(txs)).encode("utf-8"))
    txs = sorting(txs, 'dateTime')
    cache.insert("transactions", json.dumps(txs).encode("utf-8"))
    logIt.debug("Insert information about new tx added in ledger to cache", "explorer")



def http_handler_list(args):
    net = args.get('net', None)
    count = args.get('count', None)
    page = args.get('page', 1)
    reverse = args.get('reverse', None)
    if count == None:
        return "{\"error\":{\"code\":15, \"msg\":\"A request to increase the limited number of transactions must " \
                  "take into account the number of parameters that sets the number of transactions displayed.\"}}"
    else:
        cache_enable = DAP.configGetItemDefault("explorer", "cache", "false")
        if cache_enable == "true":
            cache = cacher.Cacher("Transactions_" + net)
            arr = json.loads(cache.search("transactions"))
            offset = int(count) * int(page)
            if int(page) < 2:
                offset = 0
            else:
                offset = int(count) * (int(page) - 1)
            if reverse is None:
                end = offset + int(count)
                tx_list = arr[offset: end]
            else:
                start = len(arr) - offset
                tx_list = arr[start: len(arr)]
                tx_list = reverse(tx_list)
            return json.dumps({'transactions':{'transactions': tx_list}})
        else:
            if reverse is None:
                tx_list = list_tx(net, int(count), None, int(page))
            else:
                tx_list = list_tx(net, int(count), True, int(page))
            ret_str = json.dumps({'transactions': tx_list})
            return ret_str


def http_handler_list_count(args):
    net = args.get('net', None)
    chain_net = Net.byName(net)
    ledger = chain_net.getLedger()
    cache_enable = DAP.configGetItemDefault("explorer", "cache", "false")
    if cache_enable == "false":
        count_tx = ledger.countFromTo()
    else:
        cache = cacher.Cacher("Transactions_" + net)
        count_tx = int(cache.search('count'))
    obj_count = {
        'net': net,
        'countTx': str(count_tx)
    }
    return json.dumps(obj_count)


def http_handler_tx(args):
    val = is_valid_args(args, False, True)
    if val[0] is False:
        ret_str = json.dumps(val[1])
        return ret_str
    else:
        net = args.get('net')
        hash = args.get('hash')
        cache_enable = DAP.configGetItemDefault("explorer", "cache", "false")
        if cache_enable == "true":
            cache = cacher.Cacher("Transactions_"+net)
            data = cache.search(hash)
            if data is None:
                return json.dumps({
                    'error': {
                        'code':31,
                        'msg': "Can't find transaction with hash: "+hash
                    }
                })
            return data.decode("utf-8")
        else:
            return json.dumps(get(net, hash))


def http_handler_tx_validation(args):
    net = args.get('net')
    hash = args.get('hash')
    return json.dumps(get_verifications(net, hash))


def http_handler_tx_list_mempool(args):
    net = args.get('net', None)
    chain_net = Net.byName(net)
    if chain_net is None:
        return ""
    else:
        datums = Mempool.list(chain_net)
        transactions = []
        ledger = chain_net.getLedger()
        for datum in datums:
            if datum.isDatumTX() is True:
                tx = datum.getDatumTX()
                inf_tx = info(tx, chain_net, isToken=True, isIn=True)
                if inf_tx['token']['ticker'] is None:
                    logIt.dap(str(inf_tx['in'][0]['prevHash']))
                    old_tx = ledger.txFindByHash(HashFast.fromString(inf_tx['in'][0]['prevHash']))
                    old_tx = info(old_tx, chain_net, isToken=True)
                    if old_tx['token']['ticker'] is not None:
                        inf_tx['token']['ticker'] = old_tx['token']['ticker']
                transactions.append(inf_tx)
        return json.dumps({'transactions': transactions})


def list_tx(net, count, reverse, page=1, ):
    chain_net = Net.byName(net)
    ledger = chain_net.getLedger()
    transactions = []

    if reverse == None:
        datums_tx = ledger.getTransactions(count, page, True)
    else:
        datums_tx = ledger.getTransactions(count, page, False)
    if datums_tx is None:
        return {"error":{"code":22, "msg":"Failed to get transactions from the specified page."}}
    for datum_tx in datums_tx:
        obj_tx = info(datum_tx, chain_net, isToken=True)
        transactions.append(obj_tx)
    txs = sorting(transactions, 'dateTime')
    if reverse == None:
        txs = txs
    else:
        txs = list(reversed(txs))
    res = {'transactions': txs}
    return res


def info(datum_tx, chain_net, isIn = False, isOut = False, isToken = False, isSign = False, isOutCond = False,):
    logIt.notice("Start geading info about tx: " + str(datum_tx.hash), "explorer")
    ledger = chain_net.getLedger()
    logIt.debug("Get Ledger ... [ok]", "explorer")
    if (isToken is True and 
       isIn is False and
       isOut is False and 
       isSign is False and
       isOutCond is False):
        ticker = ledger.txGetTokenTickerByHash(datum_tx.hash)
        if ticker is not None:
            logIt.notice("TX TICKER FROM LEDGER")
            logIt.notice("TYPE: "+str(type(ticker))+"Value: " + ticker)
            tx_token = {
                'ticker': ticker
            }
        else:
            items = datum_tx.getItems()
            for item in items:
                if str(type(item)) == "<class 'CellFrame.ChainTxToken'>":
                    logIt.notice("TX TICKER FROM TX TOKEN")
                    tx_token = {
                        'ticker': item.ticker
                    }
                if str(type(item)) == "<class 'CellFrame.ChainTxOutExt'>":
                    logIt.notice("TX TICKER FROM OUT EXT")
                    tx_token = {
                        'ticker': item.token
                    }
        transaction = {
            'hash': filter(str(datum_tx.hash), '\u0000'),
            'dateTime': p_dateTimeToDict(datum_tx.dateCreated)
        }
        transaction["token"] = tx_token
        return transaction
    else:
        items = datum_tx.getItems()
        logIt.debug("Get Items ... [ok]", "explorer")
        #ITEMS
        tx_in = []
        tx_out = []
        tx_sig = None
        tx_token = None
        tx_out_cond = None
        tx_out_cond_srvStakeLock = None
        tx_out_ext = []
        for item in items:
            logIt.debug("Type str: "+str(type(item)), "explorer")
            if str(type(item)) == "<class 'CellFrame.ChainTxIn'>":
                tx_in.append({'prevHash': filter(str(item.prevHash), '\u0000'), 'prevIdx': item.prevIdx})
                logIt.debug("Added item [tx_in]", "explorer")
            elif str(type(item)) == "<class 'CellFrame.ChainTxOut'>":
                tx_out.append({'addr': str(item.addr), 'value': item.value.coins})
                logIt.debug("Added item [tx_out]", "explorer")
            elif str(type(item)) == "<class 'CellFrame.ChainTxOutExt'>":
                tx_out_ext.append({
                    'addr': str(item.addr),
                    'token': str(item.token),
                    'value': item.value.coins
                })
                logIt.debug("Added item [tx_out_ext]", "explorer")
            elif str(type(item)) == "<class 'CellFrame.ChainTxSig'>":
                sign = item.sign
                sig_size = item.sigSize
                # pkey = sign.pkey
                tx_sig = {
                    'size': sig_size,
                    'sign': {
                        'type': str(sign.type),
                        'size': sign.size,
                        'pkeyHash': filter(str(sign.pkeyHash), '\u0000')
                    }
                }
                logIt.debug("Added item [tx_sig]", "explorer")
            elif str(type(item)) == "<class 'CellFrame.ChainTxToken'>":
                tx_token = {
                    'ticker': item.ticker,
                    'emissionHash': filter(str(item.tokenEmissionHash), '\u0000'),
                    'emissionChainId': str(item.tokenEmissionChainId)
                }
                logIt.debug("Added item [tx_token]", "explorer")
            elif str(type(item)) == "<class 'CellFrame.ChainTxOutCond'>":
                tx_out_cond = {
                    'expires': p_dateTimeToDict(item.tsExpires),
                    'value': item.value.coins,
                    'type': str(item.typeSubtype)
                }
                logIt.debug("Added item [tx_out_cond]", "explorer")
            elif str(type(item)) == "<class 'CellFrame.ChainTxOutCondSubTypeSrvStakeLock'>":
                tx_out_cond_srvStakeLock = {
                    'unlock': p_dateTimeToDict(item.timeUnlock),
                    'value': item.value.coins,
                    'reivestPercent': str(item.reinvestPercent)
                }
            if tx_token == None:
                ticker = ledger.txGetTokenTickerByHash(datum_tx.hash)
                tx_token = {
                    'ticker': ticker
                }
                logIt.debug("Added token from ledger", "explorer")
    transaction = {
        'hash': filter(str(datum_tx.hash), '\u0000'),
        'dateTime': p_dateTimeToDict(datum_tx.dateCreated)
    }
    if isIn is True:
        transaction['in'] = tx_in
    if isOut is True:
        transaction['out'] = tx_out
        if tx_out_ext is not None:
            transaction["out_ext"] = tx_out_ext
    if isOutCond is True:
        transaction['out_cond'] = tx_out_cond
    if isSign is True:
        transaction['sig'] = tx_sig
    if isToken is True:
        transaction["token"] = tx_token
    if tx_out_cond_srvStakeLock is not None:
        transaction["out_cond_srv_stake_lock"] = tx_out_cond_srvStakeLock
    logIt.debug("Info about tx with hash: "+str(datum_tx.hash)+" [OK]", "explorer")
    return transaction


def get(net, hash):
    chain_net = Net.byName(net)
    if chain_net is None:
        return {"code": 30, "error": "Can't search network with name: " + net}
    ledger = chain_net.getLedger()
    datum_hash = HashFast.fromString(hash)
    if datum_hash is None:
        return {
                    "error": {
                        "code": 21,
                        "msg": "Failed to convert the string representation of the hash '" + str(
                            hash) + "' to an object of type HashFast. The string hash may have been malformed."
                    }
                }
    datum_tx = chain_net.getTxByHash(datum_hash)
    if datum_tx is None:
        datum_tx = ledger.txFindByHash(datum_hash)
        if datum_tx is None:
            return {"code": 20, "error": "Can't items for transaction with hash: " + hash}
    transaction = info(datum_tx, chain_net, True, True, True, True, True)
    return transaction


def get_verifications(net, hash):
    chain_net = Net.byName(net)
    if chain_net is None:
        return {"error": {"code": 29, "msg": "No network found with the name "+net+"."}}
    chain = chain_net.getChainByName("main")
    iter = chain.createAtomItem(False)
    hashFast = HashFast.fromString(hash)
    if hashFast is not None:
        ptr = chain.atomIterGetFirst(iter)
        while ptr[0] is not None or ptr[1] != 0:
            bck = Block.fromAtom(ptr[0], ptr[1])
            datums = bck.datums
            if datums is not None:
                for datum in datums:
                    if datum.isDatumTX():
                        tx = datum.getDatumTX()
                        if tx.hash == hashFast:
                            signs = getSignsDictInArr(bck.signs, chain_net)
                            verify = {
                                "verify": {
                                    "hash": hash,
                                    "verifiers": signs
                                }
                            }
                            return verify
            ptr = chain.atomIterGetNext(iter)
        return {"error": {"code": 28, "msg": "Could not find transaction by hash."}}
    else:
        return {'code': 21, "msg": "The string is not in the correct hash format."}
