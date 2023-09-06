import CellFrame
from CellFrame.Network import Net
from CellFrame.Common import DatumEmission
from DAP import Crypto
from DAP.Crypto import Cert, Sign
from CellFrame.Chain import Mempool, GlobalDB, ChainAddr
from CellFrame.Consensus import DAG, Block
from CellFrame.Common import Datum, DatumTx, TxOut, TxIn, TxToken, TxSig, TxOutCondSubtypeSrvStakeLock, TxInCond
from DAP.Crypto import HashFast
from DAP.Core import logIt
import DAP
from helpers import json_dump, json_load
import datetime
import subprocess


class Cacher:
    def __init__(self, name, consensus):
        self.name = name
        self.items = {}
        self.group = "local." + self.name + ".explorer.cacher"
        self.consensus = consensus

    def insert(self, key, data):
        logIt.debug("Added value with key:" + key + " in group: " + self.group, "explorer")
        GlobalDB.set(key, self.group, data)

    def search(self, key):
        return GlobalDB.get(key, self.group)

    def remove(self, key):
        GlobalDB.delete(key, self.group)



class Common:
    def __init__(self, net_name, chain_name):
        self.chain_net = Net.byName(net_name)
        self.chain = self.chain_net.getChainByName(chain_name)
        self.chain_id = self.chain_net.id

    def filter(self, string, ch):
        string_filter = string.replace(ch, "")
        return string_filter

    def MakeTwoDigits(self, num):
        if num < 10:
            return "0" + str(num)
        else:
            return str(num)

    def p_dateTimeToDict(self, DateTime):
        if type(DateTime) is datetime.datetime:

            obj_date = {'dayWeek': DateTime.weekday(), 'day': self.MakeTwoDigits(DateTime.day),
                        'month': self.MakeTwoDigits(DateTime.month), 'year': self.MakeTwoDigits(DateTime.year),
                        'time': self.MakeTwoDigits(DateTime.hour) + ":" + self.MakeTwoDigits(
                            DateTime.minute) + ":" + self.MakeTwoDigits(DateTime.second)}
        else:
            pre_parse = DateTime.split(" ")
            if len(pre_parse) == 5:
                k = 0
            else:
                k = 1
            obj_date = {'dayWeek': str(pre_parse[0]), 'day': self.MakeTwoDigits(int(pre_parse[2 + k])),
                        'month': self.get_month_number(str(pre_parse[1])), 'year': str(pre_parse[4 + k]),
                        'time': str(pre_parse[3 + k])}
        return obj_date

    def get_month_number(self,month_name):
        months ={
            'Jan': '01', 'Feb': '02', 'Mar': '03',
            'Apr': '04', 'May': '05', 'June':'06',
            'Jun': '06', 'July': '07', 'Jul': '07',
            'Aug': '08', 'Sep': '09', 'Sept': '09',
            'Oct': '10', 'Nov': '11', 'Dec': '12',
        }
        try:
            return months[month_name]
        except KeyError:
            return month_name

    def sorting(self, data, name_object_dateTime):
        if len(data) == 0:
            return data
        if isinstance(data[0][name_object_dateTime], str):
            res = sorted(data, key=lambda x: x[name_object_dateTime], reverse=True)
        else:
            res = sorted(data, key=lambda x: (
            x[name_object_dateTime]['year'], x[name_object_dateTime]['month'], x[name_object_dateTime]['day'],
            x[name_object_dateTime]['time']), reverse=True)
        return res

    def is_valid_args(self, args, isChain=False, isHash=False, isAddr=False):
        err = None
        valid = True
        if args.get("net", None) == None:
            err = {"error": {"code": 3,
                             "msg": "The chain network with which the work will take place is not specified."}}
            valid = False
        if isChain == True:
            if args.get("chain", None) == None:
                err = {"error": {"code": 4, "msg": "The chain is not specified in the network."}}
                valid = False
        if isHash == True:
            if args.get("hash", None) == None:
                err = {"error": {"code": 5, "msg": "The hash of the hash is not specified."}}
                valid = False
        if isAddr == True:
            if args.get("addr", None) == None:
                err = {"error": {"code": 6, "msg": "The hash of the addr is not specified."}}
                valid = False
        return (valid, err)

    def count_atom(self):
        return self.chain.countAtom()

class Signs:
    def __init__(self,signs,chain_id):
        self.chain_id = chain_id
        self.signs = signs

    def getSignsDictInArr(self):
        signs_array = []
        for sig in self.signs:
            pkey_dict = {
                'type': "UNDEFINED",
                'size': 0
            }
            pkey_hash = sig.pkeyHash
            addr = ChainAddr.fill(sig.type, pkey_hash, self.chain_id)
            sig_dict = {
                'type': str(sig.type),
                'pkey': pkey_dict,
                'pkey_hash': filter(str(pkey_hash), '\u0000'),
                'size': str(sig.size),
                'addr': filter(str(addr), '\u0000')
            }
            signs_array.append(sig_dict)
        return signs_array


class Work:
    def __init__(self, net_name, chain_name, consensus_name):
        self.net = Net.byName(net_name)
        self.chain_name = chain_name
        self.chain = self.net.getChainByName(self.chain_name)
        self.consensus_name = consensus_name
        self.consensus = self.metods[self.consensus_name]
        self.cache = Cacher("{}".format(self.consensus_name) + net_name)
        self.common = Common(net_name, chain_name)
        self.iter = self.chain.createAtomItem(False)
        self.metods = {
            'DAG': DAG,
            'Block': Block
        }
        self.version = str(self.consensus.version)
        self.cell_id = str(self.consensus.cellId)
        self.roundId = str(self.consensus.roundId)
        self.chain_id = str(self.consensus.chainId)
        self.created = str(int(round(self.consensus.created.timestamp())))

    def load_cache(self):
        if self.consensus_name is "DAG" or "Block":
            count = common.count_atom(self.net_name, self.chain_name)
            atoms = self.chain.getAtoms(count, 1, True)
        elif self.method is "Tx":
            ledger = self.net.getLedger()
            count = ledger.countFromTo()
            atoms = ledger.getTransactions(count, 1, True)
        else:
            return 0

        self.cache.insert("count", str(count).encode("utf-8"))
        data = []
        if atoms is not None:
            for atom in atoms:
                if self.consensus_name is "DAG" or "Block":
                    event = self.methods[self.consensus_name].fromAtom(atom[0], atom[1])
                    data.append(
                        {
                            'hash': str(event.hash),
                            'date': common.p_dateTimeToDict(event.created)
                        })

                    inf = json_dump(self.info(event))
                    self.cache.insert(str(event.hash), inf.encode('utf-8'))

                elif self.consensus_name is "Tx":

                    inf_tx = workTx.info(atom, self.net, True, True, True, True, True)
                    self.cache.insert(inf_tx['hash'], json_dump(inf_tx).encode("utf-8"))
                    data.append(inf_tx)
                    data = common.sorting(data, 'dateTime')
                else:
                    return 0

        self.cache.insert(self.cache_methods[self.method], json_dump(data).encode('utf-8'))

    def insert_cache(self, atom, atom_size):
        if self.method is "DAG" or "Block":
            data = self.methods[self.method].fromAtom(atom, atom_size)
            inf = json_dump(self.info(data, self.net))
            logIt.debug("Added dag in cache", "explorer")

        self.cache.insert(str(data.hash), json_dump(inf).encode('utf-8'))
        dates = json_load(self.cache.search(self.cache_methods[self.method]))
        dates.insert(0,
                     {
                         'hash': str(data.hash),
                         'date': common.p_dateTimeToDict(data.created)
                     }
                     )
        self.cache.insert('count', str(len(dates)).encode('utf-8'))
        dates = json_dump(dates)
        self.cache.insert(self.cache_methods[self.method], dates.encode('utf-8'))

    def list_block(self):
        if self.consensus_name is "Block":
            iter = self.chain.createAtomItem(False)
            ptr = self.chain.atomIterGetFirst(iter)
            blocks = []
            if ptr is not None:
                while ptr[0] is not None:
                    data = self.metods[self.consensus].fromAtom(ptr[0], ptr[1])
                    blocks.append({'hash': str(data.hash), 'date': int(self.created)})
                    ptr = self.chain.atomIterGetNext(iter)
                return {"blocks": blocks}
            else:
                return {
                    "error": {
                        "code": 22,
                        "msg": "Failed to get a pointer to the first element in the chain, the chain may be empty."
                    }
                }
        else:
            str_cmd = '/opt/cellframe-node/bin/cellframe-node-cli dag event list -net ' + net + ' -chain ' + chain + ' -from events'
            subprocess.run(str_cmd, shell=True, stdout=subprocess.PIPE)
            cli = subprocess.run(str_cmd, shell=True, stdout=subprocess.PIPE)
            pre_parse = str(cli.stdout).split('\\n')
            pre_parse_header = pre_parse[len(pre_parse) - 4].split(":")[0].split(".")
            events = []
            event_0_hash = pre_parse[0].split(":")[0]
            event_0_hash = self.common.filter(event_0_hash, '\\t')
            event_0_hash = self.common.filter(event_0_hash, "b'")
            event_0_date = self.common.p_dateTimeToDict(pre_parse[0].split("=")[1])
            events.append({"hash": event_0_hash, "date": event_0_date});
            for i in range(1, len(pre_parse) - 4):
                event_hash = pre_parse[i].split(":")[0]
                event_hash = self.common.filter(event_hash, '\\t')
                event_date = self.common.p_dateTimeToDict(pre_parse[i].split("=")[1])
                events.append({"hash": event_hash, "date": event_date})
            events = self.common.sorting(events, 'date')
            res_obj = {'net': pre_parse_header[0], 'chain': pre_parse_header[1], 'events': events}
            return res_obj
    def offset_method(self):
        if self.consensus_name == 'Block':
            return 'blocks'
        elif self.consensus_name == 'Dag':
            return 'events'
        else:
            return None

    def list_offset_reverse(self, count, page):
        res = self.list_offset( count, page, False)
        if res.get(self.offset_method(), None) is None:
            return res
        res[self.offset_method()].reverse()
        return res

    def list_offset(self, count, page, reverse=True):
        if self.chain is None:
            return {
                "error": {
                    "code": 23,
                    "msg": "Failed to get chain named " + self.chain_name + "."
                }
            }
        atoms = self.chain.getAtoms(count, page, reverse)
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
        consensus = []
        for atom in atoms:
            cons = self.consensus_name.fromAtom(atom[0], atom[1])
            consensus.append(
                {
                    'hash': str(cons.hash),
                    'date': str(int(round((cons.created.timestamp()))))
                }
            )
        consensus.append(self.common.sorting(consensus, 'date'))
        res_obj = {'net': str(self.net), 'chain': self.chain_name, '{}'.format(self.offset_method()): consensus}
        return res_obj

    def get_info(self, hash):
        cache_enable = DAP.configGetItemDefault("explorer", "cache", "false")
        hashFast = HashFast.fromString(hash)
        if hashFast is not None:

            if self.consensus_name is "Block":

                if cache_enable == "true":
                    return json_load(self.cache.search(hash))
                else:
                    ptr = self.chain.atomFindByHash(iter, hashFast)
                    consensus_data = Block.fromAtom(ptr[0], ptr[1])

            else:
                dag = self.chain.getDag()
                consensus_data = dag.findByHash(hashFast)

            return self.info(consensus_data)

        else:
            return {
            "error": {
                "code": 21,
                "msg": "Failed to convert the string representation of the hash '" + str(
                    hash) + "' to an object of type HashFast. The string hash may have been malformed."
            }
    def info(self, hash):
        meta_lnk = []
        if self.consensus_name == 'Block':
            meta = hash.metaData
            datums = hash.datums
            links = meta['links']
            p_datums = []

            for link in links:
                meta_lnk.append(str(link))
                meta_lnk.append(filter(str(link), '\u0000'))

            logIt.debug("Meta links ok")
            signs = Signs(self.consensus.signs,self.net.id).getSignsDictInArr()
            logIt.debug("Reading datums")

            if datums is not None:
                for datum in datums:
                    p_datums.append(self.parse(datum))
            else:
                logIt.notice("Can't get datums : " + str(hash))

            obj = {
                'version': self.version,
                'cell_id': self.cell_id,
                'chain_id': self.chain_id,
                'created': self.created,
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

        else:
            meta = hash.link
            links = meta
            datum = hash.datum
            for link in links:
                meta_lnk.append(filter(str(link), '\u0000'))
            datum_dict = self.parse(datum)
            signs_array = Signs(self.consensus.signs,self.net.id).getSignsDictInArr()
            obj = {
                'version': self.version
                'round_id': self.consensus.roundId,
                'cell_id': self.consensus.cellId,
                'chain_id': self.consensus.chainId,
                'created': self.consensus.created,
                'hashes': meta_lnk,
                'datum': datum_dict,
                'signs': signs_array
            }

        return obj

    def extractTX(self, block_hash, tx_hash):
        hashFast = HashFast.fromString(block_hash)
        if hashFast is not None:
            ptr = self.chain.atomFindByHash(self.iter, hashFast)
            if ptr[0] is not None or ptr[1] != 0:
                bck = Block.fromAtom(ptr[0], ptr[1])
                tx_hf = HashFast.fromString(tx_hash)
                if tx_hf is None:
                    return {'code': 21, "msg": "The string is not in the correct hash format."}
                else:
                    datums = bck.datums
                    for datum in datums:
                        if datum.isDatumTX():
                            tx = datum.getDatumTX()
                            if tx.hash == tx_hf:
                                return workTx.info(tx, self.net, True, True, True, True, True)
                    return {"error": 24, "msg": "The block could not find a transactions with the specified hash."}
            else:
                return {"error": 23, "msg": "Could not find block with hash " + block_hash}
        else:
            return {'code': 21, "msg": "The string is not in the correct hash format."}

    def is_datum_tx(self, datum):
        tx = datum.getDatumTX()
        return {
            'tx': {
                'hash': filter(str(tx.hash), '\u0000')
            }
        }
    def is_datum_emission(self, datum):
        token_emission = datum.getDatumTokenEmission()
        if token_emission.typeStr == "TOKEN_EMISSION_TYPE_AUTH":
            auth_data = token_emission.data
            auth_signs = Signs(auth_data, self.net.id).getSignsDictInArr()
            data = {
                "auth": auth_signs
            }
        else:
            data = token_emission.data
        return {
            'token_emission': {
                'version': token_emission.version,
                'type': token_emission.typeStr,
                'ticker': token_emission.ticker,
                'addr': filter(str(token_emission.addr), '\u0000'),
                'value': token_emission.value.coins,
                'data': data
            }
        }
    def is_datum_token(self, datum):
        token_decl = datum.getDatumToken()
        if token_decl.typeStr == "CF50_DECL":
            return  {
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
            return {
                'token_decl': {
                    'ticker': token_decl.ticker,
                    'type': token_decl.typeStr,
                    'data': token_decl.data
                }
            }

    def parse(self, datum):
        if datum.isDatumTX() is True:
            inf_datum_data = self.is_datum_tx(datum)
        elif datum.isDatumTokenEmission() is True:
            inf_datum_data = self.is_datum_emission(datum)
        elif datum.isDatumToken() is True:
            inf_datum_data = self.is_datum_token(datum)
        else:
            inf_datum_data = None

        datum_dict = {
            'size': self.datum.getSize(),
            'version': self.datum.versionStr,
            'created': str(int(round(self.datum.tsCreated.timestamp()))),
            'type': self.datum.getTypeStr(),
            'data': inf_datum_data
        }
        return datum_dict
