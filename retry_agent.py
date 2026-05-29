from typing import TypedDict, List
from langgraph.graph import StateGraph, START, END


class RetryState(TypedDict):
    route: str
    attempt: int
    max_attempts: int
    error_message: str
    should_retry: bool
    retry_reason: str
    retry_issues: List[str]


def classify_error_node(state: RetryState) -> RetryState:
    error = state.get("error_message", "").lower()
    issues = []

    should_retry = False
    reason = "No retry needed."

    transient_keywords = [
        "timeout",
        "temporarily",
        "connection",
        "rate limit",
        "429",
        "503",
        "502",
        "network",
        "service unavailable"
    ]

    permanent_keywords = [
        "file not found",
        "no such file",
        "invalid api key",
        "unauthorized",
        "permission",
        "schema",
        "keyerror",
        "missing required"
    ]

    if not error:
        return {
            **state,
            "should_retry": False,
            "retry_reason": "No error was reported.",
            "retry_issues": []
        }

    if any(word in error for word in permanent_keywords):
        issues.append("Error appears permanent and should not be retried.")
        should_retry = False
        reason = "Permanent error detected."

    elif any(word in error for word in transient_keywords):
        issues.append("Error appears transient and may succeed on retry.")
        should_retry = True
        reason = "Transient error detected."

    else:
        issues.append("Unknown error type. Retry once if attempts remain.")
        should_retry = True
        reason = "Unknown error type."

    if state["attempt"] >= state["max_attempts"]:
        should_retry = False
        issues.append("Maximum retry attempts reached.")
        reason = "Retry limit reached."

    return {
        **state,
        "should_retry": should_retry,
        "retry_reason": reason,
        "retry_issues": issues
    }


def build_retry_graph():
    builder = StateGraph(RetryState)

    builder.add_node("classify_error", classify_error_node)

    builder.add_edge(START, "classify_error")
    builder.add_edge("classify_error", END)

    return builder.compile()


graph = build_retry_graph()