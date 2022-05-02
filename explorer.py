from DAP.Core import AppContext, Math, logIt
from DAP.Crypto import HashFast
from DAP.Network import ServerCore, HttpSimple
from CellFrame.Network import Net
from CellFrame.Chain import ChainAddr, Mempool
from CellFrame.Consensus import Block
import subprocess
import json
import datetime

chains_for_net = [
    {
        'net': 'kelvin-testnet',
        'chains':['plasma', 'zerochain']
    },
    {
        'net': 'subzero',
        'chains': ['support', 'zerochain']
    }
]
def parting(xs, parts):
    part_len = ceil(len(xs)/parts)
    return [xs[part_len*k:part_len*(k+1)] for k in range(parts)]

def filter(string, ch):
    str = string.replace(ch, "")
    return str

def MakeTwoDigits(num):
    if num < 10:
        return "0"+str(num)
    else:
        return str(num)

def p_dateTimeToDict(DateTime):
    if type(DateTime) is datetime.datetime:
        obj_date = {'dayWeek': DateTime.weekday(), 'day': MakeTwoDigits(DateTime.day),
                    'month': MakeTwoDigits(DateTime.month), 'year': MakeTwoDigits(DateTime.year),
                    'time': MakeTwoDigits(DateTime.hour)+":"+MakeTwoDigits(DateTime.minute)+":"+MakeTwoDigits(DateTime.second)}
    else:
        pre_parse = DateTime.split(" ")
        if len(pre_parse) == 5:
            k = 0
        else:
            k = 1
        obj_date = {'dayWeek': str(pre_parse[0]), 'day': MakeTwoDigits(int(pre_parse[2 + k])),
                      'month': str(pre_parse[1]), 'year': str(pre_parse[4 + k]),
                      'time': str(pre_parse[3 + k])}
        if obj_date['month'] == 'Jan':
            obj_date['month'] = '01'
        elif obj_date['month'] == 'Feb':
            obj_date['month'] = '02'
        elif obj_date['month'] == 'Mar':
            obj_date['month'] = '03'
        elif obj_date['month'] == 'Apr':
            obj_date['month'] = '04'
        elif obj_date['month'] == 'May':
            obj_date['month'] = '05'
        elif obj_date['month'] == 'June':
            obj_date['month'] = '06'
        elif obj_date['month'] == 'Jun':
            obj_date['month'] = '06'
        elif obj_date['month'] == 'July':
            obj_date['month'] = '07'
        elif obj_date['month'] == 'Jul':
            obj_date['month'] = '07'
        elif obj_date['month'] == 'Aug':
            obj_date['month'] = '08'
        elif obj_date['month'] == 'Sept':
            obj_date['month'] = '09'
        elif obj_date['month'] == 'Sep':
            obj_date['month'] = '09'
        elif obj_date['month'] == 'Oct':
            obj_date['month'] = '10'
        elif obj_date['month'] == 'Nov':
            obj_date['month'] = '11'
        elif obj_date['month'] == 'Dec':
            obj_date['month'] = '12'
        else:
            obj_date['month'] = obj_date['month']
    return obj_date

def sort(data, name_object_dateTime):
    res = sorted(data, key=lambda x: (x[name_object_dateTime]['year'], x[name_object_dateTime]['month'], x[name_object_dateTime]['day'], x[name_object_dateTime]['time']),reverse=True)
    return res

def is_valid_args(args, isChain = False, isHash = False, isAddr = False):
    err = None
    valid = True
    if args.get("net", None) == None:
        err = {"error":{"code":3, "msg":"The chain network with which the work will take place is not specified."}}
        valid = False
    if isChain == True:
        if args.get("chain", None) == None:
            err = {"error":{"code":4, "msg":"The chain is not specified in the network."}}
            valid = False
    if isHash == True:
        if args.get("hash", None) == None:
            err = {"error":{"code":5, "msg":"The hash of the hash is not specified."}}
            valid = False
    if isAddr == True:
        if args.get("addr", None) == None:
            err = {"error": {"code": 6, "msg": "The hash of the addr is not specified."}}
            valid = False
    return (valid, err)

def handler_expl(sh, httpCode):
    pre_args = sh.query.split("&")
    if pre_args[0] == sh.query:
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
    if method is None:
        ret_str = "{\"error\":{\"code\":2, \"msg\":\"The API method to call is not specified.\"}}"
        sh.replyAdd(ret_str.encode('utf-8'))
        httpCode.set(200)
        return
    net = args.get("net", None)
    if method == "dagList":
        chain = args.get("chain", None)
        val = is_valid_args(args, True)
        if val[0] is False:
            ret_str = json.dumps(val[1])
            sh.replyAdd(ret_str.encode('utf-8'))
            httpCode.set(200)
            return
        else:
            res_json = process_dagListInfo(net, chain)
            sh.replyAdd(json.dumps(res_json).encode('utf-8'))
            httpCode.set(200)
            return
    elif method == "blockListCount":
        chain = args.get("chain", None)
        val = is_valid_args(args, True)
        if val[0] is False:
            ret_str = json.dumps(val[1])
            sh.replyAdd(ret_str.encode('utf-8'))
            httpCode.set(200)
            return
        else:
            res_json = process_blockListInfo(net, chain)
            sh.replyAdd(json.dumps({
                'net':net,
                'chain':chain,
                'count':len(res_json['blocks'])
            }).encode('utf-8'))
            httpCode.set(200)
            return
    elif method == "blockListLimited":
        chain = args.get("chain", None)
        val = is_valid_args(args, True)
        if val[0] is False:
            ret_str = json.dumps(val[1])
            sh.replyAdd(ret_str.encode('utf-8'))
            httpCode.set(200)
            return
        else:
            res_json = process_blockListInfo(net, chain)
            blocks = res_json['blocks']
            lenght = len(blocks)
            count = args.get('count', None)
            page = args.get('page', 1)
            reverse = args.get('reverse', None)

            if count == None:
                ret_str = "{\"error\":{\"code\":18, \"msg\":\"A request to increase the limited number of blocks must " \
                          "take into account the number of parameters that sets the number of blocks displayed.\"}}"
            else:
                blocks = sort(blocks, 'date')

                if reverse == None:
                    blocks = blocks
                else:
                    blocks = list(reversed(blocks))
                if int(count) <= lenght:
                    if (int(page) <= 1):
                        offset = 0
                    else:
                        offset = int(count) * (int(page) - 1)
                    if offset < lenght:
                        i_start = offset
                        i_end = i_start + int(count)
                        if i_end > lenght:
                            i_end = lenght
                        new_event_list = []
                        if i_start == i_end:
                            new_event_list.append(blocks[i_start])
                        for i in range(i_start, i_end):
                            new_event_list.append(blocks[i])
                        ret_str = json.dumps({
                            'net': net,
                            'chain': chain,
                            'blocks': new_event_list
                        })
                        sh.replyAdd(ret_str.encode('utf-8'))
                        httpCode.set(200)
                        return
                    else:
                        ret_str = "{\"error\":{\"code\":19, \"msg\":\"The number of displayed blocks and the page " \
                                  "number are incorrectly set, an error occurred, the offset is greater than the number" \
                                  " of blocks. \"}}"
                else:
                    ret_str = "{\"error\":{\"code\":20, \"msg\":\"There was an error related to the fact that it is " \
                              "required to display more event than there are in the chain or than remain in the " \
                              "chain after the offset.\"}}"
            sh.replyAdd(json.dumps(ret_str).encode('utf-8'))
            httpCode.set(200)
            return
    elif method == "block":
        val = is_valid_args(args, True, True)
        if val[0] is False:
            ret_str = json.dumps(val[1])
            sh.replyAdd(ret_str.encode('utf-8'))
            httpCode.set(200)
            return
        else:
            chain = args.get('chain', None)
            hash = args.get('hash', None)
            ret_str = json.dumps(process_blockInfo(net, chain, hash))
    elif method == "dagListCount":
        chain = args.get("chain", None)
        val = is_valid_args(args, True)
        if val[0] is False:
            ret_str = json.dumps(val[1])
            sh.replyAdd(ret_str.encode('utf-8'))
            httpCode.set(200)
            return
        else:
            res_json = process_dagListInfo(net, chain)
            sh.replyAdd(json.dumps({
                'net':net,
                'chain':chain,
                'count':len(res_json['events'])
            }).encode('utf-8'))
            httpCode.set(200)
            return
    elif method == "dagListLimited":
        chain = args.get("chain", None)
        val = is_valid_args(args, True)
        if val[0] is False:
            ret_str = json.dumps(val[1])
            sh.replyAdd(ret_str.encode('utf-8'))
            httpCode.set(200)
            return
        else:
            res_json = process_dagListInfo(net, chain)
            events = res_json['events']
            lenght = len(events)
            count = args.get('count', None)
            page = args.get('page', 1)
            reverse = args.get('reverse', None)

            if count == None:
                ret_str = "{\"error\":{\"code\":18, \"msg\":\"A request to increase the limited number of events must " \
                          "take into account the number of parameters that sets the number of events displayed.\"}}"
            else:
                events = sort(events, 'date')

                if reverse == None:
                    events = events
                else:
                    events = list(reversed(events))
                if int(count) <= lenght:
                    if (int(page) <= 1):
                        offset = 0
                    else:
                        offset = int(count) * (int(page) - 1)
                    if offset < lenght:
                        i_start = offset
                        i_end = i_start + int(count)
                        if i_end > lenght:
                            i_end = lenght
                        new_event_list = []
                        if i_start == i_end:
                            new_event_list.append(events[i_start])
                        for i in range(i_start, i_end):
                            new_event_list.append(events[i])
                        ret_str = json.dumps({
                            'net': net,
                            'chain': chain,
                            'events': new_event_list
                        })
                        sh.replyAdd(ret_str.encode('utf-8'))
                        httpCode.set(200)
                        return
                    else:
                        ret_str = "{\"error\":{\"code\":19, \"msg\":\"The number of displayed events and the page " \
                                  "number are incorrectly set, an error occurred, the offset is greater than the number" \
                                  " of events. \"}}"
                else:
                    ret_str = "{\"error\":{\"code\":20, \"msg\":\"There was an error related to the fact that it is " \
                              "required to display more event than there are in the chain or than remain in the " \
                              "chain after the offset.\"}}"
            sh.replyAdd(json.dumps(ret_str).encode('utf-8'))
            httpCode.set(200)
            return
    elif method == "dag":
        val = is_valid_args(args, True, True)
        if val[0] is False:
            ret_str = json.dumps(val[1])
            sh.replyAdd(ret_str.encode('utf-8'))
            httpCode.set(200)
            return
        else:
            chain = args.get('chain', None)
            hash = args.get('hash', None)
            ret_str = json.dumps(process_dagInfo(net, chain, hash))
    elif method == "txListCount":
        chain_net = Net.byName(net)
        ledger = chain_net.getLedger()
        count_tx = ledger.countFromTo()
        ret_obj = {
            'net': net,
            'countTx': str(count_tx)
        }
        ret_str = json.dumps(ret_obj)
    elif method == "txListLimited":
        count = args.get('count', None)
        page = args.get('page', 1)
        reverse = args.get('reverse', None)
        if count == None:
            ret_str = "{\"error\":{\"code\":15, \"msg\":\"A request to increase the limited number of transactions must " \
                      "take into account the number of parameters that sets the number of transactions displayed.\"}}"
        else:
            #TEST API
            tx_list = process_txListInfo(net, int(count), reverse, int(page), )

            ret_str = json.dumps({'transactions': tx_list})
    elif method == "txListMempool":
        #val = is_valid_args(args, True)
        #if val[0] is False:
        #    ret_str = json.dumps(val[1])
        #    sh.replyAdd(ret_str.encode('utf-8'))
        #    httpCode.set(200)
        #    return
        #else:
        #    chain = args.get('chain', None)
        chain_net = Net.byName(net)
        datums = Mempool.list(chain_net)
        transactions = []
        for datum in datums:
            if datum.isDatumTX():
                datum_tx = datum.getDatumTX()
                chain_net = Net.byName(net)
                tx = parse_datum(datum_tx, chain_net)
                transactions.append(tx)
        ret_str = json.dumps(transactions)
        sh.replyAdd(ret_str.encode('utf-8'))
        httpCode.set(200)
        return

    elif method == "tx":
        val = is_valid_args(args, False, True)
        if val[0] is False:
            ret_str = json.dumps(val[1])
            sh.replyAdd(ret_str.encode('utf-8'))
            httpCode.set(200)
            return
        else:
            hash = args.get('hash')
            tx = process_txInfo(net,hash)
            ret_str = json.dumps(tx[0])
    elif method == "w_addr":
        val = is_valid_args(args, False, False, True)
        if val[0] is False:
            ret_str = json.dumps(val[1])
            sh.replyAdd(ret_str.encode('utf-8'))
            httpCode.set(200)
            return
        else:
            addr = args.get('addr')
            ret_str = json.dumps(process_walletInfo(addr))
    else:
        ret_str = "{\"error\":{\"code\":4, \"msg\":\"The specified "+method+" method is not handled by this API.\"}}"
        sh.replyAdd(ret_str.encode('utf-8'))
        httpCode.set(200)
        return
    sh.replyAdd(ret_str.encode('utf-8'))
    httpCode.set(200)

def getSignsDictInArr(signs, chain_net):
    signs_array = []
    for sig in signs:
        type = sig.type
        print(type)
        pkey_dict = {
            'type': "UNDEFINED",
            'size': 0
        }
        pkey_hash = sig.pkeyHash
        chid = chain_net.id
        addr = ChainAddr.fill(sig.type, pkey_hash, chid)
        sig_dict = {
            'type': str(sig.type),
            'pkey': pkey_dict,
            'pkey_hash': filter(str(pkey_hash), '\u0000'),
            'size': str(sig.size),
            'addr': filter(str(addr), '\u0000')
        }
        signs_array.append(sig_dict)
    return signs_array

def dagListInfo(params, response):
    response.Result = json.dumps(process_dagListInfo(params[0], params[1]))

def process_blockListInfo(net, chain_name):
    chain_net = Net.byName(net)
    chain = chain_net.getChainByName(chain_name)
    iter = chain.createAtomItem(False)
    ptr = chain.atomIterGetFirst(iter)
    blocks = []
    if ptr is not None:
        while ptr[0] is not None:
            bck = Block.fromAtom(ptr[0], ptr[1])
            blocks.append({'hash': str(bck.hash), 'date': p_dateTimeToDict(bck.created)})
            ptr = chain.atomIterGetNext(iter)
        return {"blocks": blocks}
    else:
        return {
            "error": {
                "code": 22,
                "msg": "Failed to get a pointer to the first element in the chain, the chain may be empty."
            }
        }

def parse_datum(datum, chain_net):
    inf_datum_data = None
    if datum.isDatumTX() == True:
        tx = datum.getDatumTX()
        inf_datum_data = {
            'tx': {
                'hash': filter(str(tx.hash), '\u0000')
            }
        }
    if datum.isDatumTokenEmission() == True:
        token_e = datum.getDatumTokenEmission()
        data = None
        if token_e.typeStr == "TOKEN_EMISSION_TYPE_AUTH":
            auth_data = token_e.data
            auth_signs = getSignsDictInArr(auth_data, chain_net)
            data = {
                "auth": auth_signs
            }
        else:
            data = token_e.data
        inf_datum_data = {
            'token_emission': {
                'version': token_e.version,
                'type': token_e.typeStr,
                'ticker': token_e.ticker,
                'addr': filter(str(token_e.addr), '\u0000'),
                'value': token_e.value.coins,
                'data': data
            }
        }
    if datum.isDatumToken() == True:
        token_decl = datum.getDatumToken()
        if token_decl.typeStr == "CF50_DECL":
            inf_datum_data = {
                'token_decl': {
                    'ticker': token_decl.ticker,
                    'type': token_decl.typeStr,
                    'data': {
                        'flags': token_decl.data.flags,
                        'decimals': token_decl.data.decimals,
                        'tsd_token_size': token_decl.data.tsd_total_size
                    }
                }
            }
        else:
            inf_datum_data = {
                'token_decl': {
                    'ticker': token_decl.ticker,
                    'type': token_decl.typeStr,
                    'data': token_decl.data
                }
            }
    datum_dict = {
        'size': datum.getSize(),
        'version': datum.versionStr,
        'created': p_dateTimeToDict(datum.tsCreated),
        'type': datum.getTypeStr(),
        'data': inf_datum_data
    }
    return  datum_dict

def process_blockInfo(net, chain_name, hash):
    chain_net = Net.byName(net)
    chain = chain_net.getChainByName(chain_name)
    iter = chain.createAtomItem(False)
    hashFast = HashFast.fromString(hash)
    if hashFast is not None:
        ptr = chain.atomFindByHash(iter, hashFast)
        bck = Block.fromAtom(ptr[0], ptr[1])
        meta = bck.metaData
        meta_lnk = []
        for el in meta['links']:
            meta_lnk.append(str(el))
        signs = getSignsDictInArr(bck.signs, chain_net)
        datums = bck.datums
        p_datums = []
        for datum in datums:
            p_datums.append(parse_datum(datum, chain_net))
        obj = {
            'version': str(bck.version),
            'cell_id': str(bck.cellId),
            'chain_id': str(bck.chainId),
            'created': p_dateTimeToDict(bck.created),
            'meta': {
                'blockPrevHash': str(meta['blockPrevHash']),
                'blockAnchorHash': str(meta['blockAnchorHash']),
                'merkle': str(meta['merkle']),
                'links': meta_lnk,
                'isGenesis': meta['isGenesis'],
                'nonce': meta['nonce'],
                'nonce2': meta['nonce2']
            },
            'datums': p_datums,
            'signs': signs
        }
        return obj
    else:
        return {'code':21, "msg": "The string is not in the correct hash format."}

def process_dagListInfo(net, chain):
    str_cmd = '/opt/cellframe-node/bin/cellframe-node-cli dag event list -net '+net+' -chain '+chain+' -from events'
    subprocess.run(str_cmd, shell=True, stdout=subprocess.PIPE)
    cli = subprocess.run(str_cmd, shell=True, stdout=subprocess.PIPE)
    pre_parse = str(cli.stdout).split('\\n')
    pre_parse_header = pre_parse[len(pre_parse) - 4].split(":")[0].split(".")
    events = []
    event_0_hash = pre_parse[0].split(":")[0]
    event_0_hash = filter(event_0_hash, '\\t')
    event_0_hash = filter(event_0_hash, "b'")
    event_0_date = p_dateTimeToDict(pre_parse[0].split("=")[1])
    events.append({"hash":event_0_hash, "date": event_0_date});
    for i in range(1, len(pre_parse) - 4):
        event_hash = pre_parse[i].split(":")[0]
        event_hash = filter(event_hash, '\\t')
        event_date = p_dateTimeToDict(pre_parse[i].split("=")[1])
        events.append({"hash":event_hash, "date": event_date});
    events = sort(events, 'date')
    res_obj = {'net': pre_parse_header[0], 'chain': pre_parse_header[1], 'events': events}
    return res_obj

def dagInfo(params, response):
    response.Result = json.dumps(process_dagInfo(params[0], params[1], params[2]))

def process_dagInfo(net, chain_name, hash):
    chain_net = Net.byName(net)
    chain = chain_net.getChainByName(chain_name)
    if chain is None:
        return {
            "error": {
                "code": 23,
                "msg": "Failed to get chain named "+chain_name+"."
            }
        }
    event_hash = HashFast.fromString(hash)
    if event_hash is None:
        return {
            "error": {
                "code": 21,
                "msg": "Failed to convert the string representation of the hash '"+str(hash)+"' to an object of type HashFast. The string hash may have been malformed."
            }
        }
    dag = chain.getDag()
    event = dag.findByHash(event_hash)
    if event == None:
        return {
            "error": {
                "code": 14,
                "msg": "Datum in the network and chain by hash was not found."
            }
        }
    else:
        links = event.links
        links_arr = []
        for link in links:
            links_arr.append(filter(str(link), '\u0000'))
        datum = event.datum
        datum_dict = parse_datum(datum, chain_net)
        signs = event.signs
        signs_array = getSignsDictInArr(signs, chain_net)
        dag_event = {
            'version': event.version,
            'round_id': event.roundId,
            'cell_id': str(event.cellId),
            'chain_id': str(event.chainId),
            'created': p_dateTimeToDict(event.created),
            'hashes': links_arr,
            'datum': datum_dict,
            'signs': signs_array
        }
        return dag_event

def txListInfo(params, response):
    response.Result = json.dumps(process_txListInfo(params[0]))

def parse_datum_tx(datum_tx, chain_net, onlyToken):
    ledger = chain_net.getLedger()
    items = datum_tx.getItems()
    if onlyToken is True:
        obj_out = []
        obj_token = None
        for item in items:
            if str(type(item)) == "<class 'CellFrame.ChainTxOut'>":
                obj_out.append({'addr': str(item.addr), 'value': item.value.coins})
            if str(type(item)) == "<class 'CellFrame.ChainTxToken'>":
                obj_token = {'ticker': item.ticker,
                             'emissionHash': filter(str(item.tokenEmissionHash), '\0000'),
                             'emissionChainId': str(item.tokenEmissionChainId)
                             }
        if obj_token == None:
            tx = chain_net.getTxByHash(datum_tx.hash)
            if tx is not None:
                tx_items = tx.getItems()
                if tx_items is not None:
                    for item in tx_items:
                        if str(type(item)) == "<class 'CellFrame.ChainTxToken'>":
                            obj_token = {'ticker': item.ticker,
                                         'emissionHash': filter(str(item.tokenEmissionHash), '\0000'),
                                         'emissionChainId': str(item.tokenEmissionChainId)
                                         }
        if obj_token == None:
            ticker = ledger.txGetTokenTickerByHash(datum_tx.hash)
            obj_token = {
                'ticker': ticker
            }
        obj_tx = {
            'hash': str(datum_tx.hash),
            'dateTime': p_dateTimeToDict(datum_tx.dateCreated),
            'out': obj_out,
            'token': obj_token
        }
        return obj_tx
    else:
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
            'dateTime': p_dateTimeToDict(datum_tx.dateCreated),
            'in': tx_in,
            'out': tx_out,
            'out_cond': tx_out_cond,
            'sig': tx_sig,
            'token': tx_token
        }
        return transaction

def process_txListInfo(net, count, reverse, page = 1, ):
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
        obj_tx = parse_datum_tx(datum_tx, chain_net, True)
        transactions.append(obj_tx)
    txs = sort(transactions, 'dateTime')
    if reverse == None:
        txs = txs
    else:
        txs = list(reversed(txs))
    res = {'transactions': txs}
    
    return res

def txInfo(params, response):
    res = process_txInfo(params[0], params[1])
    if res[1] is False:
        response.error = json.dumps(res[0])
    else:
        response.Result = json.dumps(res[0])

def process_txInfo(net, hash):
    chain_net = Net.byName(net)
    if chain_net is None:
        return ({"code":30, "error": "Can't search network with name: " + net}, False)
    ledger = chain_net.getLedger()
    datum_hash = HashFast.fromString(hash)
    if datum_hash is None:
        return ({
            "error": {
                "code": 21,
                "msg": "Failed to convert the string representation of the hash '"+str(hash)+"' to an object of type HashFast. The string hash may have been malformed."
            }
        }, False)
    datum_tx =  chain_net.getTxByHash(datum_hash)
    if datum_tx is None:
        datum_tx = ledger.txFindByHash(datum_hash)
        if datum_tx is None:
            return ({"code":20, "error": "Can't items for transaction with hash: "+hash}, False)
    transaction = parse_datum_tx(datum_tx, chain_net, False)
    return (transaction, True)

def walletInfo(params, response):
    response.Result = json.dumps(process_walletInfo(params[0]))

def process_walletInfo(addr_name):
    addr = ChainAddr.fromStr(addr_name)
    if addr is None: 
        return {
            "error": {
                "code": 24,
                "msg": "Failed to get node address from "+addr_name+" string representation."
            }
        }
    net_id = addr.getNetId()
    chain_net = Net.byId(net_id)
    ledger = chain_net.getLedger()
    tokens =  ledger.addrGetTokenTickerAllFast(addr)
    arr_tokens = []
    if len(tokens) > 0:
        for token in tokens:
            balance = ledger.calcBalance(addr, token)
            arr_tokens.append({'token':token, 'coins': balance.coins, 'datoshi':str(balance)})
    res = {'addr': str(addr), "net": chain_net.getName(), "balance": arr_tokens}
    return res

def init():
    sc = ServerCore()
    chx = ChainAddr.fromStr("Rj7J7MiX2bWy8sNyYWQLMM5VpKaY1bzwW3Yo1JLGd5Md1frY8dMWQiW7mdBRncUBnyuaXWnC7bZDTo3R8z71D1LuVbGX1aYzAfncKbaR")
    AppContext.getServer(sc)
    HttpSimple.addProc(sc, "/expl", 96000, handler_expl)
    return 0

