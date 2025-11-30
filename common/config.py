from pymongo import MongoClient


# MongoDB Configuration
MONGODB_CONNECTION_STRING = "mongodb+srv://672023236:672023172@cluster0.etemb4q.mongodb.net/?appName=Cluster0"
MONGODB_TR = "tr"

# Flask Configuration
FLASK_SECRET_KEY = "super_secret_key_gua"
JWT_SECRET_KEY = "jwt_secret_key_gua"

# Initialize MongoDB client
client = MongoClient(MONGODB_CONNECTION_STRING)

# Access multiple databases
DB_TR = client[MONGODB_TR]

# Example collections (you can add as many as needed)
users_collection = DB_TR["users"]
sessions_collection = DB_TR["sessions"]
master_product_collection = DB_TR["master_product"]
master_store_collection = DB_TR["master_store"]
transaction_collection = DB_TR["transaksional"]
master_karyawan_collection = DB_TR["master_karyawan"]
master_pt_collection = DB_TR["master_pt"]
# logs_collection = DB_TR["system_logs"]
