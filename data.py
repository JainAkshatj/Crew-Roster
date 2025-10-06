# import sqlite3
# import os
# import json

# DB_PATH = "northwind.db"  # replace with your actual path

# if not os.path.exists(DB_PATH):
#     raise FileNotFoundError(f"Database not found: {DB_PATH}")

# conn = sqlite3.connect(DB_PATH)
# conn.row_factory = sqlite3.Row
# cur = conn.cursor()

# # Step 1: Get all table names
# cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
# tables = [row["name"] for row in cur.fetchall()]

# all_data = {}

# for table in tables:
#     # Step 2: Get column names
#     cur.execute(f"PRAGMA table_info({table});")
#     columns = [col["name"] for col in cur.fetchall()]

#     # Step 3: Get all rows
#     cur.execute(f"SELECT * FROM {table};")
#     rows = [dict(row) for row in cur.fetchall()]

#     all_data[table] = {
#         "columns": columns,
#         "rows": rows
#     }

# conn.close()

# # Optional: Save to JSON for inspection
# with open("northwind_dump.json", "w", encoding="utf-8") as f:
#     json.dump(all_data, f, indent=4, ensure_ascii=False)

# print("Extracted tables:", list(all_data.keys()))
# print("Dump saved to northwind_dump.json")
