from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, START, END


class ReconciliationState(TypedDict):
    source_records: List[Dict[str, Any]]
    target_records: List[Dict[str, Any]]

    matched_records: List[Dict[str, Any]]
    missing_in_target: List[Dict[str, Any]]
    missing_in_source: List[Dict[str, Any]]
    amount_mismatches: List[Dict[str, Any]]

    reconciliation_summary: str


def build_key(record: Dict[str, Any]) -> str:
    return f"{record.get('date')}|{record.get('merchant')}"


def reconcile_node(state: ReconciliationState) -> ReconciliationState:
    source_records = state["source_records"]
    target_records = state["target_records"]

    source_lookup = {
        build_key(record): record
        for record in source_records
    }

    target_lookup = {
        build_key(record): record
        for record in target_records
    }

    matched_records = []
    missing_in_target = []
    missing_in_source = []
    amount_mismatches = []

    for key, source in source_lookup.items():
        target = target_lookup.get(key)

        if target is None:
            missing_in_target.append(source)
            continue

        source_amount = float(source.get("amount", 0))
        target_amount = float(target.get("amount", 0))

        if source_amount != target_amount:
            amount_mismatches.append({
                "key": key,
                "source_amount": source_amount,
                "target_amount": target_amount,
                "source_record": source,
                "target_record": target
            })
        else:
            matched_records.append({
                "key": key,
                "source_record": source,
                "target_record": target
            })

    for key, target in target_lookup.items():
        if key not in source_lookup:
            missing_in_source.append(target)

    return {
        **state,
        "matched_records": matched_records,
        "missing_in_target": missing_in_target,
        "missing_in_source": missing_in_source,
        "amount_mismatches": amount_mismatches
    }


def summarize_reconciliation_node(state: ReconciliationState) -> ReconciliationState:
    summary = f"""
Reconciliation Summary

Matched Records: {len(state["matched_records"])}
Missing In Target: {len(state["missing_in_target"])}
Missing In Source: {len(state["missing_in_source"])}
Amount Mismatches: {len(state["amount_mismatches"])}
""".strip()

    if state["missing_in_target"]:
        summary += "\n\nMissing In Target:"
        for record in state["missing_in_target"]:
            summary += f"\n- {record}"

    if state["missing_in_source"]:
        summary += "\n\nMissing In Source:"
        for record in state["missing_in_source"]:
            summary += f"\n- {record}"

    if state["amount_mismatches"]:
        summary += "\n\nAmount Mismatches:"
        for mismatch in state["amount_mismatches"]:
            summary += (
                f"\n- {mismatch['key']}: "
                f"source={mismatch['source_amount']}, "
                f"target={mismatch['target_amount']}"
            )

    return {
        **state,
        "reconciliation_summary": summary
    }


def build_reconciliation_graph():
    builder = StateGraph(ReconciliationState)

    builder.add_node("reconcile", reconcile_node)
    builder.add_node("summarize_reconciliation", summarize_reconciliation_node)

    builder.add_edge(START, "reconcile")
    builder.add_edge("reconcile", "summarize_reconciliation")
    builder.add_edge("summarize_reconciliation", END)

    return builder.compile()


graph = build_reconciliation_graph()