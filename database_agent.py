from typing import TypedDict, List, Dict, Any
import sqlite3
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END

load_dotenv()

llm = ChatOpenAI(model="gpt-4.1-mini", temperature=0)

DB_FILE = "finintel_demo.db"


class State(TypedDict):
    business_id: int
    transactions: List[Dict[str, Any]]
    summary: Dict[str, Any]
    answer: str


def setup_database():
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                business_id INTEGER NOT NULL,
                date TEXT NOT NULL,
                merchant TEXT NOT NULL,
                amount REAL NOT NULL
            )
        """)

        conn.execute("DELETE FROM transactions")

        conn.executemany("""
            INSERT INTO transactions (business_id, date, merchant, amount)
            VALUES (?, ?, ?, ?)
        """, [
            (1, "2026-05-01", "Walmart", -125.50),
            (1, "2026-05-02", "Shell", -65.00),
            (1, "2026-05-03", "Vendor ABC", -2500.00),
            (2, "2026-05-01", "Amazon", -300.00),
        ])


def get_transactions_for_business(business_id: int) -> List[Dict[str, Any]]:
    with sqlite3.connect(DB_FILE) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT date, merchant, amount
            FROM transactions
            WHERE business_id = ?
            ORDER BY date
        """, (business_id,)).fetchall()

        return [dict(row) for row in rows]


def calculate_summary(transactions: List[Dict[str, Any]]) -> Dict[str, Any]:
    total = sum(tx["amount"] for tx in transactions)
    count = len(transactions)

    largest = max(
        transactions,
        key=lambda tx: abs(tx["amount"]),
        default=None
    )

    return {
        "transaction_count": count,
        "total_amount": total,
        "average_amount": total / count if count else 0,
        "largest_transaction": largest
    }


def load_transactions_node(state: State) -> State:
    transactions = get_transactions_for_business(state["business_id"])

    return {
        **state,
        "transactions": transactions
    }


def summarize_node(state: State) -> State:
    summary = calculate_summary(state["transactions"])

    return {
        **state,
        "summary": summary
    }


def explain_node(state: State) -> State:
    response = llm.invoke(
        f"""
You are FinIntel, an AI financial analyst.

Explain what stands out from this transaction summary.

Summary:
{state["summary"]}

Transactions:
{state["transactions"]}
"""
    )

    return {
        **state,
        "answer": response.content
    }


# setup_database()

def build_database_graph():
    setup_database()

    builder = StateGraph(State)

    builder.add_node("load_transactions", load_transactions_node)
    builder.add_node("summarize", summarize_node)
    builder.add_node("explain", explain_node)

    builder.add_edge(START, "load_transactions")
    builder.add_edge("load_transactions", "summarize")
    builder.add_edge("summarize", "explain")
    builder.add_edge("explain", END)

    return builder.compile()


graph = build_database_graph()


# if __name__ == "__main__":
#     result = graph.invoke({
#         "business_id": 1,
#         "transactions": [],
#         "summary": {},
#         "answer": ""
#     })

#     print("=== TRANSACTIONS ===")
#     print(result["transactions"])

#     print("\n=== SUMMARY ===")
#     print(result["summary"])

#     print("\n=== AI ANSWER ===")
#     print(result["answer"])