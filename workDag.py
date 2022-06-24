import common
from workDatum import *
import subprocess
import workDatum
from CellFrame.Network import Net
from DAP.Crypto import HashFast
from DAP.Core import logIt
from CellFrame.Consensus import DAG
import json, math


def http_handler_dag_list_limited(args):
    val = is_valid_args(args, True)
    if val[0] is False:
        ret_str = json.dumps(val[1])
        return ret_str
    else:
        net = args.get('net')
        chain = args.get('chain')
        count = args.get('count', None)
        page = args.get('page', 1)
        reverse = args.get('reverse', None)
        max_count = common.count_atom(net, chain)
        if reverse is None:
            res = json.dumps(list_dag_offset(net, chain, int(count), int(page)))
        else:
            res = json.dumps(list_dag_offset_reverse(net, chain, int(count), int(page)))
            return res


def http_handler_dag_list_count(args):
    val = is_valid_args(args, True)
    if val[0] is False:
        ret_str = json.dumps(val[1])
        return ret_str
    else:
        net = args.get('net')
        chain = args.get('chain')
        return json.dumps(
            {
                'net': net,
                'chain': chain,
                'count': common.count_atom(net, chain)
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
    max_element = common.count_atom(net, chain_name)
    if max_element <= count:
        res = list_dag_offset(net, chain_name, count, page)
        res['events'] = list(reversed(res['events']))
        return res
    page_end = math.ceil(max_element / count)
    if page == 1 or page == 0:
        #GET end page
        res = list_dag_offset(net, chain_name, count, page_end)
        if res['events'] is None:
            return res
        if len(res['events']) == count or page_end - 1 <= 1:
            res['events'] = list(reversed(res['events']))
            return res
        else:
            delta = count - len(res['events'])
            priv_page = list_dag_offset(net, chain_name, count, page_end - 1)
            for i in range(len(priv_page['events']) - delta, 0):
                del priv_page['events'][i]
            priv_page['events'] = list(reversed(priv_page['events']))
            res['events'].append(priv_page['events'])
            return res
    else:
        tpage = page_end - page
        res = list_dag_offset(net, chain_name, count, tpage)
        if res['events'] is None:
            return res
        delta = (page_end * count) - max_element
        for i in range(len(res['events']) - delta, 0):
            del res['events'][i]
        if tpage - 1 <= 1:
            return res
        tpage2 = list_dag_offset(net, chain_name, count, tpage - 1)
        for i in range(delta, 0):
            del tpage2['events'][i]
        tpage2['events'] = list(reversed(tpage2['events']))
        res['events'].append(tpage2['events'])
        return res


def list_dag_offset(net, chain_name, count, page):
    chain_net = Net.byName(net)
    chain = chain_net.getChainByName(chain_name)
    if chain is None:
        return {
            "error": {
                "code": 23,
                "msg": "Failed to get chain named " + chain_name + "."
            }
        }
    atoms = chain.getAtoms(count, page)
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
        event = DAG.fromAtom(atom[0], atom[1])
        events.append(
            {
                'hash': str(event.hash),
                'date': common.p_dateTimeToDict(event.created)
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
        'created': p_dateTimeToDict(event.created),
        'hashes': links_arr,
        'datum': datum_dict,
        'signs': signs_array
    }
    return dag_event
