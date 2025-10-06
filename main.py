import os
import re
import sqlite3
import traceback
from typing import Any, Dict, List
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from statsmodels.tsa.arima.model import ARIMA

# ---------------- Config ----------------
DB_PATH = os.getenv("DB_PATH", "./northwind.db")
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "*")

app = FastAPI(title="Dynamic Sales Chatbot")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------- Request Model ----------------
class AskPayload(BaseModel):
    query: str

# ---------------- Helper Functions ----------------
def run_sql(sql: str) -> Dict[str, Any]:
    if not os.path.exists(DB_PATH):
        raise HTTPException(status_code=500, detail=f"Database not found: {DB_PATH}")
    try:
        with sqlite3.connect(DB_PATH) as con:
            con.row_factory = sqlite3.Row
            cur = con.execute(sql)
            rows = cur.fetchall()
            cols = [d[0] for d in cur.description] if cur.description else []
            data = [dict(zip(cols, [r[c] for c in cols])) for r in rows]
        return {"columns": cols, "rows": data}
    except sqlite3.Error as e:
        raise HTTPException(status_code=400, detail=f"SQL error: {e}")


def detect_query_type(query: str) -> str:
    q = query.lower()
    return "forecast" if any(w in q for w in ["forecast", "predict", "next month", "next quarter", "projection"]) else "normal"


def guess_chart(columns: List[str], query: str) -> str:
    q = query.lower()
    if "pie" in q or "distribution" in q:
        return "pie"
    if len(columns) >= 2:
        if columns[0].lower() in ("month", "date", "orderdate", "period"):
            return "line"
        if any(c.lower() in ("region", "category", "product", "customer", "country") for c in columns):
            return "bar"
    return "table"


def summarize(rows: List[Dict[str, Any]], columns: List[str]) -> str:
    if not rows or not columns:
        return "No data returned."
    if len(columns) >= 2:
        try:
            second_col = columns[1]
            top = max(rows, key=lambda r: float(r.get(second_col, 0) or 0))
            return f"Top {columns[0]} is '{top.get(columns[0])}' with {second_col} = {top.get(second_col)}."
        except:
            return f"Returned {len(rows)} rows across columns: {', '.join(columns)}."
    return f"Returned {len(rows)} rows for column: {columns[0]}."


def forecast_sales(sql: str, periods: int = 1) -> Dict[str, Any]:
    result = run_sql(sql)
    if result["columns"] != ["month", "sales"]:
        return result

    df = pd.DataFrame(result["rows"])
    df['sales'] = pd.to_numeric(df['sales'], errors='coerce')
    df = df.dropna()
    if df.empty:
        return result

    ts = pd.Series(df['sales'].values, index=pd.to_datetime(df['month']))
    forecast = ARIMA(ts, order=(1,1,1)).fit().forecast(steps=periods)

    # ✅ Use concat instead of append
    forecast_row = pd.DataFrame([{"month": "Forecast", "sales": round(forecast.iloc[-1], 2)}])
    df = pd.concat([df, forecast_row], ignore_index=True)

    return {"columns": ["month", "sales"], "rows": df.to_dict(orient="records")}


# ---------------- SQL Auto Case-Insensitive ----------------
def make_case_insensitive(sql: str) -> str:
    """
    Automatically make all string comparisons case-insensitive
    by appending COLLATE NOCASE to = and LIKE statements.
    """
    sql = re.sub(r"(\w+)\s*=\s*'([^']*)'", r"\1 COLLATE NOCASE = '\2'", sql)
    sql = re.sub(r"(\w+)\s+LIKE\s+'([^']*)'", r"\1 COLLATE NOCASE LIKE '\2'", sql)
    return sql


# ---------------- Dynamic SQL Builder ----------------
def build_sql(query: str, query_type: str) -> str:
    q = query.lower()
    where_clauses = []

    # Country filter
    country_match = re.search(r"from (\w+)", q)
    if country_match:
        where_clauses.append(f"c.Country='{country_match.group(1)}'")

    # Customer filter
    customer_match = re.search(r"customer (\w+)", q)
    if customer_match:
        where_clauses.append(f"c.CustomerID='{customer_match.group(1)}'")

    # Region filter
    region_match = re.findall(r"(?:region|shipregion) (\w+)", q)
    if region_match:
        region_filters = " OR ".join([f"o.ShipRegion='{r}'" for r in region_match])
        where_clauses.append(f"({region_filters})")

    # Time period filter
    date_match = re.search(r"last (\d+) (month|months|year|years|quarter|quarters)", q)
    if date_match:
        n = int(date_match.group(1))
        unit = date_match.group(2)
        if "month" in unit:
            where_clauses.append(f"o.OrderDate >= date('now','-{n} month')")
        elif "year" in unit:
            where_clauses.append(f"o.OrderDate >= date('now','-{n} year')")
        elif "quarter" in unit:
            where_clauses.append(f"o.OrderDate >= date('now','-{n*3} month')")

    # Top/Bottom N detection
    n_match = re.search(r"(top|bottom) (\d+)", q)
    top_bottom = None
    n_value = None
    if n_match:
        top_bottom = n_match.group(1)
        n_value = int(n_match.group(2))

    # Forecast query
    if query_type == "forecast":
        return """
        SELECT strftime('%Y-%m', o.OrderDate) AS month,
               SUM(od.UnitPrice*od.Quantity*(1-od.Discount)) AS sales
        FROM Orders o
        JOIN OrderDetails od ON o.OrderID=od.OrderID
        GROUP BY month
        ORDER BY month;
        """

    # Sales by category/product/customer/region
    if "sales" in q and ("category" in q or "product" in q or "customer" in q or "region" in q):
        base_sql = """
        SELECT {group_col}, SUM(od.UnitPrice*od.Quantity*(1-od.Discount)) AS TotalSales
        FROM OrderDetails od
        JOIN Products p ON od.ProductID=p.ProductID
        JOIN Categories c2 ON p.CategoryID=c2.CategoryID
        JOIN Orders o ON od.OrderID=o.OrderID
        JOIN Customers c ON o.CustomerID=c.CustomerID
        """
        if "category" in q:
            group_col = "c2.CategoryName"
        elif "product" in q:
            group_col = "p.ProductName"
        elif "customer" in q:
            group_col = "c.ContactName"
        elif "region" in q:
            group_col = "o.ShipRegion"
        else:
            group_col = "p.ProductName"

        sql = base_sql.replace("{group_col}", group_col)
        if where_clauses:
            sql += " WHERE " + " AND ".join(where_clauses)
        sql += f" GROUP BY {group_col} ORDER BY TotalSales {'DESC' if top_bottom=='top' else 'ASC' if top_bottom=='bottom' else 'DESC'}"
        if n_value:
            sql += f" LIMIT {n_value}"
        sql += ";"
        return sql

    # Default: return orders with optional filters
    sql = """
    SELECT o.OrderID, o.OrderDate, o.CustomerID, o.ShipCountry, o.ShipRegion
    FROM Orders o
    JOIN Customers c ON o.CustomerID=c.CustomerID
    """
    if where_clauses:
        sql += " WHERE " + " AND ".join(where_clauses)
    sql += " ORDER BY o.OrderDate DESC LIMIT 20;"
    return sql


# ---------------- Main Endpoint ----------------
@app.post("/ask")
def ask(payload: AskPayload):
    try:
        query_type = detect_query_type(payload.query)
        sql = build_sql(payload.query, query_type)

        # ✅ patch SQL before execution (case-insensitive)
        sql = make_case_insensitive(sql)

        result = run_sql(sql)

        if query_type == "forecast":
            result = forecast_sales(sql, periods=1)

        chart = guess_chart(result["columns"], payload.query)
        summary = summarize(result["rows"], result["columns"])
        return {
            "queryType": query_type,
            "sql": sql,
            "columns": result["columns"],
            "rows": result["rows"],
            "chartType": chart,
            "summary": summary
        }
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
def health():
    return {"status": "ok", "db_path": DB_PATH}
