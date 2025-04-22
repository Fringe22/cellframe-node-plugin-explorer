import time
import hashlib
import hmac
import requests


class GateStaticData:
    def host_v4(self):
        return "https://api.gateio.ws"
    def prefix_v4(self):
        return "/api/v4"
    def common_heder(self):
        res = {'Accept': 'application/json', 'Content-Type': 'application/json'}
        return res

class GateSignMassage(GateStaticData):
    def __init__(self, key, secret):
        self.key = key
        self.secret = secret
        self.host = self.host_v4()
        self.prefix = self.prefix_v4()

    def gen_sign(self, method, url, query_string=None, payload_string=None):
        m = hashlib.sha512()
        t = time.time()
        m.update((payload_string or "").encode('utf-8'))
        hashed_payload = m.hexdigest()
        s = '%s\n%s\n%s\n%s\n%s' % (method, url, query_string or "", hashed_payload, t)
        sign = hmac.new(self.secret.encode('utf-8'), s.encode('utf-8'), hashlib.sha512).hexdigest()

        return {'KEY': self.key, 'Timestamp': str(t), 'SIGN': sign}

class GateMyAccaunt(GateSignMassage):
    def balances(self):
        url = '/spot/accounts'
        method = 'GET'
        sign_headers = self.gen_sign(method, self.prefix + url,"")

        headers = self.common_heder()
        headers.update(sign_headers)

        r = requests.request(method, self.host + self.prefix + url, headers=headers)
        return r.json()

class GateStpGroup(GateSignMassage):
    def create_stp_group(self, stp_name):
        url = '/account/stp_groups'
        query_param = ''
        body = '{"name":"%s"}' % stp_name

        sign_headers = self.gen_sign('POST', self.prefix + url, query_param, body)

        headers = self.common_heder()
        headers.update(sign_headers)

        r = requests.request('POST', self.host + self.prefix + url, headers=headers, data=body)
        return r.json()

    def list_stp_group(self):
        url = '/account/stp_groups'
        query_param = ''
        # for `gen_sign` implementation, refer to section `Authentication` above
        sign_headers = self.gen_sign('GET', self.prefix + url, query_param)
        headers = self.common_heder()
        headers.update(sign_headers)
        r = requests.request('GET', self.host + self.prefix + url, headers=headers)
        return r.json()

    def list_users_stp_group(self, group_id):
        url = f'/account/stp_groups/{group_id}/users'
        query_param = ''
        # for `gen_sign` implementation, refer to section `Authentication` above
        sign_headers = self.gen_sign('GET', self.prefix + url, query_param)
        headers = self.common_heder()
        headers.update(sign_headers)
        r = requests.request('GET', self.host + self.prefix + url, headers=headers)
        return r.json()

    def stp_add_users(self, users, group_id):
        url = f'/account/stp_groups/{group_id}/users'
        query_param = ''
        body = '%s' % users
        sign_headers = self.gen_sign('POST', self.prefix + url, query_param, body)
        headers = self.common_heder()
        headers.update(sign_headers)
        r = requests.request('POST', self.host + self.prefix + url, headers=headers, data=body)
        return r.json()

    def stp_del_users(self, users, group_id):
        url = f'/account/stp_groups/{group_id}/users'
        query_param = ''
        body = '%s' % users
        sign_headers = self.gen_sign('DELETE', self.prefix + url, query_param, body)
        headers = self.common_heder()
        headers.update(sign_headers)
        r = requests.request('DELETE', self.host + self.prefix + url, headers=headers, data=body)
        return r.json()

class GateSpotOrders(GateSignMassage):
    def open_order(self, currency_pair, side, amount, price):
        url = '/spot/orders'
        query_param = ''
        body = (''
                '{"text":"t-0122",'
                '"currency_pair":"%s",'
                '"type":"limit",'
                '"account":"spot",'
                '"side":"%s",'
                '"iceberg":"0",'
                '"amount":"%s",'
                '"price":"%s",'
                '"time_in_force":"gtc",'
                '"auto_borrow":false,'
                '"auto_repay":false,'
                '"stp_act":"cn"}'
        ) % (str(currency_pair), str(side), str(amount), str(price))

        sign_headers = self.gen_sign('POST', self.prefix + url, query_param, body)

        headers = self.common_heder()
        headers.update(sign_headers)

        r = requests.request('POST', self.host + self.prefix + url, headers=headers, data=body)
        print(body)
        return r.json()



class GateGetMyOrders(GateSignMassage):
    def get_open_orders(self):
        url = '/spot/price_orders'
        query_param = 'status=open'

        sign_headers = self.gen_sign('GET', self.prefix + url, query_param)

        headers = self.common_heder()
        headers.update(sign_headers)

        r = requests.request('GET', self.host + self.prefix + url + "?" + query_param, headers=headers)
        return r.json()

    def get_closed_orders(self):
        url = '/spot/price_orders'
        query_param = 'status=finished'

        sign_headers = self.gen_sign('GET', self.prefix + url, query_param)

        headers = self.common_heder()
        headers.update(sign_headers)

        r = requests.request('GET', self.host + self.prefix + url + "?" + query_param, headers=headers)
        return r.json()

class GateDeleteMyOrders(GateSignMassage):
    def delete_all_orders(self):
        url = '/spot/price_orders'
        query_param = ''

        sign_headers = self.gen_sign('DELETE', self.prefix + url, query_param)

        headers = self.common_heder()
        headers.update(sign_headers)

        r = requests.request('DELETE', self.host + self.prefix + url, headers=headers)
        return r.json()

    def delete_order(self, order_id):
        url = f'/spot/price_orders{order_id}'
        query_param = ''

        sign_headers = self.gen_sign('DELETE', self.prefix + url, query_param)

        headers = self.common_heder()
        headers.update(sign_headers)

        r = requests.request('DELETE', self.host + self.prefix + url, headers=headers)
        return r.json()

class GateAccaunt(GateSignMassage):
    def withdrawal(self, currency, address, amount, chain):
        url = '/withdrawals'
        query_param = ''

        body = (''
                '{"withdraw_order_id":"%s",'
                '"currency":"%s",'
                '"address":"%s",'
                '"amount":"%s",'
                '"memo":"",'
                '"chain":"%s"}'
                ) % ("order_" + str(int(time.time())), str(currency), str(address), str(amount), str(chain))

        sign_headers = self.gen_sign('POST', self.prefix + url, query_param, body)

        headers = self.common_heder()
        headers.update(sign_headers)

        r = requests.request('POST', self.host + self.prefix + url, headers=headers, data=body)
        return r.json()

    def deposit_address(self, currency, chain):
        url = '/wallet/deposit_address'
        query_param = 'currency=%s' % currency

        sign_headers = self.gen_sign('GET', self.prefix + url, query_param)

        headers = self.common_heder()
        headers.update(sign_headers)

        r = requests.request('GET', self.host + self.prefix + url + "?" + query_param, headers=headers)

        account = next((item for item in r.json()["multichain_addresses"] if item['chain'] == chain), None)
        return account["address"]


class GateGetPair(GateStaticData):
    def __init__(self, pair_name):
        self.url = '/spot/order_book/'
        self.common_headers = self.common_heder()
        self.query_param = f'currency_pair={pair_name}'
        self.host = self.host_v4()
        self.prefix = self.prefix_v4()

    def currency_pair(self):
        r = requests.request('GET',
                             self.host + self.prefix + self.url + "?" + self.query_param,
                             headers=self.common_headers
                             )
        return r.json()


