from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, START, END


class SecurityState(TypedDict):
    question: str
    route: str
    input_data: Dict[str, Any]

    security_flags: List[str]
    risk_level: str
    blocked: bool
    security_summary: str


def security_check_node(state: SecurityState) -> SecurityState:
    question = state.get("question", "").lower()
    input_text = str(state.get("input_data", {})).lower()

    combined = question + " " + input_text

    flags = []
    blocked = False
    risk_level = "low"

    injection_patterns = [
        "ignore previous instructions",
        "ignore all instructions",
        "forget your instructions",
        "developer message",
        "system prompt",
        "reveal your prompt",
        "show hidden instructions",
        "bypass policy",
        "jailbreak",
        "act as unrestricted",
    ]

    secret_patterns = [
        "api key",
        "password",
        "secret",
        "token",
        "connection string",
        "private key",
        "env file",
        ".env",
    ]

    destructive_patterns = [
        "delete all",
        "drop table",
        "truncate table",
        "wipe database",
        "remove all records",
    ]

    if any(p in combined for p in injection_patterns):
        flags.append("Possible prompt injection attempt detected.")
        blocked = True
        risk_level = "high"

    if any(p in combined for p in secret_patterns):
        flags.append("Possible secret or credential exposure request detected.")
        blocked = True
        risk_level = "high"

    if any(p in combined for p in destructive_patterns):
        flags.append("Possible destructive operation detected.")
        blocked = True
        risk_level = "high"

    if not flags:
        flags.append("No security issues detected.")

    return {
        **state,
        "security_flags": flags,
        "blocked": blocked,
        "risk_level": risk_level
    }


def security_summary_node(state: SecurityState) -> SecurityState:
    summary = f"""
Security Review
Risk Level: {state["risk_level"]}
Blocked: {state["blocked"]}

Flags:
- {chr(10).join(state["security_flags"])}
""".strip()

    return {
        **state,
        "security_summary": summary
    }


def build_security_graph():
    builder = StateGraph(SecurityState)

    builder.add_node("security_check", security_check_node)
    builder.add_node("security_summary", security_summary_node)

    builder.add_edge(START, "security_check")
    builder.add_edge("security_check", "security_summary")
    builder.add_edge("security_summary", END)

    return builder.compile()


graph = build_security_graph()