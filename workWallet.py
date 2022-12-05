import common
from DAP.Core import logIt
from CellFrame.Chain import ChainAddr
from CellFrame.Network import Net
from CellFrame.Common import Datum, TxOut, TxIn, TxToken, TxSig, TxOutCondSubtypeSrvStakeLock, TxOutCond
from CellFrame.Consensus import DAG
import json


def find_tx_item(tx, item_type):
    try:
        out = []
        items = tx.getItems()
        for item in items:
            if isinstance(item, item_type):
                out.append(item)
        return out
    except:
        return None


def walletInfo(args):
    val = common.is_valid_args(args, False, False, True)
    if val[0] is False:
        res = json.dumps(val[1])
    else:
        # ret_str = json.dumps(process_walletInfo(addr))
        addr = ChainAddr.fromStr(args.get('addr'))
        if addr is None:
            return json.dumps({
                "error": {
                    "code": 24,
                    "msg": "Failed to get node address from "+str(args.get('addr'))+" string representation."
                }
            })
        net_id = addr.getNetId()
        chain_net = Net.byId(net_id)
        ledger = chain_net.getLedger()
        tokens = ledger.addrGetTokenTickerAllFast(addr)
        arr_tokens = []
        if len(tokens) > 0:
            for token in tokens:
                balance = ledger.calcBalance(addr, token)
                arr_tokens.append({'token':token, 'coins': balance.coins, 'datoshi':str(balance)})
        res = {'addr': str(addr), "net": chain_net.getName(), "balance": arr_tokens}
        return json.dumps(res)


def getTXFee(tx):
    out_cond = find_tx_item(tx, TxOutCond)
    for i in out_cond:
        if str(i.typeSubtype) == "DAP_CHAIN_TX_OUT_COND_SUBTYPE_FEE":
            return i.value.coins
    return "0.0"


def walletTxsInfo(args):
    val = common.is_valid_args(args, False, False, True)
    if val[0] is False:
        res = json.dumps(val[1])
    else:
        # ret_str = json.dumps(process_walletInfo(addr))
        addr = ChainAddr.fromStr(args.get('addr'))
        if addr is None:
            return json.dumps({
                "error": {
                    "code": 24,
                    "msg": "Failed to get node address from "+str(args.get('addr'))+" string representation."
                }
            })
        net_id = addr.getNetId()
        chain_net = Net.byId(net_id)
        ledger = chain_net.getLedger()
        count_tx = ledger.countFromTo()
        datums_tx = ledger.getTransactions(count_tx, 1, True)
        transactions = []
        if datums_tx is not None:
            for tx in datums_tx:
                tx_hash = tx.hash
                type_tx = "UNKNOWN"
                in_tx = find_tx_item(tx, TxIn)
                if len(in_tx) == 0:
                    continue
                addr_from = None
                addr_to = None
                value = "0.0"
                fee = getTXFee(tx)
                ticker = None
                out_tx = find_tx_item(tx, TxOut)
                if in_tx[0].prevHash.isBlank():
                    if str(out_tx[0].addr) == str(addr):
                        emi_tx = find_tx_item(tx, TxToken)
                        type_tx = "BASE_TX"
                        ticker = emi_tx[0].ticker
                        value = out_tx[0].value.coins
                        addr_to = str(out_tx[0].addr)
                        stake_tx = find_tx_item(tx, TxOutCondSubtypeSrvStakeLock)
                        if len(stake_tx) > 0:
                            type_tx = "STAKE"
                            value = stake_tx[0].value.coins
                        chain = chain_net.getChainByName("zerochain")
                        iter = chain.createAtomItem(False)
                        ptr = chain.atomFindByHash(iter, emi_tx[0].tokenEmissionHash)
                        if ptr[0] is not None or ptr[1] != 0:
                            dag = DAG.fromAtom(ptr[0], ptr[1])
                            datum = dag.datum
                            if datum.isDatumTokenEmission():
                                token_e = datum.getDatumTokenEmission()
                                tsd = token_e.getTSD(5)
                                if tsd is not None:
                                    type_tx = "LP_STAKING"
                else:
                    prev_tx = ledger.txFindByHash(tx.hash)
                    prev_out_tx = find_tx_item(tx, TxOut)
                    out_tx = find_tx_item(tx, TxOut)
                    if len(prev_out_tx) > 0:
                        if str(prev_out_tx[0].addr) == str(addr):
                            type_tx = "OUTPUT"
                            addr_from = str(addr)
                            out_tx = find_tx_item(tx, TxOut)
                            if len(out_tx) > 0:
                                value = out_tx[0].value.coins
                                addr_to = str(out_tx[0].addr)
                            stake_tx = find_tx_item(tx, TxOutCondSubtypeSrvStakeLock)
                            if len(stake_tx) > 0:
                                type_tx = "STAKE"
                                value = stake_tx[0].value.coins
                    if len(out_tx) > 0:
                        if str(out_tx[0].addr) == str(addr):
                            tx_type = "INPUT"
                            value = out_tx[0].value.coins
                if type_tx != "UNKNOWN":
                    transactions.append({
                        'type': type_tx,
                        'created': str(int(round(tx.dateCreated.timestamp()))),
                        'hash': str(tx.hash),
                        'value': value,
                        'from': addr_from,
                        'to': addr_to
                    })
        res = {'addr': str(addr), "net": chain_net.getName(), 'transactions': transactions}
        return json.dumps(res)

