from common import *
from DAP.Core import logIt
from CellFrame.Network import Net
from DAP.Crypto import HashFast
from CellFrame.Consensus import Block, DAG
from CellFrame.Chain import Mempool
import workDatum
import json, math


def http_handler_list(args):
    net = args.get('net', None)
    count = args.get('count', None)
    page = args.get('page', 1)
    reverse = args.get('reverse', None)
    if count == None:
        return "{\"error\":{\"code\":15, \"msg\":\"A request to increase the limited number of transactions must " \
                  "take into account the number of parameters that sets the number of transactions displayed.\"}}"
    else:
        if reverse is None:
            tx_list = list_tx(net, int(count), None, int(page))
        else:
            tx_list = list_tx_reverse(net, int(count), int(page))
        ret_str = json.dumps({'transactions': tx_list})
        return ret_str


def http_handler_list_count(args):
    net = args.get('net', None)
    chain_net = Net.byName(net)
    ledger = chain_net.getLedger()
    count_tx = ledger.countFromTo()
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


def list_tx_reverse(net, count, page=1):
    logIt.notice("START")
    chain_net = Net.byName(net)
    ledger = chain_net.getLedger()
    max_element = ledger.countFromTo()
    if max_element <= count:
        logIt.notice("COUNT = MAX_ELEMENT")
        res = list_tx(net, count, None, page)
        res['transactions'] = list(reversed(res['transactions']))
        return res
    logIt.notice("STEP 1")
    page_end = math.ceil(max_element / count)
    if page == 1 or page == 0:
        # GET end page
        res = list_tx(net, count, None, page_end)
        if res['transactions'] is None:
            return res
        if len(res['transactions']) == count or page_end - 1 <= 1:
            res['transactions'] = list(reversed(res['transactions']))
            return res
        else:
            delta = count - len(res['transactions'])
            priv_page = list_tx(net, count, None, page_end - 1)
            for i in range(len(priv_page['transactions']) - delta - 1, -1, -1):
                del priv_page['transactions'][i]
            priv_page['transactions'] = list(reversed(priv_page['transactions']))
            res['transactions'].append(priv_page['transactions'])
            return res
    else:
        logIt.notice("WSN")
        tpage = page_end - page
        logIt.notice("WSN1")
        res = list_tx(net, count, None, tpage)
        logIt.notice("WSN2")
        if res['transactions'] is None:
            return res
        delta = (page_end * count) - max_element
        for i in range(len(res['transactions']) - delta - 1, -1, -1):
            del res['transactions'][i]
        if tpage - 1 <= 1:
            return res
        tpage2 = list_tx(net, count, None, tpage - 1)
        for i in range(delta - 1, -1, -1):
            del tpage2['transactions'][i]
        tpage2['transactions'] = list(reversed(tpage2['transactions']))
        res['transactions'].append(tpage2['transactions'])
        return res


def list_tx(net, count, reverse, page=1, ):
    chain_net = Net.byName(net)
    ledger = chain_net.getLedger()
    transactions = []

    if reverse == None:
        datums_tx = ledger.getTransactions(count, page)
    else:
        count_tx = ledger.countFromTo()
        page = count_tx // 100 + 2 - page
        datums_tx = ledger.getTransactions(count, page)
        page = page - 1
        count = count - len(datums_tx)
        if count != 0:
            datums_tx2 = ledger.getTransactions(count, page)
            datums_tx.extend(datums_tx2)
        else:
            datums_tx = datums_tx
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
    ledger = chain_net.getLedger()
    items = datum_tx.getItems()
    #ITEMS
    tx_in = []
    tx_out = []
    tx_sig = None
    tx_token = None
    tx_out_cond = None
    for item in items:
        if str(type(item)) == "<class 'CellFrame.ChainTxIn'>":
            tx_in.append({'prevHash': filter(str(item.prevHash), '\u0000'), 'prevIdx': item.prevIdx})
        elif str(type(item)) == "<class 'CellFrame.ChainTxOut'>":
            tx_out.append({'addr': str(item.addr), 'value': item.value.coins})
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
        elif str(type(item)) == "<class 'CellFrame.ChainTxToken'>":
            tx_token = {
                'ticker': item.ticker,
                'emissionHash': filter(str(item.tokenEmissionHash), '\u0000'),
                'emissionChainId': str(item.tokenEmissionChainId)
            }
        elif str(type(item)) == "<class 'CellFrame.ChainTxOutCond'>":
            tx_out_cond = {
                'expires': p_dateTimeToDict(item.tsExpires),
                'value': item.value.coins,
                'type': str(item.typeSubtype)
            }
        if tx_token == None:
            ticker = ledger.txGetTokenTickerByHash(datum_tx.hash)
            tx_token = {
                'ticker': ticker
            }
    transaction = {
        'hash': filter(str(datum_tx.hash), '\u0000'),
        'dateTime': p_dateTimeToDict(datum_tx.dateCreated)
    }
    if isIn is True:
        transaction['in'] = tx_in
    if isOut is True:
        transaction['out'] = tx_out
    if isOutCond is True:
        transaction['out_cond'] = tx_out_cond
    if isSign is True:
        transaction['sig'] = tx_sig
    if isToken is True:
        transaction["token"] = tx_token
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
            # logIt.notice(str(type(bck)))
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
