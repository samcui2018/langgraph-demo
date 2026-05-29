from typing import TypedDict, Dict, Any
from langgraph.graph import StateGraph, START, END


class State(TypedDict):
    revenue: float
    cost: float
    transaction_count: int
    calculations: Dict[str, Any]


def calculate_metrics_node(state: State) -> State:
    revenue = state["revenue"]
    cost = state["cost"]
    transaction_count = state["transaction_count"]

    profit = revenue - cost
    profit_margin = profit / revenue if revenue else 0
    average_revenue_per_transaction = (
        revenue / transaction_count if transaction_count else 0
    )

    return {
        **state,
        "calculations": {
            "profit": profit,
            "profit_margin": profit_margin,
            "average_revenue_per_transaction": average_revenue_per_transaction
        }
    }

def build_calculator_graph():
    builder = StateGraph(State)

    builder.add_node("calculate_metrics", calculate_metrics_node)

    builder.add_edge(START, "calculate_metrics")
    builder.add_edge("calculate_metrics", END)

    return builder.compile()

graph = build_calculator_graph()

# result = graph.invoke({
#     "revenue": 12500.00,
#     "cost": 8900.00,
#     "transaction_count": 250,
#     "calculations": {}
# })

# print(result["calculations"])

# {
#     "revenue": 12500.00,
#     "cost": 8900.00,
#     "transaction_count": 250,
#     "calculations": {}
# }