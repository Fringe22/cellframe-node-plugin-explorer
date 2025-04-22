from CellFrame.Chain import GlobalDB
import json

def json_dump(data):
    return json.dumps(data)

def json_load(data):
    try:
        return json.loads(data)
    except:
        return None

class GDBTable:
    def __init__(self, table):
        self.table = table

    def set(self, key, value):
        # try to jsonify
        if isinstance(value, set):
            value = list(value)

        GlobalDB.set(key, self.table, json_dump(value).encode("utf-8"))

    def get(self, key, default):
        return json_load(GlobalDB.get(key, self.table)) or default

    def delete(self, key):
        GlobalDB.delete(key, self.table)

    def group_list(self):
        return json_load(GlobalDB.grLoad(self.table))

    def group_delete(self, group_name):
        GlobalDB.grDelete(group_name)

