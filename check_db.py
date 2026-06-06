import sys
sys.path.insert(0, '.')
from models.database import get_connection
conn = get_connection()
rows = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='products'").fetchall()
print(rows[0][0])
rows2 = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='transactions'").fetchall()
print(rows2[0][0])
conn.close()