from common import *
from CellFrame.Consensus import Block


def parse(datum, chain_net, chain = None):
    inf_datum_data = None
    lrt = "Unknown"
    if chain is not None:
        lrt = chain_net.verifyCodeToStr(datum, Block.ledgerRetCode(chain, datum.hash))
    if datum.isDatumTX() == True:
        tx = datum.getDatumTX()
        inf_datum_data = {
            'tx': {
                'hash': filter(str(tx.hash), '\u0000')
            }
        }
    if datum.isDatumTokenEmission() == True:
        token_e = datum.getDatumTokenEmission()
        data = None
        if token_e.typeStr == "TOKEN_EMISSION_TYPE_AUTH":
            auth_data = token_e.data
            auth_signs = getSignsDictInArr(auth_data, chain_net)
            data = {
                "auth": auth_signs
            }
        else:
            data = token_e.data
        inf_datum_data = {
            'token_emission': {
                'version': token_e.version,
                'type': token_e.typeStr,
                'ticker': token_e.ticker,
                'addr': filter(str(token_e.addr), '\u0000'),
                'value': token_e.value.coins,
                'data': data
            }
        }
    if datum.isDatumToken() == True:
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
    if chain is not None:
        datum_dict = {
            'size': datum.getSize(),
            'version': datum.versionStr,
            'created': str(int(round(datum.tsCreated.timestamp()))),
            'type': datum.getTypeStr(),
            'ledgerCode': lrt,
            'data': inf_datum_data
        }
    else:
        datum_dict = {
            'size': datum.getSize(),
            'version': datum.versionStr,
            'created': str(int(round(datum.tsCreated.timestamp()))),
            'type': datum.getTypeStr(),
            'data': inf_datum_data
        }
    return datum_dict
