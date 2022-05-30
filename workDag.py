import common
from workDatum import *
import subprocess
import workDatum
from CellFrame.Network import Net
from DAP.Crypto import HashFast
from DAP.Core import logIt
from CellFrame.Consensus import DAG
import json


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
        # events = list(net, chain)
        if count == None:
            return "{\"error\":{\"code\":18, \"msg\":\"A request to increase the limited number of events must " \
                      "take into account the number of parameters that sets the number of events displayed.\"}}"
        else:
            # events = common.sorting(list(net, chain), 'date')
            events = list(net, chain)['events']
            if reverse == None:
                events = events
            else:
                events = list(reversed(events))
            lenght = len(events)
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
                    return json.dumps({
                        'net': net,
                        'chain': chain,
                        'events': new_event_list
                    })
                else:
                    return "{\"error\":{\"code\":19, \"msg\":\"The number of displayed events and the page " \
                              "number are incorrectly set, an error occurred, the offset is greater than the number" \
                              " of events. \"}}"
            else:
                return "{\"error\":{\"code\":20, \"msg\":\"There was an error related to the fact that it is " \
                          "required to display more event than there are in the chain or than remain in the " \
                          "chain after the offset.\"}}"


def http_handler_dag_list_count(args):
    val = is_valid_args(args, True)
    if val[0] is False:
        ret_str = json.dumps(val[1])
        return ret_str
    else:
        net = args.get('net')
        chain = args.get('chain')
        dags = list(net, chain)
        return json.dumps(
            {
                'net': net,
                'chain': chain,
                'count': len(dags['events'])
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


def list(net, chain):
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
