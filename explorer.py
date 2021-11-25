import API_CellFrame
import subprocess
import json
import datetime

from lazr.restfulclient import _json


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

def dagListInfo(params, response):
    cli = subprocess.run([
        "/opt/cellframe-node/bin/cellframe-node-cli",
        "dag",
        "-net", params[0],
        "-chain", params[1],
        "event", "list", "-from", "events"
    ], stdout=subprocess.PIPE)
    pre_parse = str(cli.stdout).split('\\n')
    print(pre_parse)
    pre_parse_header = pre_parse[0].split(":")[0].split(".")
    print(pre_parse_header)
    events = []
    for i in range(1, len(pre_parse) - 3):
        event_hash = pre_parse[i].split(":")[0]
        event_hash = filter(event_hash, '\\t')
        event_date = p_dateTimeToDict(pre_parse[i].split("=")[1])
        events.append({"hash":event_hash, "date": event_date});
    res_obj = {'net': pre_parse_header[0], 'chain': pre_parse_header[1], 'events': events}
    response.Result = json.dumps(res_obj)
    pass

def dagInfo(params, response):
    cli = subprocess.run([
        "/opt/cellframe-node/bin/cellframe-node-cli",
        "dag",
        "-net", params[0],
        "-chain", params[1],
        "event", "dump", "-event", params[2], "-from", "events"
    ], stdout=subprocess.PIPE)
    pre_parse = str(cli.stdout).split('\\n')
    i = 0
    for e in pre_parse:
        print(str(i)+"= "+e)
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
    response.Result = json.dumps(dag_event)
    pass

def txListInfo(params, response):
    if len(params) == 1:
        cli = subprocess.run([
            "/opt/cellframe-node/bin/cellframe-node-cli",
            "ledger", "tx", "-all", "-net", params[0], "-H", "hex"
        ], stdout=subprocess.PIPE)
    else:
        cli = subprocess.run([
            "/opt/cellframe-node/bin/cellframe-node-cli",
            "ledger", "tx", "-all", "-net", params[0], "-chain", params[1], "-H", "hex"
        ], stdout=subprocess.PIPE)
    chain_net = API_CellFrame.ChainNet.byName(params[0])
    chain =  chain_net.getChainByName(params[1])
    ledger = chain_net.getLedger()
    atom_iter = chain.createAtomItem()
    atom_ptr_and_size = chain.atomIterGetFirst(atom_iter)
    transactions = []
    while atom_ptr_and_size[0] != None and atom_ptr_and_size[1] > 0:
        datums = chain.atomGetDatums(atom_ptr_and_size[0], atom_ptr_and_size[1])
        for datum in datums:
            if datum.isDatumTX():
                datum_tx = datum.getDatumTX()
                transactions.append({'hash': str(datum_tx.hash), 'dateTime': p_dateTimeToDict(datum_tx.dateCreated)})
        atom_ptr_and_size = chain.atomIterGetNext(atom_iter)
    res = {'transactions': transactions}
    response.Result = json.dumps(res)
    pass

def txInfo(params, response):
    cli = subprocess.run([
        "/opt/cellframe-node/bin/cellframe-node-cli", "ledger", "tx", "info",
        "-hash", params[1],
        "-net", params[0]
    ], stdout=subprocess.PIPE)
    response.Result = str(cli.stdout)
    pass

def walletInfo(params, response):
    addr = API_CellFrame.ChainAddr.fromStr(params[0])
    net_id = addr.getNetId()
    chain_net =  API_CellFrame.ChainNet.byId(net_id)
    ledger = chain_net.getLedger()
    tokens =  ledger.addrGetTokenTickerAllFast(addr)
    arr_tokens = []
    if len(tokens) > 0:
        for token in tokens:
            balance = ledger.calcBalance(addr, token)
            arr_tokens.append({'token':token, 'coins': balance[0], 'datoshi':balance[1]})
    res = {'addr': params[0], "net": chain_net.getName(), "balance": arr_tokens}
    response.Result = json.dumps(res)

def init():
    API_CellFrame.JSONRPCRequest.registrationHandler("dagListInfo", dagListInfo)
    API_CellFrame.JSONRPCRequest.registrationHandler("dagInfo", dagInfo)
    API_CellFrame.JSONRPCRequest.registrationHandler("txInfo", txInfo)
    API_CellFrame.JSONRPCRequest.registrationHandler("txListInfo", txListInfo)
    API_CellFrame.JSONRPCRequest.registrationHandler("walletInfo", walletInfo)
    return 0