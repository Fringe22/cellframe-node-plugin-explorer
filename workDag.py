import DAP
import common
from workDatum import *
import subprocess
import workDatum
from CellFrame.Network import Net
from DAP.Crypto import HashFast
from DAP.Core import logIt
from CellFrame.Consensus import DAG
import json, math
import cacher
import orjson

def load_cache(net_name, chain_name):
    cache = cacher.Cacher("DAG" + "_" + net_name)
    net = Net.byName(net_name)
    chain = net.getChainByName(chain_name)
    count_events = common.count_atom(net_name, chain_name)
    cache.insert("count", str(count_events).encode("utf-8"))
    atoms = chain.getAtoms(count_events, 1, True)
    dags = []
    if atoms is not None:
        for atom in atoms:
            event = DAG.fromAtom(atom)
            dags.append(
                {
                    'hash': str(event.hash),
                    'date': common.p_dateTimeToDict(event.created)
                })
            inf_dag = orjson.dumps(info(event, net))
            cache.insert(str(event.hash), inf_dag)
    cache.insert("dags", orjson.dumps(dags))


def insert_dag_cache(atom, net):
    cache = cacher.Cacher("DAG"+"_"+str(net))
    dag = DAG.fromAtom(atom)
    inf_dag = orjson.dumps(info(dag, net))
    inf_dag_str = inf_dag.decode('utf-8')
    inf_dag_dict = orjson.loads(inf_dag_str)  
    cache.insert(str(dag.hash), orjson.dumps(inf_dag_dict)) 
    dags = orjson.loads(cache.search('dags'))
    dags.insert(0, 
            {
                'hash': str(dag.hash),
                'date': common.p_dateTimeToDict(dag.created)
            }
    )
    cache.insert('count', str(len(dags)).encode('utf-8'))
    dags = orjson.dumps(dags)
    cache.insert('dags', dags)
    logIt.debug("Finish", "explorer")

def http_handler_dag_list_limited(args):
    val = is_valid_args(args, True)
    if val[0] is False:
        ret_str = orjson.dumps(val[1]).decode('utf-8')
        return ret_str
    else:
        net = args.get('net')
        chain = args.get('chain')
        count = args.get('count', None)
        page = args.get('page', 1)
        reverse = args.get('reverse', None)
        cache_enable = DAP.configGetItemDefault("explorer", "cache", "false")
        if cache_enable == "true":
            cache = cacher.Cacher("DAG"+"_"+net)
            count_in_arr = int(cache.search("count"))
            arr = orjson.loads(cache.search("dags"))
            offset = int(count) * int(page)
            if int(page) < 2:
                offset = 0
            else:
                offset = int(count) * (int(page) - 1)
            if reverse is None:
                end = offset + int(count)
                events = arr[offset: end]
                res_obj = {'net': net, 'chain': chain, 'events': events}
            else:
                start = len(arr) - offset
                if int(page) < 2:
                    start = len(arr) - int(count)
                events = arr[start: len(arr)][::-1]
                res_obj = {'net': net, 'chain': chain, 'events': events}
            return orjson.dumps(res_obj).decode('utf-8')
        else:
            if reverse is None:
                res = orjson.dumps(list_dag_offset(net, chain, int(count), int(page))).decode('utf-8')
            else:
                res = orjson.dumps(list_dag_offset_reverse(net, chain, int(count), int(page))).decode('utf-8')
            return res


def http_handler_dag_list_count(args):
    val = is_valid_args(args, True)
    if val[0] is False:
        ret_str = json.dumps(val[1])
        return ret_str
    else:
        net = args.get('net')
        chain = args.get('chain')
        cache_enable = DAP.configGetItemDefault("explorer", "cache", "false")
        if cache_enable == "true":
            cache = cacher.Cacher("DAG"+"_"+net)
            count = int(cache.search('count'))
        else:
            count = common.count_atom(net, chain)
        return json.dumps(
            {
                'net': net,
                'chain': chain,
                'count': count
            }
        )


def http_handler_dag_info(args):
    val = is_valid_args(args, True, True)
    if val[0] is False:
        ret_str = json.dumps(val[1])
        return ret_str
    else:
        chain = args.get('chain', None)
        hash = args.get('hash', None)
        net = args.get('net', None)
        cache_enable = DAP.configGetItemDefault("explorer", "cache", "false")
        if cache_enable == "true":
            cache = cacher.Cacher("DAG"+"_"+net)
            data = cache.search(hash)
            return data.decode("utf-8")
        else:
            data = get(net, chain, hash)
            return json.dumps(data)


def list_dag(net, chain):
    str_cmd = '/opt/cellframe-node/bin/cellframe-node-cli dag event list -net ' + net + ' -chain ' + chain + ' -from events'
    subprocess.run(str_cmd, shell=True, stdout=subprocess.PIPE)
    cli = subprocess.run(str_cmd, shell=True, stdout=subprocess.PIPE)
    pre_parse = str(cli.stdout).split('\\n')
    pre_parse_header = pre_parse[len(pre_parse) - 4].split(":")[0].split(".")
    events = []
    event_0_hash = pre_parse[0].split(":")[0]
    event_0_hash = common.filter(event_0_hash, '\\t')
    event_0_hash = common.filter(event_0_hash, "b'")
    event_0_date = common.p_dateTimeToDict(pre_parse[0].split("=")[1])
    events.append({"hash": event_0_hash, "date": event_0_date});
    for i in range(1, len(pre_parse) - 4):
        event_hash = pre_parse[i].split(":")[0]
        event_hash = common.filter(event_hash, '\\t')
        event_date = common.p_dateTimeToDict(pre_parse[i].split("=")[1])
        events.append({"hash": event_hash, "date": event_date})
    events = common.sorting(events, 'date')
    res_obj = {'net': pre_parse_header[0], 'chain': pre_parse_header[1], 'events': events}
    return res_obj


def list_dag_offset_reverse(net, chain_name, count, page):
    res = list_dag_offset(net, chain_name, count, page, False)
    if res.get('events', None) is None:
        return res
    res['events'].reverse()
    return res


def list_dag_offset(net, chain_name, count, page, reverse = True):
    chain_net = Net.byName(net)
    chain = chain_net.getChainByName(chain_name)
    if chain is None:
        return {
            "error": {
                "code": 23,
                "msg": "Failed to get chain named " + chain_name + "."
            }
        }
    atoms = chain.getAtoms(count, page, reverse)
    if atoms is None:
        return {
            "error":
                {
                    "code": 20,
                    "msg": "There was an error related to the fact that it is "
                           "required to display more event than there are in the chain or than remain in the "
                           "chain after the offset."
                }
        }
    events = []
    for atom in atoms:
        event = DAG.fromAtom(atom)
        events.append(
            {
                'hash': str(event.hash),
                'date': str(int(round(event.created.timestamp())))
            }
        )
    events = sorting(events, 'date')
    res_obj = {'net': str(net), 'chain': chain_name, 'events': events}
    return res_obj


def get(net, chain_name, hash):
    chain_net = Net.byName(net)
    chain = chain_net.getChainByName(chain_name)
    if chain is None:
        return {
            "error": {
                "code": 23,
                "msg": "Failed to get chain named " + chain_name + "."
            }
        }
    event_hash = HashFast.fromString(hash)
    if event_hash is None:
        return {
            "error": {
                "code": 21,
                "msg": "Failed to convert the string representation of the hash '" + str(
                    hash) + "' to an object of type HashFast. The string hash may have been malformed."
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
        return info(event, chain_net)


def info(event, chain_net):
    links = event.links
    links_arr = []
    for link in links:
        links_arr.append(filter(str(link), '\u0000'))
    datum = event.datum
    datum_dict = workDatum.parse(datum, chain_net)
    signs = event.signs
    signs_array = getSignsDictInArr(signs, chain_net)
    dag_event = {
        'version': event.version,
        'round_id': event.roundId,
        'cell_id': str(event.cellId),
        'chain_id': str(event.chainId),
        'created': str(int(round(event.created.timestamp()))),
        'hashes': links_arr,
        'datum': datum_dict,
        'signs': signs_array
    }
    return dag_event
