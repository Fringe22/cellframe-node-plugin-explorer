from CellFrame.Chain import GlobalDB


class Item:
    def __init__(self, key, value):
        self.key = key
        self.value = value


class Cacher:
    def __init__(self, name):
        self.name = name
        self.items = {}

    
    def insert(self, key, data):
        GlobalDB.set(key, self.name+".explorer.cacher", bytes(data))
        

    def search(self, key):
        return GlobalDB.get(key, self.name+".explorer.cacher")

    
    def remove(self, key):
        GlobalDB.delete(key, self.name+".explorer.cacher")
        