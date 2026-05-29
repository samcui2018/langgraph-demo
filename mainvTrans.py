from typing import TypedDict, List, Dict, Any
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END

load_dotenv()

llm = ChatOpenAI(model="gpt-4.1-mini", temperature=0)


class State(TypedDict):
    transactions: List[Dict[str, Any]]
    summary: Dict[str, Any]
    answer: str


# Normal Python function
def calculate_summary(transactions: List[Dict[str, Any]]) -> Dict[str, Any]:
    total = sum(tx["amount"] for tx in transactions)
    count = len(transactions)
    avg = total / count if count else 0

    largest = max(transactions, key=lambda tx: abs(tx["amount"]))

    return {
        "transaction_count": count,
        "total_amount": total,
        "average_amount": avg,
        "largest_transaction": largest
    }


# LangGraph node that calls the Python function
def calculate_spending_summary(state: State) -> State:
    summary = calculate_summary(state["transactions"])

    return {
        **state,
        "summary": summary
    }


def generate_answer(state: State) -> State:
    response = llm.invoke(
        f"""
You are a financial analyst.

Based on this transaction summary, explain what stands out.

Summary:
{state["summary"]}
"""
    )

    return {
        **state,
        "answer": response.content
    }


builder = StateGraph(State)

builder.add_node("calculate_spending_summary", calculate_spending_summary)
builder.add_node("generate_answer", generate_answer)

builder.add_edge(START, "calculate_spending_summary")
builder.add_edge("calculate_spending_summary", "generate_answer")
builder.add_edge("generate_answer", END)

graph = builder.compile()

result = graph.invoke({
    "transactions": [
        {"date": "2026-05-01", "merchant": "Walmart", "amount": -125.50},
        {"date": "2026-05-02", "merchant": "Shell", "amount": -65.00},
        {"date": "2026-05-03", "merchant": "Vendor ABC", "amount": -2500.00}
    ],
    "summary": {},
    "answer": ""
})

print(result["summary"])
print("\n=== AI ANSWER ===\n")
print(result["answer"])