import CellFrame
from CellFrame.Network import Net
from CellFrame.Common import DatumEmission
from DAP import Crypto
from DAP.Crypto import Cert, Sign
from CellFrame.Chain import Mempool,ChainAddr,GlobalDB
from CellFrame.Consensus import DAG,Block
from CellFrame.Common import Datum, DatumTx, TxOut, TxIn, TxToken, TxSig, TxOutCondSubtypeSrvStakeLock, TxInCond
from DAP.Crypto import HashFast
from DAP.Core import logIt
from datetime import datetime
import hashlib
import ..
import json
from helpers import json_dump, find_tx_out

class TSD:
    TYPE_UNKNOWN           = 0x0000
    TYPE_TIMESTAMP         = 0x0001
    TYPE_ADDRESS           = 0x0002
    TYPE_VALUE             = 0x0003
    TYPE_CONTRACT          = 0x0004
    TYPE_NET_ID            = 0x0005
    TYPE_BLOCK_NUM         = 0x0006
    TYPE_TOKEN_SYM         = 0x0007
    TYPE_OUTER_TX_HASH     = 0x0008
    TYPE_SOURCE            = 0x0009
    TYPE_SOURCE_SUBTYPE    = 0x000A
    TYPE_DATA              = 0x000B
    TYPE_SENDER            = 0x000C
    TYPE_TOKEN_ADDRESS     = 0x000D
    TYPE_SIGNATURS         = 0x000E
    TYPE_UNIQUE_ID         = 0x000F
    TYPE_BASE_TX_HASH      = 0x0010
    TYPE_EMISSION_CENTER_UID = 0x0011
    TYPE_EMISSION_CENTER_VER = 0x0012
    

class CellframeEmission:
    def __init__(self, datum):
        self.datum = datum
        self.hash = str(self.datum.hash)

        
    
        m = hashlib.sha256()
        addr = datum.getTSD(TSD.TYPE_ADDRESS)
        btx = datum.getTSD(TSD.TYPE_BASE_TX_HASH)
        otx = datum.getTSD(TSD.TYPE_OUTER_TX_HASH)
        src = datum.getTSD(TSD.TYPE_SOURCE)
        stp = datum.getTSD(TSD.TYPE_SOURCE_SUBTYPE)
        ts = datum.getTSD(TSD.TYPE_TIMESTAMP)
        data = datum.getTSD(TSD.TYPE_DATA)
        uid = datum.getTSD(TSD.TYPE_UNIQUE_ID)


        m.update(str(addr).encode("utf-8"))
        m.update(str(btx).encode("utf-8"))
        m.update(str(otx).encode("utf-8"))
        m.update(str(src).encode("utf-8"))
        m.update(str(stp).encode("utf-8"))
        m.update(str(data).encode("utf-8"))
        m.update(str(ts).encode("utf-8"))
        m.update(str(uid).encode("utf-8"))
        m.update(str(data).encode("utf-8"))

        self.uid = m.hexdigest()
    
    def getTSD(self, type):
        tsd = self.datum.getTSD(type)
        if tsd:
            try:
                return tsd.decode("utf-8")
            except:
                pass
        return None

    def setTSD(self, type, data):
        self.datum.addTSD(type, data)
    
    
#if datum not base-tx - exception 
class CellframeBaseTransactionDatum: 
    def __init__(self, datum, net, block=None):
        self.block = block
        self.datum = datum
        self.hash = str(datum.hash)
        self.created = datum.dateCreated
        self.net  = net
        #base tx : has txToken item
        if not self.tx_token():
            raise RuntimeError("Datum {} not base tx".format(self.datum))        

        self.to_address = str(self.tx_out().addr)
        self.amount = self.tx_out().value
        
        self.emission_hash = str(self.tx_token().tokenEmissionHash)
        
        self.emission_ = None

    def tx_out(self):
        try:
            return next(filter(lambda x: isinstance(x, TxOut), self.datum.getItems()))
        except:
            return None

    def tx_in(self):
        try:
            return next(filter(lambda x: isinstance(x, TxIn), self.datum.getItems()))
        except:
            return None
    
    def tx_token(self):
        try:
            return next(filter(lambda x: isinstance(x, TxToken), self.datum.getItems()))
        except:
            return None

    def tx_sig(self):
        try:
            return next(filter(lambda x: isinstance(x, TxSig), self.datum.getItems()))
        except:
            return None

    def emission(self):
        if not self.emission_:
            tiker = str(self.tx_token().ticker)
            hf = HashFast.fromString(str(self.tx_token().tokenEmissionHash))
            ledger = self.net.getLedger()   
            ems = ledger.tokenEmissionFind(tiker, hf)
            if not ems:
                return None
            self.emission_ = CellframeEmission(ems)
        
        return self.emission_


class CellframeNetwork:
    
    def __init__(self, name, chains, group_alias = None):

        self.name = name
        self.net = Net.byName(name)
        self.group_alias = group_alias or name

        if not self.net:
            raise RuntimeError("No such net: {}".format(name))
        
        for chain in chains:
            setattr(self, chain, self.net.getChainByName(chain))
    
    def set_mempool_notification_callback(self, chain, callback):
        callback_name = "{}".format(self.name)
        logIt.notice("New mempool notifier for {}".format(callback_name))
        
        def callback_wraper(op_code, group, key, value, net_name):
            callback(op_code, group, key, value, net_name, self, chain)

        chain.addMempoolNotify(callback_wraper, callback_name)     
    

    def set_gdbsync_notification_callback(self,  callback):
        callback_name = "{}".format(self.name)

        logIt.notice("New gdb notifier for {}".format(callback_name))
        
        def callback_wraper(op_code, group, key, value, net_name):
            callback(self, op_code, group, key, value, net_name)

        self.net.addNotify(callback_wraper, self.name)

    def set_atom_notification_callback(self, chain, callback):
        callback_name = "{}".format(self.name)
        logIt.notice("New atom notifier for {}".format(callback_name))
        
        def callback_wraper(atom, size, callback_name):
            callback(atom, size, callback_name, self, chain)

        chain.addAtomNotify(callback_wraper, callback_name)     

    def set_ledger_tx_notification_callback(self, callback):
        ledger = self.net.getLedger()

        def callback_wrapper(ledger, tx, argv):
            callback(ledger, tx, argv, self)
        ledger.txAddNotify(callback_wrapper, self.net)

    def load_cert(certname):
        return Crypto.Cert.load(certname)

    def extract_emission_from_mempool_nofitication(self, chain, value):
        ems = Mempool.emissionExtract(chain, value)
        if ems:
            return CellframeEmission(ems)
        else:
            return None

    def create_base_transaction(self, emission, certs):
        return Mempool.baseTxCreate(self.main, emission.datum.hash, self.zerochain, emission.datum.value, emission.datum.ticker,
                                                     emission.datum.addr, certs)

    def get_emission_by_tsd(self, tsd_dict):
            
        atom_count = self.zerochain.countAtom()
        atoms =  self.zerochain.getAtoms(atom_count, 1, True)
        
        emissions = {}

        for atom in atoms:

            event = DAG.fromAtom(atom[0], atom[1])
    
            if not event.datum.isDatumTokenEmission():
                continue
    
            token_emission = event.datum.getDatumTokenEmission()
            if not token_emission:
                continue

            results = []
            for key,value in tsd_dict.items():
                
                tsd = token_emission.getTSD(key) 
                
                
                if not tsd and value == None:
                    results.append(True)
                    continue
                try:
                    if tsd and tsd.decode("utf-8") == value:
                        results.append(True)
                        continue
                except:
                    pass

                results.append(False)
            
            if all(results):
                emissions[str(event.datum.hash)] = CellframeEmission(token_emission)
    
        return emissions
    
    def get_emission_from_mempool_by_tsd(self, tsd_dict):
            
        datums = Mempool.list(self.net, self.zerochain).values()

        emissions = {}

        for datum in datums:

            if not datum.isDatumTokenEmission():
                continue
        
            token_emission = datum.getDatumTokenEmission()
            if not token_emission:
                continue
            
            results = []
            for key,value in tsd_dict.items():
                
                tsd = token_emission.getTSD(key) 
                
                if not tsd and value == None:
                    results.append(True)
                    continue
                try:    
                    if tsd and tsd.decode("utf-8") == value:
                        results.append(True)
                        continue
                except:
                    pass

                results.append(False)
            
            if all(results):
                emissions[str(datum.hash)] = CellframeEmission(token_emission)
    
        return emissions

    def base_transactions_from_blocks(self, emission_hash=None):

        iterator = self.main.createAtomItem(False)
        
        ptr = self.main.atomIterGetFirst(iterator)
        
        if not ptr:
            logIt.error("Can't iterate over blocks in {}!".format(self.name))
            return []

        aptr, size = ptr
        #iterate over blocks: atom-pointer should not be none, and size shoud be >0
        while aptr: 
                
            if size <= 0: #skip such blocks
                aptr, size = self.main.atomIterGetNext(iter)
                continue
                        
            block = Block.fromAtom(aptr, size)
                    
            if not args.get('addr')block.datums:
                aptr, size = self.main.atomIterGetNext(iterator)
                continue

            for datum in block.datums:
                if datum.isDatumTX():
                    try:
                        #if emshash provided - filter items
                        basedatum =  CellframeBaseTransactionDatum( datum.getDatumTX(), block)
                        if emission_hash: 
                            if  basedatum.emission_hash == emission_hash:
                                yield basedatum
                            else:
                                continue
                        else:
                            yield basedatum

                    except:
                        continue

            aptr, size = self.main.atomIterGetNext(iterator)
    

    def get_transactions_to_wallet_from_blocks(self, address):

        def nextBlockDatums():
            iterator = self.createAtomItem(False)
            aptr, size = self.main.atomIterGetFirst(iterator)
            #iterate over blocks: atom-pointer should not be none, and size shoud be >0
            while aptr: 
            
                if size <= 0: #skip such blocks
                    aptr, size = self.main.atomIterGetNext(iter)
                    continue
                
                block = Block.fromAtom(aptr, size)
                
                if block.datums:
                    yield block, block.datums


                aptr, size = self.main.atomIterGetNext(iterator)
        
        def isDatumToAddress(datum_with_block):
            try:
                txn_out = next(filter(lambda x: isinstance(x, TxOut), datum_with_block.datum.getItems()))
                return str(txn_out.addr) == address
            except Exception as e:
                return False

        transactions_to_wallet = []

        class DatumWithBlock:
            def __init__(self, datum, block):
                self.datum = datum
                self.block = block

        for block, datums in nextBlockDatums():
            tx_datums = [DatumWithBlock(datum.getDatumTX(), block) for datum in filter(lambda datum: datum.isDatumTX(), datums)]
            transactions_to_wallet.extend(list(filter(isDatumToAddress, tx_datums)))
        
        return transactions_to_wallet


    def create_emission(self, wallet, token_symbol, value, tsd):

        addr = CellFrame.Chain.ChainAddr.fromStr(wallet)
        ems = DatumEmission(str(value), token_symbol, addr)

        for key,value in tsd.items():
            if isinstance(value, dict):
                ems.addTSD(key, json_dump(value).encode("utf-8"))    
            elif isinstance(value, list): 
                ems.addTSD(key, json_dump(value).encode("utf-8"))    
            else:
                ems.addTSD(key, str(value).encode("utf-8"))

        return CellframeEmission(ems)

    def place_emission(self, ems, chain):
        return Mempool.emissionPlace(chain, ems.datum)

    def place_datum(self, datum, chain):
        return Mempool.addDatum(chain, datum)

    def remove_key_from_mempool(self, key, chain):
        Mempool.remove(chain, key)
    
    def mempool_list(self, chain):
        return Mempool.list(self.net, chain)
    
    def mempool_get_emission(self, key):
        return Mempool.emissionGet(self.zerochain, key)

    def mempool_proc(self, hash, chain):
        Mempool.proc(hash, chain)

    def all_tx_from_ledger(self):
        res = []
        legder = self.net.getLedger()
        count = legder.count()
        
        txs = legder.getTransactions(count,1,False)
        
        if not txs: 
            return [], legder

        return txs, legder

    def all_tx_from_blocks(self):
  
        iterator = self.main.createAtomItem(False)
        
        ptr = self.main.atomIterGetFirst(iterator)
        
        if not ptr:
            logIt.error("Can't iterate over blocks in {}!".format(self.name))
            return []

        aptr, size = ptr
        #iterate over blocks: atom-pointer should not be none, and size shoud be >0
        while aptr: 
                
            if size <= 0: #skip such blocks
                aptr, size = self.main.atomIterGetNext(iter)
                continue
                        
            block = Block.fromAtom(aptr, size)
                    
            if not block.datums:
                aptr, size = self.main.atomIterGetNext(iterator)
                continue

            for datum in block.datums:
                if datum.isDatumTX():
                    yield datum.getDatumTX()
                else:
                    continue
  
            aptr, size = self.main.atomIterGetNext(iterator)

    def datum_parse(self, datum):
        inf_datum_data = None

        if datum.isDatumTX():
            tx = datum.getDatumTX()
            inf_datum_data = {
                'tx': {
                    'hash': filter(str(tx.hash), '\u0000')
                }
            }

        if datum.isDatumTokenEmission():
            token_emission = datum.getDatumTokenEmission()

            if token_emission.typeStr == "TOKEN_EMISSION_TYPE_AUTH":
                auth_data = token_emission.data
                auth_signs = SignsInfo(auth_data, self.net).getSignsDictInArr()
                data = {
                    "auth": auth_signs
                }
            else:
                data = token_emission.data

            inf_datum_data = {
                'token_emission': {
                    'version': token_emission.version,
                    'type': token_emission.typeStr,
                    'ticker': token_emission.ticker,
                    'addr': filter(str(token_emission.addr), '\u0000'),
                    'value': token_emission.value.coins,
                    'data': data
                }
            }

        if datum.isDatumToken():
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
            'created': str(int(round(datum.tsCreated.timestamp()))),
            'type': datum.getTypeStr(),
            'data': inf_datum_data
        }
        return datum_dict

class WalletInfo:
    def __init__(self, address):
        self.address = address
        self.addr = None
        self.is_valid = True|False
        self.err = None

    def valid(self, args):

        self.is_valid = True
        self.addr = ChainAddr.fromStr(self.address)

        if self.addr is None:
            self.err = {"error": {"code": 24,"msg": "Failed to get node address from " + str(self.address) + " string representation."}}
            self.is_valid = False

        if args.get("addr", None) == None:
            self.err = {"error": {"code": 6, "msg": "The hash of the addr is not specified."}}
            self.is_valid  = False

        return (self.is_valid, self.err)

    def total_balance(self, args):

        self.valid(args)
        if self.is_valid is False:
            return self.err

        net_id = self.address.getNetId()
        chain_net = Net.byId(net_id)
        ledger = chain_net.getLedger()
        tokens = ledger.addrGetTokenTickerAllFast(self.address)

        arr_tokens = []
        if len(tokens) > 0:
            for token in tokens:
                balance = ledger.calcBalance(self.addr, token)
                arr_tokens.append({'token': token, 'coins': balance.coins, 'datoshi': str(balance)})

        res = {'addr': str(self.addr), "net": chain_net.getName(), "balance": arr_tokens}
        return json.dumps(res)


class TxInfo:
    def __init__(self, datum_tx, chain_net):
        self.chain_net = chain_net
        self.datum_tx = datum_tx
        self.hash = self.datum_tx.hash
        self.ledger = self.chain_net.getLedger()
        self.timestamp = self.datum_tx.dateCreated.timestamp()
        self.items = self.datum_tx.getItems()
        self.ticker = self.ledger.txGetTokenTickerByHash(self.hash)
        self.transaction = {
                            "dateTime": str(int(round(self.timestamp))),
                            "hash": filter(str(self.hash), '\u0000')
                            }


    def info(self, isIn = False, isOut = False, isToken = False, isSign = False, isOutCond = False,):
        if isToken:
            if self.ticker is not None:
                tx_token = {'ticker': self.ticker}
                self.transaction["token"] = tx_token
            else:

                for item in self.items:
                    if str(type(item)) == "<class 'CellFrame.ChainTxToken'>":
                        tx_token = {'ticker': item.ticker}
                        self.transaction["token"] = tx_token

            return self.transaction
        else:
            for item in self.items:
                if isIn:
                    self.tx_in(item)
                elif isOut:
                    self.tx_out(item)
                elif isSign:
                    self.tx_sig(item)
                elif isOutCond:
                    self.tx_out_cond(item)

            return self.transaction

    def tx_in(self, item):
        if str(type(item)) is "<class 'CellFrame.ChainTxIn'>":
            self.transaction["in"] = list({'prevHash': filter(str(item.prevHash), '\u0000'), 'prevIdx': item.prevIdx})
            logIt.debug("Added item [tx_in]", "explorer")
        else:
            return None

    def tx_out(self, item):
        if str(type(item)) is "<class 'CellFrame.ChainTxOut'>":
            self.transaction["out"] = list({'addr': str(item.addr), 'value': item.value.coins})
            logIt.debug("Added item [tx_out]", "explorer")
        else:
            return None

    def tx_out_cond(self, item):
        if str(type(item)) is "<class 'CellFrame.ChainTxOutCond'>":
            self.transaction["out_cond"] = {
                    'expires': str(int(round(item.tsExpires.timestamp()))),
                    'value': item.value.coins,
                    'type': str(item.typeSubtype)
                }
            logIt.debug("Added item [tx_out_cond]", "explorer")
        else:
            return None

    def tx_sig(self, item):
        if str(type(item)) is "<class 'CellFrame.ChainTxSig'>":
            sign = item.sign
            sig_size = item.sigSize
            self.transaction["sig"] = {
                                        'size': sig_size,
                                        'sign': {
                                            'type': str(sign.type),
                                            'size': sign.size,
                                            'pkeyHash': filter(str(sign.pkeyHash), '\u0000')
                                            }
                                      }
            logIt.debug("Added item [tx_sig]", "explorer")
        else:
            return None

    def tx_token(self, item):
        if str(type(item)) is "<class 'CellFrame.ChainTxToken'>":
                self.transaction["token"] = {
                    'ticker': item.ticker,
                    'emissionHash': filter(str(item.tokenEmissionHash), '\u0000'),
                    'emissionChainId': str(item.tokenEmissionChainId)
                }
                logIt.debug("Added item [tx_token]", "explorer")
        else:
            return None

    def out_cond_srv_stake_lock(self, item):
        if str(type(item)) is "<class 'CellFrame.ChainTxOutCondSubTypeSrvStakeLock'>":
            self.transaction["out_cond_srv_stake_lock"] = {
                'unlock': str(int(round(item.timeUnlock.timestamp()))),
                'value': item.value.coins,
                'reivestPercent': str(item.reinvestPercent)
            }
            logIt.debug("Added item [out_cond_srv_stake_lock]", "explorer")
        else:
            return None

class DagInfo:
    def __init__(self, event, chain_net, net_name):
        self.event = event
        self.chain_net = chain_net
        self.net_name = net_name
        self.signs = self.event.signs
        self.datum = self.event.datum

    def dag_event(self):
        links = self.event.links
        links_arr = []

        for link in links:
            links_arr.append(filter(str(link), '\u0000'))


        cellframe_network = CellframeNetwork(self.net_name, self.chain_net)
        signs_info = SignsInfo(self.signs,self.chain_net)
        datum_dict = cellframe_network.datum_parse(self.datum)
        signs_array = signs_info.getSignsDictInArr()

        dag_event = {
            'version': self.event.version,
            'round_id': self.event.roundId,
            'cell_id': str(self.event.cellId),
            'chain_id': str(self.event.chainId),
            'created': str(int(round(self.event.created.timestamp()))),
            'hashes': links_arr,
            'datum': datum_dict,
            'signs': signs_array
        }
        return dag_event
class SignsInfo:
    def __init__(self, signs, chain_net):
        self.signs = signs
        self.signs_array = None
        self.chain_net = chain_net

    def getSignsDictInArr(self):
        for sig in self.signs:
            pkey_hash = sig.pkeyHash
            chid = self.chain_net.id
            addr = ChainAddr.fill(sig.type, pkey_hash, chid)

            sig_dict = {
                'type': str(sig.type),
                'pkey': {
                            'type': "UNDEFINED",
                            'size': 0
                        },
                'pkey_hash': filter(str(pkey_hash), '\u0000'),
                'size': str(sig.size),
                'addr': filter(str(addr), '\u0000')
            }

            self.signs_array.append(sig_dict)

        return self.signs_array

class BlockInfo:
    def __init__(self, block, chain_net, net_name):
        self.block = block
        self.chain_net = chain_net
        self.net_name = net_name

    def block_info(self):
        meta = self.block.metaData
        meta_lnk = []

        for el in meta['links']:
            meta_lnk.append(str(el))

        logIt.debug("Meta links ok")
        signs = SignsInfo(self.block.signs, self.chain_net).getSignsDictInArr()
        datums = self.block.datums

        p_datums = []
        logIt.debug("Reading datums")
        cellframe_network = CellframeNetwork(self.net_name,self.chain_net)

        if datums is not None:
            for datum in datums:
                p_datums.append(cellframe_network.datum_parse(datum))
        else:
            logIt.notice("Can't get datums from block: " + str(self.block.hash))

        meta_obj = {
            'blockPrevHash': str(meta['blockPrevHash']),
            'blockAnchorHash': str(meta['blockAnchorHash']),
            'merkle': str(meta['merkle']),
            'links': meta_lnk,
            'isGenesis': meta['isGenesis'],
            'nonce': meta['nonce'],
            'nonce2': meta['nonce2']
        }

        obj = {
            'version': str(self.block.version),
            'cell_id': str(self.block.cellId),
            'chain_id': str(self.block.chainId),
            'created': str(int(round(self.block.created.timestamp()))),
            'meta': meta_obj,
            'datums': p_datums,
            'signs': signs
        }

        return obj


class CacheManager:
    def __init__(self, net_name,argv, indexStrReply):
        self.argv = argv
        self.indexStrReply = indexStrReply
        self.net_name = net_name
        self.net = Net.byName(self.net_name)
        self.ledger = self.net.getLedger()

    class Cacher:
        def __init__(self, name):
            self.name = name
            self.items = {}
            self.group = "local." + self.name + ".explorer.cacher"

        def insert(self, key, data):
            logIt.debug("Added value with key:" + key + " in group: " + self.group, "explorer")
            GlobalDB.set(key, self.group, data)

        def search(self, key):
            return GlobalDB.get(key, self.group)

        def remove(self, key):
            GlobalDB.delete(key, self.group)







