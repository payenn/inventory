from flask import (
    Flask,
    jsonify,
    request,
    render_template,
    session,
    make_response,
    redirect,
)
from pymongo import MongoClient
from common.config import (
    users_collection,
    master_product_collection,
    sessions_collection,
    master_store_collection,
    transaction_collection,
    master_karyawan_collection,
    master_pt_collection,
    FLASK_SECRET_KEY,
    JWT_SECRET_KEY,
)
import bcrypt
import jwt
import datetime
from bson import ObjectId
from bson.binary import Binary
from functools import wraps


app = Flask(__name__)
app.secret_key = FLASK_SECRET_KEY
JWT_SECRET = JWT_SECRET_KEY
JWT_ALGORITHM = "HS256"


############################ MIDDLEWARE ################################
@app.before_request
def check_auth():

    if request.path.startswith("/api"):
        return

    public_paths = {"/login", "/register"}
    token = request.cookies.get("token")

    # Ensure that only non-public, non-static paths require authentication
    if not any(
        request.path == path for path in public_paths
    ) and not request.path.startswith("/static"):
        if not token:
            return redirect("/login")

    if request.path == "/login" and token:
        return redirect("/product")

############################ ROLE MIDDLEWARE ################################
def role_required(allowed_roles):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            token = request.cookies.get("token")
            if not token:
                return jsonify({"error": "Unauthorized"}), 401
            try:
                decoded = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
                user_role = decoded.get("role", "2")
                if user_role not in allowed_roles:
                    return jsonify({"error": "Access denied"}), 403
            except jwt.ExpiredSignatureError:
                return jsonify({"error": "Token expired"}), 401
            except jwt.InvalidTokenError:
                return jsonify({"error": "Invalid token"}), 401
            return f(*args, **kwargs)
        return wrapper
    return decorator

############################ REQUEST HTML ################################
@app.route("/")
def homePage():
    return render_template("login.html")


@app.route("/register")
def registerPage():
    return render_template("register.html")


@app.route("/login")
def loginPage():
    return render_template("login.html")


@app.route("/product")
def productPage():
    return render_template("dashboard.html")

@app.route("/transaction")
def transactionPage():
    return render_template("transaksi.html")

@app.route("/store")
def storePage():
    return render_template("store.html")

@app.route("/pt")
def ptPage():
    return render_template("pt.html")

@app.route("/karyawan")
def karyawanPage():
    return render_template("karyawan.html")

############################ REQUEST API ################################
@app.route("/api/login", methods=["GET","POST"])
def login():
    data = request.get_json()
    username = data.get("username")
    password = data.get("password")
    role = data.get("role")
    user = users_collection.find_one({"username": username})

    if not user:
        return jsonify({"error": "User not found"}), 404

    if not bcrypt.checkpw(password.encode("utf-8"), user["password"]):
        return jsonify({"error": "Invalid password"}), 401
    if user["role"] != role:
        return jsonify({"error": "Invalid role"}), 401
    session = sessions_collection.find_one({"username": username})
    session_valid = False
    
    # Check if session exists and token is valid
    if session:
        try:
            token = session["token"]
            decoded = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
            # Token is valid, use existing session
            session_valid = True
            resp = make_response(
                jsonify({"message": "Login successful","redirect": "/product"})
            )
            resp.set_cookie("token", token, max_age=3600)  # berlaku 1 jam
            return resp
        except jwt.ExpiredSignatureError:
            # Token expired, delete old session and create new one
            sessions_collection.delete_one({"username": username})
            session_valid = False
        except jwt.InvalidTokenError:
            # Invalid token, delete old session and create new one
            sessions_collection.delete_one({"username": username})
            session_valid = False

    # Create new session if no session exists or previous session was invalid
    if not session or not session_valid:
        # generate token 24 jam
        payload = {
            "username": username,
            "role": user.get("role", "user"),
            "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=24),
        }

        token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

        sessions_collection.insert_one(
            {
                "username": username,
                "role": user.get("role", "user"),
                "token": token,
                "created_at": datetime.datetime.utcnow(),
                "expires_at": datetime.datetime.utcnow() + datetime.timedelta(hours=24),
                "is_active": True,
            }
        )

        resp = make_response(
            jsonify({"message": "Login successful", "redirect": "/product"})
        )
        resp.set_cookie("token", token, max_age=3600)  # berlaku 1 jam
        return resp
    else:
        try:
            token = session["token"]
            decoded = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
            resp = make_response(
                jsonify({"message": "Login successful", "redirect": "/product"})
            )
            resp.set_cookie("token", token, max_age=3600)  # berlaku 1 jam
            return resp
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token expired"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 401
    


@app.route("/api/logout", methods=["POST"])
def logout():
    token = request.cookies.get("token")
    if token:
        sessions_collection.update_one({"token": token}, {"$set": {"is_active": False}})
    resp = make_response(jsonify({"message": "Logged out"}), 200)
    resp.set_cookie("token", "", max_age=0)  # Delete the cookie
    return resp


@app.route("/api/auth/register", methods=["POST"])
def register():
    data = request.get_json()
    if not data:
        return jsonify({"message": "No input data provided"}), 400
    id_karyawan = data.get("id_karyawan")
    username = data.get("username")
    password = data.get("password")
    role = data.get("role", "user")  # default to 'user' if role not specified
    if not id_karyawan or not username or not password or not role:
        return jsonify({"message": "ID Karyawan, Username, Password, and Role are required"}), 400

    # Check if username already exists
    if users_collection.find_one({"username": username}):
        return jsonify({"message": "Username already exists"}), 409
    
    # Check if username already exists
    if users_collection.find_one({"id_karyawan": id_karyawan}):
        return jsonify({"message": "Username already exists"}), 409
    
    # Check if id_karyawan exist in master_karyawan_collection
    if not master_karyawan_collection.find_one({"id_karyawan": id_karyawan}):
        return jsonify({"message": "ID Karyawan not found"}), 404

    try:
        hashed_password = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
        user_doc = {
            "username": username,
            "id_karyawan": id_karyawan,
            "password": hashed_password,
            "role": role,
        }
        result = users_collection.insert_one(user_doc)
        if result.inserted_id:
            return jsonify({"message": "Register successful"}), 201
        else:
            return jsonify({"message": "Register failed"}), 500
    except Exception as e:
        return jsonify({"message": "Error: " + str(e)}), 500

"""CRUD Product
post: ketika product diambil dari front end, data jeson diambil dan 
      mengubah stock produk dan harga produk menadi int dan float
      baru di insert ke database
      jika stock atau harga tidak valid, maka return error
get: mengambil semua data produk dari database
put: mengubah data produk dari database
delete: menghapus data produk dari database
"""
@app.route("/api/product/input", methods=["POST"])
@role_required(["1"])
def addProduct():
    data = request.get_json()  # ambil data dari body Postman

    # Remove _id and id if present to let MongoDB auto-generate ObjectID
    if "_id" in data:
        del data["_id"]
    if "id" in data:
        del data["id"]

  
   # Check if product already exists
    if master_product_collection.find_one({"code_product": data.get("code_product")}):
        return jsonify({"message": "Product already exists"}), 409

    try:
        data["stock"] = int(data.get("stock", 0))
        data["price"] = float(data.get("price", 0))
    except Exception as e:
        return jsonify({"Error": "Invalid stock or price"}), 400
    try:
        result = master_product_collection.insert_one(data)
        if result.inserted_id:
            data["_id"] = str(result.inserted_id)
            return jsonify(data), 201
    except Exception as e:
        return jsonify({"Error": str(e)}), 500


@app.route("/api/product", methods=["GET"])
@role_required(["1", "2"])
def get_products():
    # Exclude MongoDB _id field, but include _id (dashboard needs it)
    data = list(master_product_collection.find({}))
    for product in data:
        product["_id"] = str(product.get("_id"))
    return jsonify(data)


@app.route("/api/product/<_id>", methods=["PUT"])
@role_required(["1"])
def update_product(_id):
    data = request.get_json()
    # Try converting id to ObjectId, else fallback to _id as string (for compatibility)
    try:
        filter_id = ObjectId(_id)
    except Exception:
        filter_id = _id

    # Find the product by _id (ObjectId or string)
    existing = master_product_collection.find_one({"_id": filter_id})
    if not existing:
        return jsonify({"error": "Product not found"}), 404

    # _id and id must not be updated
    if "_id" in data:
        del data["_id"]
    if "id" in data:
        del data["id"]
    try:
        data["stock"] = int(data.get("stock", 0))
    except Exception:
        data["stock"] = 0

    try:
        data["price"] = float(data.get("price", 0))
    except Exception:
        data["price"] = 0.0

    result = master_product_collection.update_one(
        {"_id": filter_id},
        {"$set": data},
    )

    if result.modified_count > 0:
        return jsonify({"message": "Product updated successfully"}), 200
    else:
        return jsonify({"message": "No changes made"}), 200


@app.route("/api/product/<_id>", methods=["DELETE"])
@role_required(["1"])
def delete_product(_id):
    try:
        filter_id = ObjectId(_id)
    except Exception:
        filter_id = _id

    # Cek apakah produk dengan code_product ini ada
    existing = master_product_collection.find_one({"_id": filter_id})
    if not existing:
        return jsonify({"error": "Product not found"}), 404

    # Hapus produk
    result = master_product_collection.delete_one({"_id": filter_id})

    if result.deleted_count > 0:
        return jsonify({"message": "Product deleted successfully"}), 200
    else:
        return jsonify({"message": "No product found to delete"}), 404

"""CRUD Store
post: ketika store diambil dari front end, data json diambil dan 
      mengubah nomor telepon store menadi int
      baru di insert ke database
      jika nomor telepon tidak valid, maka return error
get: mengambil semua data store dari database
put: mengubah data store dari database
delete: menghapus data store dari database
"""
@app.route("/api/store/input", methods=["POST"])
@role_required(["1"])
def addStore():
    data = request.get_json()
    
    # Remove _id and id if present to let MongoDB auto-generate ObjectID
    if "_id" in data:
        del data["_id"]
    if "id" in data:
        del data["id"]

    # Check if store already exists
    if master_store_collection.find_one({"code_store": data.get("code_store")}):
        return jsonify({"message": "Product already exists"}), 409
    
    try:
        data["number_phone"] = int(data.get("number_phone", 0))
    except Exception as e:
        return jsonify({"Error": "Invalid number phone"}), 400
    try:
        result = master_store_collection.insert_one(data)
        if result.inserted_id:
            data["_id"] = str(result.inserted_id)
            return jsonify(data), 201
    except Exception as e:
            return jsonify({"Error": str(e)}), 500


@app.route("/api/store", methods=["GET"])
@role_required(["1", "2"])
def get_stores():
    # Exclude MongoDB _id field, but include _id (store.html needs it)
    data = list(master_store_collection.find({}))
    for store in data:
        store["_id"] = str(store.get("_id"))
    return jsonify(data)


@app.route("/api/store/<_id>", methods=["PUT"])
@role_required(["1"])
def update_store(_id):
    data = request.get_json()
    # Try converting id to ObjectId, else fallback to _id as string (for compatibility)
    try:
        filter_id = ObjectId(_id)
    except Exception:
        filter_id = _id

    # Find the store by _id (ObjectId or string)
    existing = master_store_collection.find_one({"_id": filter_id})
    if not existing:
        return jsonify({"error": "Store not found"}), 404

    # _id and id must not be updated
    if "_id" in data:
        del data["_id"]
    if "id" in data:
        del data["id"]
    try:
        data["number_phone"] = int(data.get("number_phone", 0))
    except Exception:
        data["number_phone"] = 0

    result = master_store_collection.update_one(
        {"_id": filter_id},
        {"$set": data},
    )

    if result.modified_count > 0:
        return jsonify({"message": "Store updated successfully"}), 200
    else:
        return jsonify({"message": "No changes made"}), 200


@app.route("/api/store/<_id>", methods=["DELETE"])
@role_required(["1"])
def delete_store(_id):
    try:
        filter_id = ObjectId(_id)
    except Exception:
        filter_id = _id

    # Cek apakah store dengan code_store ini ada
    existing = master_store_collection.find_one({"_id": filter_id})
    if not existing:
        return jsonify({"error": "Store not found"}), 404

    # Hapus store
    result = master_store_collection.delete_one({"_id": filter_id})

    if result.deleted_count > 0:
        return jsonify({"message": "Store deleted successfully"}), 200
    else:
        return jsonify({"message": "No store found to delete"}), 404


"""CRUD PT
post: ketika PT diambil dari front end, data json diambil dan 
      baru di insert ke database
      jika field wajib tidak diisi, maka return error
get: mengambil semua data PT dari database
put: mengubah data PT dari database
delete: menghapus data PT dari database
"""

@app.route("/api/pt/input", methods=["POST"])
@role_required(["1"])
def addPT():
    data = request.get_json()
    # Remove _id and id if present to let MongoDB auto-generate ObjectID
    if "_id" in data:
        del data["_id"]
    if "id" in data:
        del data["id"]

    # Check if pt already exists
    if master_pt_collection.find_one({"id_pt": data.get("id_pt")}):
        return jsonify({"message": "Product already exists"}), 409
    
    try:
        data["phone"] = int(data.get("phone", 0))
    except Exception as e:
        return jsonify({"Error": "Invalid phone"}), 400
    try:
        result = master_pt_collection.insert_one(data)
        if result.inserted_id:
            data["_id"] = str(result.inserted_id)
            return jsonify(data), 201
    except Exception as e:
        return jsonify({"Error": str(e)}), 500


@app.route("/api/pt", methods=["GET"])
@role_required(["1", "2"])
def get_pts():
    data = list(master_pt_collection.find({}))
    for pt in data:
        pt["_id"] = str(pt.get("_id"))
    return jsonify(data)


@app.route("/api/pt/<_id>", methods=["PUT"])
@role_required(["1"])
def update_pt(_id):
    data = request.get_json()
    # Try converting id to ObjectId, else fallback to _id as string (for compatibility)
    try:
        filter_id = ObjectId(_id)
    except Exception:
        filter_id = _id

    # Find the PT by _id (ObjectId or string)
    existing = master_pt_collection.find_one({"_id": filter_id})
    if not existing:
        return jsonify({"error": "PT not found"}), 404

    # _id and id must not be updated
    if "_id" in data:
        del data["_id"]
    if "id" in data:
        del data["id"]
    try:
        data["phone"] = int(data.get("phone", 0))
    except Exception:
        data["phone"] = 0

    result = master_pt_collection.update_one(
        {"_id": filter_id},
        {"$set": data},
    )

    if result.modified_count > 0:
        return jsonify({"message": "PT updated successfully"}), 200
    else:
        return jsonify({"message": "No changes made"}), 200


@app.route("/api/pt/<_id>", methods=["DELETE"])
@role_required(["1"])
def delete_pt(_id):
    try:
        filter_id = ObjectId(_id)
    except Exception:
        filter_id = _id

    # Cek apakah PT dengan id_pt ini ada
    existing = master_pt_collection.find_one({"_id": filter_id})
    if not existing:
        return jsonify({"error": "PT not found"}), 404

    # Hapus PT
    result = master_pt_collection.delete_one({"_id": filter_id})

    if result.deleted_count > 0:
        return jsonify({"message": "PT deleted successfully"}), 200
    else:
        return jsonify({"message": "No PT found to delete"}), 404


"""CRUD Karyawan
post: ketika karyawan diambil dari front end, data json diambil dan 
      baru di insert ke database
      jika field wajib tidak diisi, maka return error
get: mengambil semua data karyawan dari database
put: mengubah data karyawan dari database
delete: menghapus data karyawan dari database
"""
@app.route("/api/karyawan/input", methods=["POST"])
@role_required(["1"])
def addKaryawan():
    data = request.get_json()
    # Remove _id and id if present to let MongoDB auto-generate ObjectID
    if "_id" in data:
        del data["_id"]
    if "id" in data:
        del data["id"]

    # Check if karyawan already exists
    if master_karyawan_collection.find_one({"id_karyawan": data.get("id_karyawan")}):
        return jsonify({"message": "Product already exists"}), 409
    
    try:
        data["phone"] = int(data.get("phone", 0))
    except Exception as e:
        return jsonify({"Error": "Invalid phone"}), 400
    try:
        result = master_karyawan_collection.insert_one(data)
        if result.inserted_id:
            data["_id"] = str(result.inserted_id)
            return jsonify(data), 201
    except Exception as e:
        return jsonify({"Error": str(e)}), 500


@app.route("/api/karyawan", methods=["GET"])
@role_required(["1", "2"])
def get_karyawans():
    data = list(master_karyawan_collection.find({}))
    for karyawan in data:
        karyawan["_id"] = str(karyawan.get("_id"))
    return jsonify(data)


@app.route("/api/karyawan/<_id>", methods=["PUT"])
@role_required(["1"])
def update_karyawan(_id):
    data = request.get_json()
    # Try converting id to ObjectId, else fallback to _id as string (for compatibility)
    try:
        filter_id = ObjectId(_id)
    except Exception:
        filter_id = _id

    # Find the karyawan by _id (ObjectId or string)
    existing = master_karyawan_collection.find_one({"_id": filter_id})
    if not existing:
        return jsonify({"error": "Karyawan not found"}), 404

    # _id and id must not be updated
    if "_id" in data:
        del data["_id"]
    if "id" in data:
        del data["id"]
    try:
        data["phone"] = int(data.get("phone", 0))
    except Exception:
        data["phone"] = 0

    result = master_karyawan_collection.update_one(
        {"_id": filter_id},
        {"$set": data},
    )

    if result.modified_count > 0:
        return jsonify({"message": "Karyawan updated successfully"}), 200
    else:
        return jsonify({"message": "No changes made"}), 200


@app.route("/api/karyawan/<_id>", methods=["DELETE"])
@role_required(["1"])
def delete_karyawan(_id):
    try:
        filter_id = ObjectId(_id)
    except Exception:
        filter_id = _id

    # Cek apakah karyawan dengan id_karyawan ini ada
    existing = master_karyawan_collection.find_one({"_id": filter_id})
    if not existing:
        return jsonify({"error": "Karyawan not found"}), 404

    # Hapus karyawan
    result = master_karyawan_collection.delete_one({"_id": filter_id})

    if result.deleted_count > 0:
        return jsonify({"message": "Karyawan deleted successfully"}), 200
    else:
        return jsonify({"message": "No karyawan found to delete"}), 404



"""CRUD Transaction
post: ketika transaction diambil dari front end, data json diambil dan 
      mengubah stock produk menjadi int dan tanggal menjadi datetime
      baru di insert ke database
      jika stock tidak valid, maka return error
"""
@app.route("/api/transaction/input", methods=["POST"])
@role_required(["1", "2"])
def addTransaction():
    session = sessions_collection.find_one({"token": request.cookies.get("token")})
    if not session:
        return jsonify({"error": "Unauthorized"}), 401
    
    data = request.get_json()
    if not data:
        return jsonify({"error": "No input data provided"}), 400
    
    # Remove _id and id if present to let MongoDB auto-generate ObjectID
    if "_id" in data:
        del data["_id"]
    if "id" in data:
        del data["id"]
    
    # validasi field wajib (id_karyawan akan diambil dari session user)
    required_fields = ["code_product", "stock", "transaksi"]
    if not all(field in data for field in required_fields):
        return jsonify({"error": "Missing required fields"}), 400

    # Get user from users_collection to get id_karyawan
    user = users_collection.find_one({"username": session["username"]})
    if not user:
        return jsonify({"error": "User not found"}), 404
    
    if "id_karyawan" not in user:
        return jsonify({"error": "User does not have associated karyawan"}), 400
    
    # Get karyawan info
    karyawan = master_karyawan_collection.find_one({"id_karyawan": user["id_karyawan"]})
    if not karyawan:
        return jsonify({"error": "Karyawan not found"}), 404
    
    # tambahkan data karyawan dari user/karyawan
    data["id_karyawan"] = user["id_karyawan"]
    data["nama_karyawan"] = karyawan.get("nama_karyawan", "")

    # ambil data produk dari database
    product = master_product_collection.find_one({"code_product": data["code_product"]})
    if not product:
        return jsonify({"error": "Product not found"}), 404
    
    # tambahkan data produk dari database
    data["name"] = product.get("name", "")
    
    # update stock sesuai dengan jenis transaksi
    try:
        stock_change = int(data["stock"])
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid stock value"}), 400
    
    if data["transaksi"] == "Barang Masuk":
        product["stock"] += stock_change
    elif data["transaksi"] == "Barang Keluar":
        product["stock"] -= stock_change
        if product["stock"] < 0:
            return jsonify({"error": "Insufficient stock"}), 400
    else:
        return jsonify({"error": "Invalid transaction type. Must be 'Barang Masuk' or 'Barang Keluar'"}), 400
    
    # update data produk
    master_product_collection.update_one({"code_product": data["code_product"]}, {"$set": {"stock": product["stock"]}})

    # buat tanggal otomatis
    data["tanggal"] = datetime.datetime.utcnow().strftime("%Y-%m-%d")

    # ambil data store dari database (hanya diperlukan untuk Barang Keluar)
    if data["transaksi"] == "Barang Keluar":
        if "id_store" not in data or not data.get("id_store"):
            return jsonify({"error": "Store is required for Barang Keluar"}), 400
        store = master_store_collection.find_one({"code_store": data["id_store"]})
        if not store:
            return jsonify({"error": "Store not found"}), 404
        # tambahkan data store dari database
        data["name_store"] = store.get("name_store", "")
    else:
        # Set empty values if not Barang Keluar
        data["id_store"] = ""
        data["name_store"] = ""

    # ambil data PT dari database (hanya diperlukan untuk Barang Masuk)
    if data["transaksi"] == "Barang Masuk":
        if "id_pt" not in data or not data.get("id_pt"):
            return jsonify({"error": "PT is required for Barang Masuk"}), 400
        pt = master_pt_collection.find_one({"id_pt": data["id_pt"]})
        if not pt:
            return jsonify({"error": "PT not found"}), 404
        # tambahkan data PT dari database
        data["id_pt"] = pt["id_pt"]
        data["nama_pt"] = pt.get("nama_pt", "")
    else:
        # Set empty values if not Barang Masuk
        data["id_pt"] = ""
        data["nama_pt"] = ""

    result = transaction_collection.insert_one(data)
    data["_id"] = str(result.inserted_id)
    return jsonify(data), 201

@app.route("/api/transaction", methods=["GET"])
@role_required(["1", "2"])
def get_transactions():
    data = list(transaction_collection.find({}))
    for transaction in data:
        transaction["_id"] = str(transaction.get("_id"))
    return jsonify(data)

if __name__ == "__main__":
    app.run(debug=True)
