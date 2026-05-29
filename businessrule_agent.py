from typing import TypedDict, List, Dict, Any

from langgraph.graph import StateGraph, END


# ---------------------------------
# State Definition
# ---------------------------------
class State(TypedDict):
    question: str
    transaction: Dict[str, Any]
    rule_flags: List[str]
    answer: str


# ---------------------------------
# Business Rules Node
# ---------------------------------
def business_rules(state: State) -> State:
    transaction = state["transaction"]

    flags = []

    # Rule 1
    if transaction["amount"] > 10000:
        flags.append(
            "High-value transaction over $10,000"
        )

    # Rule 2
    if transaction["is_new_vendor"]:
        flags.append(
            "Transaction involves a new vendor"
        )

    # Rule 3
    if (
        transaction["category"] == "Professional Services"
        and transaction["amount"] > 5000
    ):
        flags.append(
            "Large professional-services expense"
        )

    # Rule 4
    if transaction["merchant"] == "Unknown":
        flags.append(
            "Unknown merchant detected"
        )

    return {
        **state,
        "rule_flags": flags
    }


# ---------------------------------
# Explanation Node
# ---------------------------------
def explain_rules(state: State) -> State:
    flags = state["rule_flags"]

    if not flags:
        answer = (
            "No business-rule issues were detected."
        )
    else:
        answer = (
            "The transaction was flagged for:\n- "
            + "\n- ".join(flags)
        )

    return {
        **state,
        "answer": answer
    }


# ---------------------------------
# Build Graph
# ---------------------------------
def build_business_rules_graph():
    graph = StateGraph(State)

    graph.add_node(
        "business_rules",
        business_rules
    )

    graph.add_node(
        "explain_rules",
        explain_rules
    )

    graph.set_entry_point(
        "business_rules"
    )

    graph.add_edge(
        "business_rules",
        "explain_rules"
    )

    graph.add_edge(
        "explain_rules",
        END
    )

    return graph.compile()

graph = build_business_rules_graph()


# # ---------------------------------
# # Test Input
# # ---------------------------------
# if __name__ == "__main__":

#     result = app.invoke({
#         "question": "Check this transaction",
#         "transaction": {
#             "amount": 12500,
#             "merchant": "ABC Consulting",
#             "category": "Professional Services",
#             "is_new_vendor": True
#         },
#         "rule_flags": [],
#         "answer": ""
#     })

#     print("\nRESULT")
#     print("------")
#     print(result["answer"])
