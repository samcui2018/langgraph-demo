from typing import TypedDict, Dict, Any
from datetime import datetime, timezone
import json
from pathlib import Path

from langgraph.graph import StateGraph, START, END


LOG_FILE = "agent_observability_log.jsonl"


class ObservabilityState(TypedDict):
    run_id: str
    question: str
    route: str
    input_data: Dict[str, Any]
    tool_result: str
    final_answer: str
    status: str
    error_message: str

    log_record: Dict[str, Any]
    log_written: bool


def build_log_record_node(state: ObservabilityState) -> ObservabilityState:
    now = datetime.now(timezone.utc).isoformat()

    log_record = {
        "timestamp_utc": now,
        "run_id": state.get("run_id", ""),
        "route": state.get("route", ""),
        "status": state.get("status", ""),
        "question": state.get("question", ""),
        "input_keys": list(state.get("input_data", {}).keys()),
        "tool_result_length": len(state.get("tool_result", "") or ""),
        "final_answer_length": len(state.get("final_answer", "") or ""),
        "error_message": state.get("error_message", "")
    }

    return {
        **state,
        "log_record": log_record
    }


def write_log_node(state: ObservabilityState) -> ObservabilityState:
    log_path = Path(LOG_FILE)

    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(state["log_record"]) + "\n")

    return {
        **state,
        "log_written": True
    }


def build_observability_graph():
    builder = StateGraph(ObservabilityState)

    builder.add_node("build_log_record", build_log_record_node)
    builder.add_node("write_log", write_log_node)

    builder.add_edge(START, "build_log_record")
    builder.add_edge("build_log_record", "write_log")
    builder.add_edge("write_log", END)

    return builder.compile()


graph = build_observability_graph()