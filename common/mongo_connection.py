from pymongo import MongoClient

class MongoConnection:
    def __init__(self, connection_string, db_name):
        self.connection_string = connection_string
        self.db_name = db_name
        self.client = None
        self.db = None
        self.__getConnection()
        
    def __getConnection(self):
        try:
            self.client = MongoClient(self.connection_string)
            self.db = self.client[self.db_name]
            self.client.admin.command('ping')
            print("Berhasil menghubungkan ke mongodb atlas!")
            return self.db
        except Exception as e:
            print(f"Error connection to MongoDB: {e}")
            
    def find(self, collection, query, project={}, limit=0, sort=[], multi=False):
        result = {'status': False, 'data': None, 'message': "Terjadi kesalahan saat mengambil data"}
        try:
            if multi == True:
                resultFind = self.db[collection].find(query, projection = project, limit=limit, sort=sort)
                resultFind = list(resultFind)
            else:
                resultFind = self.db[collection].find_one(query, projection = project, sort=sort)
            
            if resultFind:
                result['status'] = True
                result['data'] = resultFind
                result['message'] = "Berhasil mengambil data"
        
        except Exception as e:
            print(f"Error find: {e}")
        
        return result

    def insert(self, collection, data, multi=False):
        result = {'status': False, 'data': None, 'message': "Terjadi kesalahan saat mengambil data"}
        try:
            if multi:
                result_insert = self.db[collection].insert_many(data)
            else:
                result_insert = self.db[collection].insert_one(data)
            
            if result_insert.acknowledged:
                result['status'] = True
                result['message'] = "Berhasil menambahkan data"
                if multi:
                    result['data'] = {'inserted_ids': result_insert.inserted_ids}
                else:
                    result['data'] = {'inserted_id': result_insert.inserted_id}
        except Exception as e:
            print(f"Error insert: {e}")
        
        return result
    
if __name__ == "__main__":
    MONGODB_CONNECTION_STRING = "mongodb+srv://672023172:cr1sr3xy@kapita-selekta.iumtghp.mongodb.net/"
    MONGODB_DATABASE_NAME = "kapita"
    MONGODB_COLLECTION_PRODUCTS = "products"
    MONGODB_COLLECTION_USER = "users"
    
    mongo = MongoConnection(MONGODB_CONNECTION_STRING, MONGODB_DATABASE_NAME)
    print(mongo.find(MONGODB_COLLECTION_PRODUCTS, {}))
    
    sample_data = {"_id": "PRD005", "name": "Laptop HP", "category": "Elektronik", "stock": 15, "price": 8500000, "location": "A1-01"}
    result_insert = mongo.insert(MONGODB_COLLECTION_PRODUCTS, sample_data, multi=False)
    print(result_insert)