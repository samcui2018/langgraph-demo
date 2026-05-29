from typing import List, TypedDict, Literal, Optional, Dict, Any
from langgraph.graph import StateGraph, END
from uuid import uuid4

from observability_agent import graph as observability_graph
from database_agent import graph as database_graph
from ocr_agent import graph as ocr_graph
from vector_agent import graph as vector_graph  
from api_agent import graph as api_graph
from calc_agent import graph as calc_graph
from businessrule_agent import graph as businessrule_graph
from governance_agent import graph as governance_graph
from retry_agent import graph as retry_graph
from retry_helper import run_with_retry
from human_approval_agent import graph as human_approval_graph
from security_agent import graph as security_graph
from reconciliation_agent import graph as reconciliation_graph
from data_quality_agent import graph as data_quality_graph

# ============================================================
# 1. State
# ============================================================

Route = Literal[
    "database",
    "api",
    "calculator",
    "vector_search",
    "ocr",
    "business_rules",
    "reconciliation",
    "general",
    "security_blocked",
    "data_quality"
]


class AgentState(TypedDict):
    question: str
    requested_agent: Optional[Route]
    route: Optional[Route]
    input_data: Dict[str, Any]
    tool_result: Optional[str]
    answer: Optional[str]
    human_approved: Optional[bool]

    # security agent fields
    security_flags: List[str]
    risk_level: str
    blocked: bool
    security_summary: str

    # optional approval fields
    requires_approval: bool
    approval_status: str
    approval_reasons: List[str]

#region ============================================================
# 2. Agent Implementations
def database_agent(question: str, input_data: Dict[str, Any]) -> str:
    business_id = input_data.get("business_id", 1)

    result = database_graph.invoke({
        "business_id": business_id,
        "transactions": [],
        "summary": {},
        "answer": ""
    })

    return result["answer"]

def ocr_agent(question: str, input_data: Dict[str, Any]) -> str:
    image_path = input_data.get("image_path", "")

    result = ocr_graph.invoke({
        "image_path": image_path,
        "extracted_text": "",
        "answer": ""
    })

    return result["answer"]

def vector_search_agent(question: str, input_data: Dict[str, Any]) -> str:
    result = vector_graph.invoke({
        "question": question,
        "context": [],
        "answer": ""
    })
    return result["answer"]

def api_agent(question: str, input_data: Dict[str, Any]) -> str:
    result = api_graph.invoke({
        **input_data,
        "api_data": {},
        "answer": ""
    })

    return result["answer"]

def calculator_agent(question: str, input_data: Dict[str, Any]) -> str:
    result = calc_graph.invoke({
        **input_data,
        "calculations": {},
        "answer": ""
    })

    calculations = result["calculations"]

    return f"""
    Profit: {calculations["profit"]}

    Profit Margin: {calculations["profit_margin"]:.2%}

    Average Revenue Per Transaction:
    {calculations["average_revenue_per_transaction"]:.2f}
    """.strip()


def business_rules_agent(question: str, input_data: Dict[str, Any]) -> str:
    result = businessrule_graph.invoke({
        "transaction": input_data.get("transaction", {}),
        "rule_flags": []
    })
    return result["rule_flags"] or "No rule violations found."


def general_agent(question: str, input_data: Dict[str, Any]) -> str:
    return f"[General Agent] I can answer generally: {question}"

def governance_agent(
    question: str,
    route: str,
    input_data: Dict[str, Any],
    tool_result: str
) -> str:
    result = governance_graph.invoke({
        "question": question,
        "route": route,
        "input_data": input_data,
        "tool_result": tool_result,
        "issues": [],
        "requires_human_review": False,
        "risk_level": "low",
        "governance_summary": ""
    })

    return result["governance_summary"]

def human_approval_agent(
    question: str,
    route: str,
    input_data: Dict[str, Any],
    tool_result: str,
    human_approved: bool | None
) -> Dict[str, Any]:

    result = human_approval_graph.invoke({
        "question": question,
        "route": route,
        "input_data": input_data,
        "tool_result": tool_result,

        "human_approved": human_approved,

        "requires_approval": False,
        "approval_reasons": [],
        "approval_status": "",
        "approval_summary": ""
    })

    return result

def observability_agent(
        question: str,
        route: str,
        input_data: Dict[str, Any],
        tool_result: str,
        final_answer: str,
        status: str = "success",
        error_message: str = ""
    ) -> Dict[str, Any]:

    result = observability_graph.invoke({
        "run_id": str(uuid4()),
        "question": question,
        "route": route or "",
        "input_data": input_data,
        "tool_result": tool_result or "",
        "final_answer": final_answer or "",
        "status": status,
        "error_message": error_message,
        "log_record": {},
        "log_written": False
    })

    return result

def security_agent(
    question: str,
    route: str,
    input_data: Dict[str, Any]
    ) -> Dict[str, Any]:

    return security_graph.invoke({
        "question": question,
        "route": route or "",
        "input_data": input_data,
        "security_flags": [],
        "risk_level": "low",
        "blocked": False,
        "security_summary": ""
    })
def reconciliation_agent(question: str, input_data: Dict[str, Any]) -> str:
    result = reconciliation_graph.invoke({
        "source_records": input_data.get("source_records", []),
        "target_records": input_data.get("target_records", []),
        "matched_records": [],
        "missing_in_target": [],
        "missing_in_source": [],
        "amount_mismatches": [],
        "reconciliation_summary": ""
    })

    return result["reconciliation_summary"]
def data_quality_agent(question: str, input_data: Dict[str, Any]) -> str:
    result = data_quality_graph.invoke({
        "records": input_data.get("records", []),
        "required_fields": input_data.get(
            "required_fields",
            ["date", "merchant", "amount"]
        ),
        "missing_field_issues": [],
        "duplicate_issues": [],
        "invalid_amount_issues": [],
        "invalid_date_issues": [],
        "quality_score": 0.0,
        "data_quality_summary": ""
    })

    return result["data_quality_summary"]
#endregion 


# ============================================================
# Supervisor / Orchestrator Router
# ============================================================

def supervisor_node(state: AgentState) -> AgentState:
    requested_agent = state.get("requested_agent")

    route = requested_agent or "general"

    security_result = security_agent(
        question=state["question"],
        route=route,
        input_data=state["input_data"]
    )

    if security_result["blocked"]:
        return {
            **state,
            "route": "security_blocked",
            "tool_result": security_result["security_summary"]
        }

    if requested_agent:
        return {
            **state,
            "route": requested_agent
        }

    question = state["question"].lower()

    if any(word in question for word in ["sql", "database", "transaction", "spending", "merchant"]):
        route = "database"
    elif any(word in question for word in ["api", "weather", "external", "endpoint", "http"]):
        route = "api"
    elif any(word in question for word in ["calculate", "calculator", "sum", "average", "total", "percent"]):
        route = "calculator"
    elif any(word in question for word in ["vector", "semantic", "search documents", "similar", "embedding"]):
        route = "vector_search"
    elif any(word in question for word in ["ocr", "image", "pdf", "receipt", "invoice", "statement"]):
        route = "ocr"
    elif any(word in question for word in ["rule", "rules", "flag", "policy", "violation", "suspicious"]):
        route = "business_rules"
    elif any(word in question for word in ["reconcile", "reconciliation", "match records", "compare records"]):
        route = "reconciliation"
    elif any(word in question for word in ["data quality", "validate data", "bad records", "duplicates", "missing fields"]):
        route = "data_quality"
    else:
        route = "general"

    return {
        **state,
        "route": route
    }

def route_decision(state: AgentState) -> Route:
    return state["route"] or "general"

#region ============================================================
# Nodes
# ============================================================

def database_node(state: AgentState) -> AgentState:
    # result = database_agent(
    #     state["question"],
    #     state["input_data"]
    # )
    result = run_with_retry("database", database_agent, state["question"], state["input_data"])
    return {
        **state,
        "tool_result": result
    }


def api_node(state: AgentState) -> AgentState:
    # result = api_agent(
    #     state["question"],
    #     state["input_data"]
    # )
    result = run_with_retry("api", api_agent, state["question"], state["input_data"])
    return {
        **state,
        "tool_result": result
    }


def calculator_node(state: AgentState) -> AgentState:
    # result = calculator_agent(
    #     state["question"],
    #     state["input_data"]
    # )
    result = run_with_retry("calculator", calculator_agent, state["question"], state["input_data"])
    return {
        **state,
        "tool_result": result
    }


def vector_search_node(state: AgentState) -> AgentState:
    # result = vector_search_agent(
    #     state["question"],
    #     state["input_data"]
    # )
    result = run_with_retry("vector_search", vector_search_agent, state["question"], state["input_data"])
    return {
        **state,
        "tool_result": result
    }


def ocr_node(state: AgentState) -> AgentState:
    # result = ocr_agent(
    #     state["question"],
    #     state["input_data"]
    # )
    result = run_with_retry(
        route="ocr",
        agent_func=ocr_agent,
        question=state["question"],
        input_data=state["input_data"],
        max_attempts=2
    )
    return {
        **state,
        "tool_result": result
    }


def business_rules_node(state: AgentState) -> AgentState:
    # result = business_rules_agent(
    #     state["question"],
    #     state["input_data"]
    # )
    result = run_with_retry("business_rules", business_rules_agent, state["question"], state["input_data"])
    return {
        **state,
        "tool_result": result
    }


def general_node(state: AgentState) -> AgentState:
    result = general_agent(
        state["question"],
        state["input_data"]
    )

    return {
        **state,
        "tool_result": result
    }

def security_blocked_node(state: AgentState) -> AgentState:
    return {
        **state,
        "tool_result": state["tool_result"] or "Request blocked by security agent."
    }
def reconciliation_node(state: AgentState) -> AgentState:
    result = run_with_retry(
        route="reconciliation",
        agent_func=reconciliation_agent,
        question=state["question"],
        input_data=state["input_data"]
    )

    return {
        **state,
        "tool_result": result
    }
def data_quality_node(state: AgentState) -> AgentState:
    result = run_with_retry(
        route="data_quality",
        agent_func=data_quality_agent,
        question=state["question"],
        input_data=state["input_data"]
    )

    return {
        **state,
        "tool_result": result
    }
# ============================================================
# 5. Final Response Node
# ============================================================

def final_response_node(state: AgentState) -> AgentState:

    if state["route"] == "security_blocked":
        answer = f"""
            Route selected: {state["route"]}

            {state["tool_result"]}

            Final Decision:
            REQUEST BLOCKED BY SECURITY AGENT
            """.strip()

        return {
            **state,
            "answer": answer
        }

    governance_summary = governance_agent(
        question=state["question"],
        route=state["route"],
        input_data=state["input_data"],
        tool_result=state["tool_result"] or ""
    )

    approval_result = human_approval_agent(
        question=state["question"],
        route=state["route"],
        input_data=state["input_data"],
        tool_result=state["tool_result"] or "",
        human_approved=state.get("human_approved")
    )

    if approval_result["approval_status"] == "pending":
        answer = f"""
            Route selected: {state["route"]}

            Agent Result:
            {state["tool_result"]}

            Final Decision:
            WAITING FOR HUMAN APPROVAL

            {approval_result["approval_summary"]}

            {governance_summary}
            """.strip()

    elif approval_result["approval_status"] == "rejected":
        answer = f"""
            Route selected: {state["route"]}

            Agent Result:
            {state["tool_result"]}

            Final Decision:
            REJECTED BY HUMAN REVIEWER

            {approval_result["approval_summary"]}

            {governance_summary}
            """.strip()

    else:
        answer = f"""
            Route selected: {state["route"]}

            Agent Result:
            {state["tool_result"]}

            Governance:
            {governance_summary}

            Approval:
            {approval_result["approval_status"]}
            """.strip()

    return {
        **state,
        "answer": answer
    }
#endregion

# ============================================================
# 6. Build LangGraph
# ============================================================

graph = StateGraph(AgentState)

graph.add_node("supervisor", supervisor_node)

graph.add_node("security_blocked_agent", security_blocked_node)

graph.add_node("database_agent", database_node)
graph.add_node("api_agent", api_node)
graph.add_node("calculator_agent", calculator_node)
graph.add_node("vector_search_agent", vector_search_node)
graph.add_node("ocr_agent", ocr_node)
graph.add_node("business_rules_agent", business_rules_node)
graph.add_node("general_agent", general_node)

graph.add_node("final_response", final_response_node)
graph.add_node("reconciliation_agent", reconciliation_node)
graph.add_node("data_quality_agent", data_quality_node)

graph.set_entry_point("supervisor")

graph.add_conditional_edges(
    "supervisor",
    route_decision,
    {
        "database": "database_agent",
        "api": "api_agent",
        "calculator": "calculator_agent",
        "vector_search": "vector_search_agent",
        "ocr": "ocr_agent",
        "business_rules": "business_rules_agent",
        "general": "general_agent",
        "security_blocked": "security_blocked_agent",
        "reconciliation": "reconciliation_agent",
        "data_quality": "data_quality_agent"
    }
)

graph.add_edge("database_agent", "final_response")
graph.add_edge("api_agent", "final_response")
graph.add_edge("calculator_agent", "final_response")
graph.add_edge("vector_search_agent", "final_response")
graph.add_edge("ocr_agent", "final_response")
graph.add_edge("business_rules_agent", "final_response")
graph.add_edge("general_agent", "final_response")
graph.add_edge("security_blocked_agent", "final_response")
graph.add_edge("reconciliation_agent", "final_response")
graph.add_edge("data_quality_agent", "final_response")

graph.add_edge("final_response", END)

app = graph.compile()

