import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "products.db")

def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    conn = get_connection()
    c = conn.cursor()

    # 用户表
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin','operator'))
        )
    """)

    # 商品表
    c.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            name TEXT NOT NULL,
            model TEXT,
            stock INTEGER DEFAULT 0,
            sold INTEGER DEFAULT 0,
            price REAL DEFAULT 0,
            cost REAL DEFAULT 0,
            location TEXT,
            supplier TEXT,
            supplier_phone TEXT,
            image_path TEXT,
            remark TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 流水记录表（销货增加客户信息、付款信息、销售编号）
    c.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            product_model TEXT,
            type TEXT NOT NULL CHECK(type IN ('buy','sell')),
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            operator TEXT NOT NULL,
            customer_name TEXT,
            customer_address TEXT,
            customer_phone TEXT,
            payment_status TEXT DEFAULT '未付款',
            paid_amount REAL DEFAULT 0,
            sale_no TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)

    # 插入默认账户
    c.execute("SELECT COUNT(*) FROM users")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO users VALUES (NULL,?,?,?)", ("admin","admin123","admin"))
        c.execute("INSERT INTO users VALUES (NULL,?,?,?)", ("operator","op123456","operator"))

    conn.commit()
    conn.close()

def get_users():
    conn = get_connection()
    rows = conn.execute("SELECT id,username,password,role FROM users").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def add_product(category, name, model, stock, price, cost, location, supplier, supplier_phone, image_path, remark):
    conn = get_connection()
    conn.execute("""
        INSERT INTO products (category,name,model,stock,price,cost,location,supplier,supplier_phone,image_path,remark)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)
    """, (category,name,model,stock,price,cost,location,supplier,supplier_phone,image_path,remark))
    conn.commit()
    conn.close()

def update_product(pid, name, model, stock, sold, price, cost, location, supplier, supplier_phone, image_path, remark):
    conn = get_connection()
    conn.execute("""
        UPDATE products SET name=?,model=?,stock=?,sold=?,price=?,cost=?,location=?,supplier=?,supplier_phone=?,image_path=?,remark=?
        WHERE id=?
    """, (name,model,stock,sold,price,cost,location,supplier,supplier_phone,image_path,remark,pid))
    conn.commit()
    conn.close()

def delete_product(pid):
    conn = get_connection()
    conn.execute("DELETE FROM products WHERE id=?", (pid,))
    conn.commit()
    conn.close()

def get_products_by_category(category):
    conn = get_connection()
    rows = conn.execute("""
        SELECT id,category,name,model,stock,sold,price,cost,location,supplier,supplier_phone,image_path,remark
        FROM products WHERE category=? ORDER BY id DESC
    """, (category,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_products():
    """取全部商品(不限分类),按分类→ID 倒序排。供搜索跨分类用。"""
    conn = get_connection()
    rows = conn.execute("""
        SELECT id,category,name,model,stock,sold,price,cost,location,supplier,supplier_phone,image_path,remark
        FROM products ORDER BY category, id DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def record_transaction(pid, pname, pmodel, typ, qty, price, operator,
                       customer_name="", customer_address="", customer_phone="",
                       payment_status="", paid_amount=0, sale_no=""):
    """记录一笔交易并同步库存。

    卖出时若库存不足,抛 ValueError,流水和库存均不写入。
    INSERT + UPDATE 放在同一事务中,任一失败整体回滚。
    """
    conn = get_connection()
    try:
        if typ == "sell":
            row = conn.execute("SELECT stock FROM products WHERE id=?", (pid,)).fetchone()
            if row is None:
                raise ValueError(f"商品 id={pid} 不存在")
            if row["stock"] < qty:
                raise ValueError(f"库存不足:当前 {row['stock']},需要 {qty}")
        with conn:  # 自动 commit/rollback,保证流水与库存原子更新
            conn.execute("""
                INSERT INTO transactions (product_id,product_name,product_model,type,quantity,price,operator,
                customer_name,customer_address,customer_phone,payment_status,paid_amount,sale_no)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (pid,pname,pmodel,typ,qty,price,operator,
                  customer_name,customer_address,customer_phone,payment_status,paid_amount,sale_no))
            if typ == "buy":
                conn.execute("UPDATE products SET stock=stock+? WHERE id=?", (qty,pid))
            else:
                conn.execute("UPDATE products SET stock=stock-?,sold=sold+? WHERE id=?", (qty,qty,pid))
    finally:
        conn.close()

def delete_transaction(tid):
    """删除一笔流水并回退库存。
    - 进货: stock -= qty
    - 销货: stock += qty, sold -= qty
    用 conn 事务保证原子性,任一失败整体回滚。
    """
    conn = get_connection()
    try:
        with conn:  # 自动 commit/rollback,保证流水与库存原子更新
            row = conn.execute(
                "SELECT product_id, type, quantity FROM transactions WHERE id=?",
                (tid,)
            ).fetchone()
            if row is None:
                raise ValueError(f"流水 id={tid} 不存在")
            pid, typ, qty = row["product_id"], row["type"], row["quantity"]
            if typ == "buy":
                conn.execute("UPDATE products SET stock=stock-? WHERE id=?", (qty, pid))
            else:
                conn.execute(
                    "UPDATE products SET stock=stock+?, sold=sold-? WHERE id=?",
                    (qty, qty, pid)
                )
            conn.execute("DELETE FROM transactions WHERE id=?", (tid,))
    finally:
        conn.close()

def fix_transaction(tid, new_qty):
    conn = get_connection()
    row = conn.execute("SELECT product_id,type,quantity FROM transactions WHERE id=?",(tid,)).fetchone()
    if row:
        diff = new_qty - row["quantity"]
        if row["type"] == "buy":
            conn.execute("UPDATE products SET stock=stock+? WHERE id=?",(diff,row["product_id"]))
        else:
            conn.execute("UPDATE products SET stock=stock-?,sold=sold+? WHERE id=?",(diff,diff,row["product_id"]))
        conn.execute("UPDATE transactions SET quantity=? WHERE id=?",(new_qty,tid))
    conn.commit()
    conn.close()

def get_transactions(pid=None, typ=None, date_from=None, date_to=None,
                     product_name=None, product_model=None,
                     customer_name=None, customer_address=None,
                     customer_phone=None, payment_status=None):
    conn = get_connection()
    q = """SELECT id,product_id,product_name,product_model,type,quantity,price,operator,
           customer_name,customer_address,customer_phone,payment_status,paid_amount,sale_no,created_at
           FROM transactions WHERE 1=1"""
    params = []
    if pid: q += " AND product_id=?"; params.append(pid)
    if typ: q += " AND type=?"; params.append(typ)
    if date_from: q += " AND created_at>=?"; params.append(date_from)
    if date_to: q += " AND created_at<=?"; params.append(date_to)
    if product_name: q += " AND product_name LIKE ?"; params.append(f"%{product_name}%")
    if product_model: q += " AND product_model LIKE ?"; params.append(f"%{product_model}%")
    if customer_name: q += " AND customer_name LIKE ?"; params.append(f"%{customer_name}%")
    if customer_address: q += " AND customer_address LIKE ?"; params.append(f"%{customer_address}%")
    if customer_phone: q += " AND customer_phone LIKE ?"; params.append(f"%{customer_phone}%")
    if payment_status: q += " AND payment_status=?"; params.append(payment_status)
    q += " ORDER BY created_at DESC"
    rows = conn.execute(q, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def generate_sale_no():
    return f"ST{datetime.now().strftime('%Y%m%d%H%M%S')}"