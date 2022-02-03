import API_CellFrame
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

def filter(string, ch):
    str = string.replace(ch, "")
    return str

def p_dateTimeToDict(DateTime):
    if type(DateTime) is datetime.datetime:
        obj_date = {'dayWeek': DateTime.weekday(), 'day': DateTime.day,
                    'month': DateTime.month, 'year': DateTime.year,
                    'time': str(DateTime.hour)+":"+str(DateTime.minute)+":"+str(DateTime.second)}
    else:
        pre_parse = DateTime.split(" ")
        if len(pre_parse) == 5:
            k = 0
        else:
            k = 1
        obj_date = {'dayWeek': str(pre_parse[0]), 'day': str(pre_parse[2 + k]),
                      'month': str(pre_parse[1]), 'year': str(pre_parse[4 + k]),
                      'time': str(pre_parse[3 + k])}
    return obj_date

def sort(data, name_object_dateTime):
    res = sorted(data, key=lambda x: (x[name_object_dateTime]['year'], x[name_object_dateTime]['month'], x[name_object_dateTime]['day'], x[name_object_dateTime]['time']), reverse=False)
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
    elif method == "txList":
        ret_str = json.dumps(process_txListInfo(net))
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

def dagListInfo(params, response):
    response.Result = json.dumps(process_dagListInfo(params[0], params[1]))

def process_dagListInfo(net, chain):
    str_cmd = '/opt/cellframe-node/bin/cellframe-node-cli dag -net '+net+' -chain '+chain+' event list -from events'
    subprocess.run(str_cmd, shell=True, stdout=subprocess.PIPE)
    cli = subprocess.run(str_cmd, shell=True, stdout=subprocess.PIPE)
    pre_parse = str(cli.stdout).split('\\n')
    pre_parse_header = pre_parse[0].split(":")[0].split(".")
    events = []
    for i in range(1, len(pre_parse) - 3):
        event_hash = pre_parse[i].split(":")[0]
        event_hash = filter(event_hash, '\\t')
        event_date = p_dateTimeToDict(pre_parse[i].split("=")[1])
        events.append({"hash":event_hash, "date": event_date});
    res_obj = {'net': pre_parse_header[0], 'chain': pre_parse_header[1], 'events': events}
    return res_obj

def dagInfo(params, response):
    response.Result = json.dumps(process_dagInfo(params[0], params[1], params[2]))

def process_dagInfo(net, chain, hash):
    cmd = "/opt/cellframe-node/bin/cellframe-node-cli dag -net "+net+" -chain "+chain+" event dump -event "+hash+" -from events"
    cli = subprocess.run(cmd, shell=True, stdout=subprocess.PIPE)
    pre_parse = str(cli.stdout).split('\\n')
    i = 0
    for e in pre_parse:
        i+=1
    event = pre_parse[0].split(" ")[1]
    event = filter(event, ":")
    ver_event = filter(pre_parse[1].split(":")[1], " ")
    cell_id = filter(pre_parse[2].split(":")[1], " ")
    chain_id = filter(pre_parse[3].split(":")[1], " ")
    ts_create_tmp = pre_parse[4].split(":")
    ts_create_tmp[1] = ts_create_tmp[1][1:]
    ts_create = p_dateTimeToDict(ts_create_tmp[1]+":"+ts_create_tmp[2]+":"+ts_create_tmp[3])
    links_count = int(pre_parse[6].split(":")[2])
    hashes = []
    if links_count > 0:
        for i in range(1, links_count+1):
            hashes.append(filter(pre_parse[6+i].split(":")[1], " "))
    datum_size = filter(pre_parse[7+links_count].split(":")[2], " ")
    datum_version = filter(pre_parse[8+links_count].split("=")[1], " ")
    datum_type_id = filter(pre_parse[9+links_count].split("=")[1], " ")
    datum_ts_created = p_dateTimeToDict(pre_parse[10+links_count].split("=")[1])
    data_size = pre_parse[12+links_count].split("=")[1]
    count_signs = int(pre_parse[13+links_count].split(":")[2])
    signs=[]
    if count_signs > 0:
        for i in range(1, count_signs + 1):
            t = pre_parse[13+i+links_count].split(":")
            signs.append({'type': filter(t[1].split("\\")[0], " "), 'addr': filter(t[2], " ")})
    dag_event={
        'event': event,
        'version':ver_event,
        'cell_id': cell_id,
        'cain_id': chain_id,
        'created': ts_create,
        'hashes': hashes,
        'datum': {
            'size': datum_size,
            'version': datum_version,
            'type_id': datum_type_id,
            'created': datum_ts_created
        },
        'data_size': data_size,
        'signs': signs
    }
    return dag_event

def txListInfo(params, response):
    response.Result = json.dumps(process_txListInfo(params[0]))

def process_txListInfo(net):
    chain_net = API_CellFrame.ChainNet.byName(net)
    ledger = chain_net.getLedger()
    transactions = []
    for net_name in chains_for_net:
        if net_name['net'] == net:
            for chain_name in net_name['chains']:
                chain =  chain_net.getChainByName(chain_name)
                atom_iter = chain.createAtomItem()
                atom_ptr_and_size = chain.atomIterGetFirst(atom_iter)
                if atom_ptr_and_size == None:
                    return {
                        "error":{
                            "code":7,
                            "msg":"It looks like the "+net+" network is not synchronized new, because the atoms are missing."
                        }
                    }
                while atom_ptr_and_size[0] != None and atom_ptr_and_size[1] > 0:
                    datums = chain.atomGetDatums(atom_ptr_and_size[0], atom_ptr_and_size[1])
                    for datum in datums:
                        if datum.isDatumTX():
                            datum_tx = datum.getDatumTX()
                            items = datum_tx.getItems()
                            obj_token = None
                            obj_out = []
                            for item in items:
                                if str(type(item)) == "<class 'CellFrame.ChainTxOut'>":
                                    obj_out.append({'addr':str(item.addr), 'value':item.value})
                                if str(type(item)) == "<class 'CellFrame.ChainTxToken'>":
                                    obj_token = {'ticker': item.ticker,
                                                 'emissionHash': filter(str(item.tokenEmissionHash), '\0000'),
                                                 'emissionChainId': str(item.tokenEmissionChainId)
                                                 }
                            if obj_token == None:
                                ticker = ledger.txGetTokenTickerByHash(datum_tx.hash)
                                if ticker != None:
                                    obj_token = {
                                        'ticker': ticker
                                    }
                            obj_tx = {
                                'hash': filter(str(datum_tx.hash), '\u0000'),
                                'dateTime': p_dateTimeToDict(datum_tx.dateCreated),
                                # 'out': obj_out,
                                'token': obj_token
                            }
                            append = True
                            for tx in transactions:
                                if tx == obj_tx:
                                    append = False
                                    break
                            if append:
                                transactions.append(obj_tx)
                    atom_ptr_and_size = chain.atomIterGetNext(atom_iter)
    transactions = sort(transactions, 'dateTime')
    res = {'transactions': transactions}
    return res

def txInfo(params, response):
    res = process_txInfo(params[0], params[1])
    if res[1] is False:
        response.error = json.dumps(res[0])
    else:
        response.Result = json.dumps(res[0])

def process_txInfo(net, hash):
    chain_net = API_CellFrame.ChainNet.byName(net)
    if chain_net is None:
        return ({"code":30, "error": "Can't search network with name: " + net}, False)
    ledger = chain_net.getLedger()
    datum_hash = API_CellFrame.ChainHashFast.strToHashFast(hash)
    # datum_tx = ledger.txFindByHash(datum_hash[1])
    datum_tx = chain_net.getTxByHash(datum_hash[1])
    if datum_tx is None:
        return ({"code":20, "error": "Can't items for transaction with hash: "+hash}, False)
    items = datum_tx.getItems()
    tx_in = []
    tx_out = []
    tx_sig = None
    tx_token = None
    for item in items:
        if str(type(item)) == "<class 'CellFrame.ChainTxIn'>":
            tx_in.append({'prevHash':filter(str(item.prevHash), '\u0000'), 'prevIdx': item.prevIdx})
        elif str(type(item)) == "<class 'CellFrame.ChainTxOut'>":
            tx_out.append({'addr': str(item.addr), 'value': API_CellFrame.ChainCommon.balanceToCoins(item.value)})
        elif str(type(item)) == "<class 'CellFrame.ChainTxSig'>":
            sign = item.sign
            sig_size = item.sigSize
            # pkey = sign.pkey
            tx_sig = {
                'size':sig_size,
                'sign':{
                    'type':str(sign.type),
                    'size':sign.size,
                    # 'pkey':{
                        # 'type': str(pkey.type),
                        # 'hash': filter(str(pkey.hash), '\u0000')
                    # }
                    'pkeyHash':filter(str(sign.pkeyHash), '\u0000')
                }
            }
        elif str(type(item)) == "<class 'CellFrame.ChainTxToken'>":
            tx_token = {
                'ticker':item.ticker,
                'emissionHash': filter(str(item.tokenEmissionHash), '\u0000'),
                'emissionChainId': str(item.tokenEmissionChainId)
            }
        if tx_token == None:
            ticker = ledger.txGetTokenTickerByHash(datum_hash[1])
            tx_token = {
                'ticker': ticker
            }
            # tx_item.append({})
        # else:
    transaction = {
        'hash': filter(str(datum_tx.hash), '\u0000'),
        'dateTime': p_dateTimeToDict(datum_tx.dateCreated),
        'in': tx_in,
        'out': tx_out,
        'sig': tx_sig,
        'token': tx_token
    }
    return (transaction, True)

def walletInfo(params, response):
    response.Result = json.dumps(process_walletInfo(params[0]))

def process_walletInfo(addr):
    addr = API_CellFrame.ChainAddr.fromStr(addr)
    net_id = addr.getNetId()
    chain_net =  API_CellFrame.ChainNet.byId(net_id)
    ledger = chain_net.getLedger()
    tokens =  ledger.addrGetTokenTickerAllFast(addr)
    arr_tokens = []
    if len(tokens) > 0:
        for token in tokens:
            balance = ledger.calcBalance(addr, token)
            arr_tokens.append({'token':token, 'coins': balance[0], 'datoshi':balance[1]})
    res = {'addr': addr, "net": chain_net.getName(), "balance": arr_tokens}
    return res

def init():
    sc = API_CellFrame.ServerCore()
    API_CellFrame.AppContext.getServer(sc)
    API_CellFrame.HttpSimple.addProc(sc, "/expl", 56000, handler_expl)
    #API_CellFrame.JSONRPCRequest.registrationHandler("dagListInfo", dagListInfo)
    #API_CellFrame.JSONRPCRequest.registrationHandler("dagInfo", dagInfo)
    #API_CellFrame.JSONRPCRequest.registrationHandler("txInfo", txInfo)
    #API_CellFrame.JSONRPCRequest.registrationHandler("txListInfo", txListInfo)
    #API_CellFrame.JSONRPCRequest.registrationHandler("walletInfo", walletInfo)
    return 0
