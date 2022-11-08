from DAP.Core import logIt
from CellFrame.Network import Net
from CellFrame.Chain import ChainAddr
import datetime


def filter(string, ch):
    str = string.replace(ch, "")
    return str


def MakeTwoDigits(num):
    if num < 10:
        return "0"+str(num)
    else:
        return str(num)


def p_dateTimeToDict(DateTime):
    if type(DateTime) is datetime.datetime:
        obj_date = {'dayWeek': DateTime.weekday(), 'day': MakeTwoDigits(DateTime.day),
                    'month': MakeTwoDigits(DateTime.month), 'year': MakeTwoDigits(DateTime.year),
                    'time': MakeTwoDigits(DateTime.hour)+":"+MakeTwoDigits(DateTime.minute)+":"+MakeTwoDigits(DateTime.second)}
    else:
        pre_parse = DateTime.split(" ")
        if len(pre_parse) == 5:
            k = 0
        else:
            k = 1
        obj_date = {'dayWeek': str(pre_parse[0]), 'day': MakeTwoDigits(int(pre_parse[2 + k])),
                      'month': str(pre_parse[1]), 'year': str(pre_parse[4 + k]),
                      'time': str(pre_parse[3 + k])}
        if obj_date['month'] == 'Jan':
            obj_date['month'] = '01'
        elif obj_date['month'] == 'Feb':
            obj_date['month'] = '02'
        elif obj_date['month'] == 'Mar':
            obj_date['month'] = '03'
        elif obj_date['month'] == 'Apr':
            obj_date['month'] = '04'
        elif obj_date['month'] == 'May':
            obj_date['month'] = '05'
        elif obj_date['month'] == 'June':
            obj_date['month'] = '06'
        elif obj_date['month'] == 'Jun':
            obj_date['month'] = '06'
        elif obj_date['month'] == 'July':
            obj_date['month'] = '07'
        elif obj_date['month'] == 'Jul':
            obj_date['month'] = '07'
        elif obj_date['month'] == 'Aug':
            obj_date['month'] = '08'
        elif obj_date['month'] == 'Sept':
            obj_date['month'] = '09'
        elif obj_date['month'] == 'Sep':
            obj_date['month'] = '09'
        elif obj_date['month'] == 'Oct':
            obj_date['month'] = '10'
        elif obj_date['month'] == 'Nov':
            obj_date['month'] = '11'
        elif obj_date['month'] == 'Dec':
            obj_date['month'] = '12'
        else:
            obj_date['month'] = obj_date['month']
    return obj_date


def getSignsDictInArr(signs, chain_net):
    signs_array = []
    for sig in signs:
        type = sig.type
        print(type)
        pkey_dict = {
            'type': "UNDEFINED",
            'size': 0
        }
        pkey_hash = sig.pkeyHash
        chid = chain_net.id
        addr = ChainAddr.fill(sig.type, pkey_hash, chid)
        sig_dict = {
            'type': str(sig.type),
            'pkey': pkey_dict,
            'pkey_hash': filter(str(pkey_hash), '\u0000'),
            'size': str(sig.size),
            'addr': filter(str(addr), '\u0000')
        }
        signs_array.append(sig_dict)
    return signs_array


def sorting(data, name_object_dateTime):
    print(data[0])
    print(str(isinstance(data[0][name_object_dateTime], dict)))
    if isinstance(data[0][name_object_dateTime], dict):
        res = sorted(data, key=lambda x: (x[name_object_dateTime]['year'], x[name_object_dateTime]['month'], x[name_object_dateTime]['day'], x[name_object_dateTime]['time']), reverse=True)
    else:
        res = sorted(data, key=lambda x: x[name_object_dateTime], reverse=True)
    return res


def is_valid_args(args, isChain = False, isHash = False, isAddr = False):
    err = None
    valid = True
    if args.get("net", None) == None:
        err = {"error":{"code":3, "msg":"The chain network with which the work will take place is not specified."}}
        valid = False
    if isChain == True:
        if args.get("chain", None) == None:
            err = {"error":{"code":4, "msg":"The chain is not specified in the network."}}
            valid = False
    if isHash == True:
        if args.get("hash", None) == None:
            err = {"error":{"code":5, "msg":"The hash of the hash is not specified."}}
            valid = False
    if isAddr == True:
        if args.get("addr", None) == None:
            err = {"error": {"code": 6, "msg": "The hash of the addr is not specified."}}
            valid = False
    return (valid, err)


def count_atom(net, chain_name):
    chain_net = Net.byName(net)
    if chain_net is None:
        return 0
    chain = chain_net.getChainByName(chain_name)
    if chain is None:
        return 0
    return chain.countAtom()
