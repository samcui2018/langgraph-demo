from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, START, END


class HumanApprovalState(TypedDict):
    question: str
    route: str
    input_data: Dict[str, Any]
    tool_result: str

    human_approved: bool | None

    requires_approval: bool
    approval_reasons: List[str]
    approval_status: str
    approval_summary: str


def approval_check_node(state: HumanApprovalState) -> HumanApprovalState:
    question = state.get("question", "").lower()
    route = state.get("route", "")
    tool_result = state.get("tool_result", "") or ""

    reasons = []
    requires_approval = False

    high_risk_words = [
        "delete",
        "send",
        "approve",
        "transfer",
        "refund",
        "payment",
        "wire",
        "withdraw",
        "archive",
        "email"
    ]

    if any(word in question for word in high_risk_words):
        requires_approval = True
        reasons.append("Request appears to involve a high-risk business action.")

    if route in ["api", "database"] and any(word in question for word in ["update", "insert", "delete"]):
        requires_approval = True
        reasons.append("Request may modify external or database state.")

    if "failed" in tool_result.lower() or "error" in tool_result.lower():
        requires_approval = True
        reasons.append("Tool result contains an error or failure.")

    if not reasons:
        reasons.append("No human approval required.")

    # approval_status = "pending" if requires_approval else "not_required"
    if not requires_approval:
        approval_status = "not_required"

    elif state["human_approved"] is None:
        approval_status = "pending"

    elif state["human_approved"]:
        approval_status = "approved"

    else:
        approval_status = "rejected"

    return {
        **state,
        "requires_approval": requires_approval,
        "approval_reasons": reasons,
        "approval_status": approval_status
    }


def approval_summary_node(state: HumanApprovalState) -> HumanApprovalState:
    summary = f"""
Human Approval Review
Requires Approval: {state["requires_approval"]}
Approval Status: {state["approval_status"]}

Reasons:
- {chr(10).join(state["approval_reasons"])}
""".strip()

    return {
        **state,
        "approval_summary": summary
    }


def build_human_approval_graph():
    builder = StateGraph(HumanApprovalState)

    builder.add_node("approval_check", approval_check_node)
    builder.add_node("approval_summary", approval_summary_node)

    builder.add_edge(START, "approval_check")
    builder.add_edge("approval_check", "approval_summary")
    builder.add_edge("approval_summary", END)

    return builder.compile()


graph = build_human_approval_graph()