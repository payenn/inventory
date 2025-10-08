# TAHAP 1: Setup Flask dasar dan route utama
from flask import Flask, render_template, request, jsonify, session, flash, redirect, url_for, get_flashed_messages
from common.mongo_connection import MongoConnection
from config import MONGODB_CONNECTION_STRING, MONGODB_DATABASE_NAME, MONGODB_COLLECTION_PRODUCTS, MONGODB_COLLECTION_USER

app = Flask(__name__)
app.secret_key = 'demo_session_kapita'

mongo = MongoConnection(MONGODB_CONNECTION_STRING, MONGODB_DATABASE_NAME)

# TAHAP 2: Data dummy produk gudang
# Struktur data lebih kompleks untuk menunjukkan konsep inventory
products = [
    {"_id": "PRD001", "name": "Laptop Dell", "category": "Elektronik", "stock": 15, "price": 8500000, "location": "A1-01"},
    {"_id": "PRD002", "name": "Mouse Wireless", "category": "Aksesoris", "stock": 50, "price": 150000, "location": "B2-05"},
    {"_id": "PRD003", "name": "Keyboard Mechanical", "category": "Aksesoris", "stock": 25, "price": 750000, "location": "B2-03"},
    {"_id": "PRD004", "name": "Monitor 24 inch", "category": "Elektronik", "stock": 8, "price": 2500000, "location": "A1-02"},
    {"_id": "PRD005", "name": "Laptop HP", "category": "Elektronik", "stock": 15, "price": 8500000, "location": "A1-01"}
]

users = {
    'admin' : {'password': 'admin123', 'role': 'admin'},
    'staff' : {'password': 'staff123', 'role': 'staff'}
}

def check_login():
    if 'username' not in session:
        return redirect(url_for('login'))
    return None

def check_admin():
    login_check = check_login()
    if login_check:
        return login_check
    if session.get('role') != 'admin':
        return jsonify({'error': 'Butuh akses admin!'}), 403
    return None

# TAHAP 3: Route untuk menampilkan halaman utama
@app.route('/')
def index():
    auth_check = check_login()
    if auth_check:
        return auth_check
    return render_template('index.html', username=session['username'], role=session['role'])

# Route Halaman Login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == "POST":
        username = request.form['username']
        password = request.form['password']
        if username in users and password == users[username]['password']:
            session['username'] = username
            session['role'] = users[username]['role']
            flash('Login Berhasil!', 'Success')
            return redirect(url_for('index'))
        else:
            flash('Username atau Password Salah!', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logout Berhasil!', 'success')
    return redirect(url_for('login'))

# TAHAP 4: API Routes untuk CRUD operations
# GET - Mengambil semua produk
@app.route('/api/products', methods=['GET'])
def get_products():
    auth_check = check_login()
    if auth_check:
        return auth_check
    
    result_products = mongo.find(MONGODB_COLLECTION_PRODUCTS, {}, multi=True)
    return result_products

# GET - Mengambil produk berdasarkan ID
@app.route('/api/products/<int:product_id>', methods=['GET'])
def get_product(product_id):
    # TAHAP 4a: Mencari produk dengan loop sederhana
    found_product = None
    for product in products:
        if product['id'] == product_id:
            found_product = product
            break
    
    if found_product:
        return jsonify(found_product)
    else:
        return jsonify({"error": "Product not found"}), 404

# POST - Menambah produk baru
@app.route('/api/products', methods=['POST'])
def add_product():
    data = request.get_json()
    
    # TAHAP 4b: Mencari ID terbesar dengan loop
    max_id = 0
    
    latest_product = mongo.find(MONGODB_COLLECTION_PRODUCTS, {}, project={'_id': 1}, sort=[("id", -1)])
    
    if latest_product.get('status') and latest_product.get('data'):
        max_id = latest_product.get('data').get('id')[3:]
    new_id = f"PRD{int(max_id) + 1:03d}"
    
    new_product = {
        "_id": new_id,
        "name": data['name'],
        "category": data['category'],
        "stock": int(data['stock']),
        "price": int(data['price']),
        "location": data['location']
    }
    result_insert = mongo.insert(MONGODB_COLLECTION_PRODUCTS, new_product)
    return jsonify(result_insert), 201

# PUT - Update produk
@app.route('/api/products/<int:product_id>', methods=['PUT'])
def update_product(product_id):
    # TAHAP 4c: Mencari produk yang akan diupdate
    found_product = None
    for product in products:
        if product['id'] == product_id:
            found_product = product
            break
    
    if found_product is None:
        return jsonify({"error": "Product not found"}), 404
    
    data = request.get_json()
    found_product['name'] = data['name']
    found_product['category'] = data['category']
    found_product['stock'] = int(data['stock'])
    found_product['price'] = int(data['price'])
    found_product['location'] = data['location']
    return jsonify(found_product)

# DELETE - Hapus produk
@app.route('/api/products/<int:product_id>', methods=['DELETE'])
def delete_product(product_id):
    global products
    
    # TAHAP 4d: Menghapus produk dengan loop dan list baru
    new_products = []
    for product in products:
        if product['id'] != product_id:
            new_products.append(product)
    
    products = new_products
    return jsonify({"message": "Product deleted"})


# TUGAS 1
# Buat sebuah route untuk update stok per barang
@app.route('/api/products/<int:product_id>/stock', methods=['PATCH'])
def update_stokProduct(product_id):
    found_product = None
    for product in products:
        if product['id'] == product_id:
            found_product = product
            break
    if found_product is None:
        return jsonify({"error": "Product not found"}), 404
    
    # print(found_product)
    data = request.get_json()
    action = data['action']
    quanty = data['quantity']
    # print(action)
    # print(quanty)
    
    if action == "add":
        found_product['stock'] += quanty
        # print("*****")
        # print(found_product['stock'])
        # print("*****")
    elif action == "subtract":
        found_product['stock'] -= quanty
        if found_product['stock'] < 0:
            found_product['stock'] = 0
        # print("*****")
        # print(found_product['stock'])
        # print("*****")
    # print("**********")
    # print(found_product['stock'])
    # print(found_product)
    # print("**********")
    return jsonify(found_product)

# Kalau ada kendala waktu implement feel free kontak kami lewat wa ya temen"

if __name__ == '__main__':
    app.run(debug=True)