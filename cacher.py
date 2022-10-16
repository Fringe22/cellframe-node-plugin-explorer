from CellFrame.Chain import GlobalDB


class Cacher:
    def __init__(self, name):
        self.name = name
        self.items = {}
        self.group = "local."+self.name+".explorer.cacher"

    
    def insert(self, key, data):
        GlobalDB.set(key, self.group, data)
        

    def search(self, key):
        return GlobalDB.get(key, self.group)

    
    def remove(self, key):
        GlobalDB.delete(key, self.group)
        