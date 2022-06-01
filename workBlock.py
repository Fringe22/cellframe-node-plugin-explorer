from common import *
from CellFrame.Network import Net
from DAP.Crypto import HashFast
from CellFrame.Consensus import Block
from DAP.Core import logIt
import workDatum
import json


def http_handler_block_list(args):
    val = is_valid_args(args, True)
    if val[0] is False:
        ret_str = json.dumps(val[1])
        return ret_str
    else:
        net = args.get('net')
        chain = args.get("chain")
        blocks = list(net, chain)
    #             res_json = process_blockListInfo(net, chain)
    #             blocks = res_json['blocks']
        lenght = len(blocks['blocks'])
        count = args.get('count', None)
        page = args.get('page', 1)
        reverse = args.get('reverse', None)
        if count == None:
            return "{\"error\":{\"code\":18, \"msg\":\"A request to increase the limited number of blocks must " \
                      "take into account the number of parameters that sets the number of blocks displayed.\"}}"
        else:
            blocks = sorting(blocks['blocks'], 'date')
            if reverse == None:
                blocks = blocks
            else:
                blocks = reversed(blocks)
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
                    return json.dumps({
                        'net': net,
                        'chain': chain,
                        'blocks': new_event_list
                    })
                else:
                    return "{\"error\":{\"code\":19, \"msg\":\"The number of displayed blocks and the page " \
                              "number are incorrectly set, an error occurred, the offset is greater than the number" \
                              " of blocks. \"}}"
            else:
                return "{\"error\":{\"code\":20, \"msg\":\"There was an error related to the fact that it is " \
                          "required to display more event than there are in the chain or than remain in the " \
                          "chain after the offset.\"}}"


def http_handler_block_list_count(args):
    val = is_valid_args(args, True)
    if val[0] is False:
        ret_str = json.dumps(val[1])
        return ret_str
    else:
        net = args.get('net')
        chain = args.get("chain")
        blocks = list(net, chain)
        return json.dumps({
            'net': net,
            'chain': chain,
            'count': len(blocks['blocks'])
        })



def http_handler_block(args):
    val = is_valid_args(args, True, True)
    if val[0] is False:
        ret_str = json.dumps(val[1])
        return ret_str
    else:
        net = args.get('net', None)
        chain = args.get('chain', None)
        hash = args.get('hash', None)
        block = get(net, chain, hash)
        return json.dumps(block)


def list(net, chain_name):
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


def get(net, chain_name, hash):
    chain_net = Net.byName(net)
    chain = chain_net.getChainByName(chain_name)
    iter = chain.createAtomItem(False)
    hashFast = HashFast.fromString(hash)
    if hashFast is not None:
        ptr = chain.atomFindByHash(iter, hashFast)
        bck = Block.fromAtom(ptr[0], ptr[1])
        return info(bck, chain_net)
    else:
        return {'code': 21, "msg": "The string is not in the correct hash format."}


def info(block, chain_net):
    meta = block.metaData
    meta_lnk = []
    for el in meta['links']:
        meta_lnk.append(str(el))
    signs = getSignsDictInArr(block.signs, chain_net)
    datums = block.datums
    p_datums = []
    for datum in datums:
        p_datums.append(workDatum.parse(datum, chain_net))
    obj = {
        'version': str(block.version),
        'cell_id': str(block.cellId),
        'chain_id': str(block.chainId),
        'created': p_dateTimeToDict(block.created),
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