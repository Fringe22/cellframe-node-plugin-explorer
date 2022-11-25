import common
from DAP.Core import logIt
from CellFrame.Chain import ChainAddr
from CellFrame.Network import Net
from CellFrame.Common import Datum, TxOut, TxIn, TxToken, TxSig, TxOutCondSubtypeSrvStakeLock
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
                if in_tx[0].prevHash.isBlank():
                    out_tx = find_tx_item(tx, TxOut)
                    if str(out_tx[0].addr) == str(addr):
                        type_tx = "INPUT"
                        ticker_tx = None
                        emi_tx = find_tx_item(tx, TxToken)
                        if len(emi_tx) > 0:
                            type_tx = "EMISSION"
                            ticker_tx = emi_tx[0].ticker
                        else:
                            ticker_tx = ledger.txGetTokenTickerByHash(tx.hash)
                        value = out_tx[0].value.coins
                        stake = find_tx_item(tx, TxOutCondSubtypeSrvStakeLock)
                        if len(stake) > 0:
                            type_tx = "STAKE"
                            value = stake[0].value.coins
                        transactions.append({
                            'type': type_tx,
                            'hash': str(tx.hash),
                            'value': value
                            })
                else:
                    prev_tx = ledger.txFindByHash(tx.hash)
                    prev_out_tx = find_tx_item(tx, TxOut)
                    print(prev_out_tx)
                    if len(prev_out_tx) > 0:
                        if str(prev_out_tx[0].addr) == str(addr):
                            type_tx = "OUTPUT"
                            out_tx = find_tx_item(tx, TxOut)
                            if len(out_tx) > 0:
                                transactions.append({
                                    'type': type_tx,
                                    'hash': str(tx.hash),
                                    'value': out_tx[0].value.coins
                                })
#                sig_tx = find_tx_item(tx, TxSig)
#                sign = sig_tx[0].sign
#                sign_addr = sign.getAddr(chain_net)
#                if sign_addr == addr:
#                    transactions.append({
#                        'type': 'OUT',
#                        'hash': str(tx.hash)
#                    })
        res = {'addr': str(addr), "net": chain_net.getName(), 'transactions': transactions}
        return json.dumps(res)

