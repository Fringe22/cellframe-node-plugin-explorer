import common
from common import *
from CellFrame.Network import Net
from DAP.Crypto import HashFast
from CellFrame.Consensus import Block
from DAP.Core import logIt
import workDatum
import json, math


def http_handler_block_list(args):
    val = is_valid_args(args, True)
    if val[0] is False:
        ret_str = json.dumps(val[1])
        return ret_str
    else:
        net = args.get('net')
        chain = args.get("chain")
        count = args.get('count', None)
        page = args.get('page', 1)
        reverse = args.get('reverse', None)
        max_count = common.count_atom(net, chain)
        if reverse is None:
            res = json.dumps(list_block_offset(net, chain, int(count), int(page)))
        else:
            res = json.dumps(list_block_offset_reverse(net, chain, int(count), int(page)))
        return res


def http_handler_block_list_count(args):
    val = is_valid_args(args, True)
    if val[0] is False:
        ret_str = json.dumps(val[1])
        return ret_str
    else:
        net = args.get('net')
        chain = args.get("chain")
        return json.dumps({
            'net': net,
            'chain': chain,
            'count': common.count_atom(net, chain)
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


def list_block(net, chain_name):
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


def list_block_offset_reverse(net, chain_name, count, page):
    max_element = common.count_atom(net, chain_name)
    if max_element <= count:
        res = list_block_offset(net, chain_name, count, page)
        if res.get('blocks', None) is None:
            return res
        res['blocks'] = list(reversed(res['blocks']))
        return res
    page_end = math.ceil(max_element / count)
    if page == 1 or page == 0:
        # GET end page
        res = list_block_offset(net, chain_name, count, page_end)
        if res.get('blocks', None) is None:
            return res
        if len(res['blocks']) == count or page_end - 1 < 1:
            res['blocks'] = list(reversed(res['blocks']))
            return res
        else:
            delta = count - len(res['blocks'])
            priv_page = list_block_offset(net, chain_name, count, page_end - 1)
            for i in range(len(priv_page['blocks']) - 1, len(priv_page['blocks']) - delta - 1, -1):
                res['blocks'].append(priv_page['blocks'][i])
            return res
    else:
        tpage = page_end - page
        res = list_block_offset(net, chain_name, count, tpage)
        if res.get('blocks', None) is None:
            return res
        delta = (page_end * count) - max_element
        del res['blocks'][0: delta]
        res['blocks'] = list(reversed(res['blocks']))
        if tpage - 1 <= 1:
            return res
        tpage2 = list_block_offset(net, chain_name, count, tpage - 1)
        del tpage2['blocks'][0:len(tpage2['blocks']) - delta]
        for el in tpage2['blocks']:
            res['blocks'].insert(0, el)
        return res


def list_block_offset(net, chain_name, count, page):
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
    blocks = []
    for atom in atoms:
        block = Block.fromAtom(atom[0], atom[1])
        blocks.append(
            {
                'hash': str(block.hash),
                'date': common.p_dateTimeToDict(block.created)
            }
        )
    blocks = sorting(blocks, 'date')
    res_obj = {'net': str(net), 'chain': chain_name, 'blocks': blocks}
    print(len(res_obj['blocks']))
    return res_obj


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
