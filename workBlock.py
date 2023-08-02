import time
import DAP
import common
import workTx
from common import *
from CellFrame.Network import Net
from DAP.Crypto import HashFast
from CellFrame.Consensus import Block
from DAP.Core import logIt
import workDatum
import json, math
import cacher
import workTx


def load_cache(net_name, chain_name):
    logIt.notice("Reload cachce main chain")
    cache = cacher.Cacher("Block_" + net_name)
    net = Net.byName(net_name)
    chain = net.getChainByName(chain_name)
    logIt.debug("Blocks get count")
    count = common.count_atom(net_name, chain_name)
    logIt.debug("Blocks in main chain: " + str(count), "explorer")
    cache.insert("count", str(count).encode("utf-8"))
    blocks = []
    atoms = chain.getAtoms(count, 1, True)
    if atoms is not None:
        for atom in atoms:
            bck = Block.fromAtom(atom)
            blocks.append({'hash': str(bck.hash), 'date': p_dateTimeToDict(bck.created)})
            inf_bck = info(bck, net, chain)
            cache.insert(str(bck.hash), json.dumps(inf_bck).encode('utf-8'))
    logIt.debug("Insert blocks with "+str(len(blocks))+" elements")
    cache.insert("blocks", json.dumps(blocks).encode("utf-8"))
    logIt.debug("Reload cache chain "+chain_name+" net "+ net_name+" done", "explorer")


# def insert_block_cache(atom, atom_size, net):
def insert_block_cache(atom, obj):
    cache = cacher.Cacher("Block_" + str(obj[0]))
    block = Block.fromAtom(atom)
    logIt.debug("Added new block in cache", "explorer")
    info_block = info(block, obj[0], obj[1])
    cache.insert(str(block.hash), json.dumps(info_block).encode('utf-8'))
    blocks = json.loads(cache.search('blocks'))
    blocks.insert(0, {'hash': str(block.hash), 'date': p_dateTimeToDict(block.created)})
    cache.insert('blocks', json.dumps(blocks).encode('utf-8'))
    cache.insert('count', str(len(blocks)).encode('utf-8'))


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
        cache_enable = DAP.configGetItemDefault("explorer", "cache", "false")
        if cache_enable == "true":
            cache = cacher.Cacher("Block_" + net)
            arr = json.loads(cache.search("blocks"))
            offset = int(count) * int(page)
            if int(page) < 2:
                offset = 0
            else:
                offset = int(count) * (int(page) - 1)
            if reverse is None:
                end = offset + int(count)
                blocks = arr[offset: end]
                res_obj = {'net': net, 'chain': chain, 'blocks': blocks}
            else:
                start = len(arr) - offset
                if int(page) < 2:
                    start = len(arr) - int(count)
                blocks = arr[start: len(arr)][::-1]
                res_obj = {'net': net, 'chain': chain, 'blocks': blocks}
            return json.dumps(res_obj)
        else:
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
        cache_enable = DAP.configGetItemDefault("explorer", "cache", "false")
        if cache_enable == "false":
            count = common.count_atom(net, chain)
        else:
            cache = cacher.Cacher("Block_" + net)
            count = int(cache.search('count'))
        return json.dumps({
            'net': net,
            'chain': chain,
            'count': count
        })


def http_handler_extract_tx_from_block(args):
    val = is_valid_args(args, True)
    if val[0] is False:
        ret_str = json.dumps(val[1])
        return ret_str
    else:
        net = args.get('net')
        chain = args.get("chain")
        block_hash = args.get('hashBlock', None)
        tx_hash = args.get('hashTx', None)
        if block_hash is None:
            return json.dumps({"code": 25, "msg": "The hash of the block in which to find the transaction "
                                                  "is not specified."})
        if tx_hash is None:
            return json.dumps({"code": 26, "msg": "Transaction hash not specified."})
        return json.dumps(extractTX(net, chain, block_hash, tx_hash))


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
            bck = Block.fromAtom(ptr[0])
            blocks.append({'hash': str(bck.hash), 'date': int(round(bck.created.timestamp()))})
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
    res = list_block_offset(net, chain_name, count, page, False)
    if res.get('blocks', None) is None:
        return res
    res['blocks'].reverse()
    return res


def list_block_offset(net_name, chain_name, count, page, reverse = True):
    chain_net = Net.byName(net_name)
    if chain_net is None:
        return {
                "error": {
                    "code": 24,
                    "msg": "Failed to get net named " +net_name+ "."
                 }
            }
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
    blocks = []
    for atom in atoms:
        block = Block.fromAtom(atom)
        blocks.append(
            {
                'hash': str(block.hash),
                'date': str(int(round((block.created.timestamp()))))
            }
        )
    blocks = sorting(blocks, 'date')
    res_obj = {'net': str(chain_net), 'chain': chain_name, 'blocks': blocks}
    return res_obj


def get(net, chain_name, hash):
    cache_enable = DAP.configGetItemDefault("explorer", "cache", "false")
    hashFast = HashFast.fromString(hash)
    if hashFast is not None:
        if cache_enable == "true":
            cache = cacher.Cacher("Block_"+net)
            data = cache.search(hash)
            return json.loads(data)
        else:
            chain_net = Net.byName(net)
            chain = chain_net.getChainByName(chain_name)
            iter = chain.createAtomIter(False)
            ptr = chain.atomFindByHash(iter, hashFast)
            bck = Block.fromAtom(ptr[0])
            return info(bck, chain_net, chain)
    else:
        return {'code': 21, "msg": "The string is not in the correct hash format."}


def info(block, chain_net, chain = None):
    meta = block.metaData
    meta_lnk = []
    for el in meta['links']:
        meta_lnk.append(str(el))
    logIt.debug("Meta links ok")
    signs = getSignsDictInArr(block.signs, chain_net)
    datums = block.datums
    p_datums = []
    logIt.debug("Reading datums")
    if datums is not None:
        for datum in datums:
            p_datums.append(workDatum.parse(datum, chain_net, chain))
    else:
        logIt.notice("Can't get datums from block: "+str(block.hash))
    obj = {
        'version': str(block.version),
        'cell_id': str(block.cellId),
        'chain_id': str(block.chainId),
        'created': str(int(round(block.created.timestamp()))),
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


def extractTX(net, chain_name, block_hash, tx_hash):
    chain_net = Net.byName(net)
    chain = chain_net.getChainByName(chain_name)
    iter = chain.createAtomItem(False)
    hashFast = HashFast.fromString(block_hash)
    if hashFast is not None:
        ptr = chain.atomFindByHash(iter, hashFast)
        if ptr[0] is not None or ptr[1] != 0:
            bck = Block.fromAtom(ptr[0])
            tx_hf = HashFast.fromString(tx_hash)
            if tx_hf is None:
                return {'code': 21, "msg": "The string is not in the correct hash format."}
            else:
                datums = bck.datums
                for datum in datums:
                    if datum.isDatumTX():
                        tx = datum.getDatumTX()
                        if tx.hash == tx_hf:
                            return workTx.info(tx, chain_net, True, True, True, True, True)
                return {"error": 24, "msg": "The block could not find a transactions with the specified hash."}
        else:
            return {"error": 23, "msg": "Could not find block with hash " + block_hash}
    else:
        return {'code': 21, "msg": "The string is not in the correct hash format."}
    
