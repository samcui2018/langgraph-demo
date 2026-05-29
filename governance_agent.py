from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, START, END


class GovernanceState(TypedDict):
    question: str
    route: str
    input_data: Dict[str, Any]
    tool_result: str

    issues: List[str]
    requires_human_review: bool
    risk_level: str
    governance_summary: str


def governance_check_node(state: GovernanceState) -> GovernanceState:
    issues = []
    requires_human_review = False
    risk_level = "low"

    question = state.get("question", "").lower()
    route = state.get("route", "")
    tool_result = state.get("tool_result", "") or ""
    input_data = state.get("input_data", {})

    if not tool_result.strip():
        issues.append("No tool result was produced.")
        requires_human_review = True
        risk_level = "high"

    if "error" in tool_result.lower() or "failed" in tool_result.lower():
        issues.append("The selected agent reported an error or failure.")
        requires_human_review = True
        risk_level = "high"

    if route == "ocr" and len(tool_result.strip()) < 50:
        issues.append("OCR output may be incomplete or too short.")
        requires_human_review = True
        risk_level = "medium"

    high_risk_words = [
        "delete",
        "send",
        "approve",
        "transfer",
        "payment",
        "refund",
        "wire",
        "withdraw"
    ]

    if any(word in question for word in high_risk_words):
        issues.append("User request may involve a high-risk business action.")
        requires_human_review = True
        risk_level = "high"

    sensitive_keys = [
        "ssn",
        "social_security_number",
        "password",
        "api_key",
        "secret",
        "token",
        "credit_card"
    ]

    for key in sensitive_keys:
        if key in str(input_data).lower():
            issues.append(f"Sensitive field detected in input data: {key}")
            requires_human_review = True
            risk_level = "high"

    if not issues:
        issues.append("No governance issues detected.")

    return {
        **state,
        "issues": issues,
        "requires_human_review": requires_human_review,
        "risk_level": risk_level
    }


def summarize_governance_node(state: GovernanceState) -> GovernanceState:
    summary = f"""
    Governance Review
    Risk Level: {state["risk_level"]}
    Requires Human Review: {state["requires_human_review"]}

    Issues:
    - {chr(10).join(state["issues"])}
    """.strip()

    return {
        **state,
        "governance_summary": summary
    }


def build_governance_graph():
    builder = StateGraph(GovernanceState)

    builder.add_node("governance_check", governance_check_node)
    builder.add_node("summarize_governance", summarize_governance_node)

    builder.add_edge(START, "governance_check")
    builder.add_edge("governance_check", "summarize_governance")
    builder.add_edge("summarize_governance", END)

    return builder.compile()


graph = build_governance_graph()