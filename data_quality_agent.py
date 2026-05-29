from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, START, END


class DataQualityState(TypedDict):
    records: List[Dict[str, Any]]
    required_fields: List[str]

    missing_field_issues: List[Dict[str, Any]]
    duplicate_issues: List[Dict[str, Any]]
    invalid_amount_issues: List[Dict[str, Any]]
    invalid_date_issues: List[Dict[str, Any]]

    quality_score: float
    data_quality_summary: str


def validate_required_fields_node(state: DataQualityState) -> DataQualityState:
    issues = []

    for index, record in enumerate(state["records"]):
        for field in state["required_fields"]:
            if field not in record or record[field] in [None, ""]:
                issues.append({
                    "row": index,
                    "field": field,
                    "record": record
                })

    return {
        **state,
        "missing_field_issues": issues
    }


def detect_duplicates_node(state: DataQualityState) -> DataQualityState:
    seen = set()
    duplicates = []

    for index, record in enumerate(state["records"]):
        key = (
            record.get("date"),
            record.get("merchant"),
            record.get("amount")
        )

        if key in seen:
            duplicates.append({
                "row": index,
                "duplicate_key": key,
                "record": record
            })
        else:
            seen.add(key)

    return {
        **state,
        "duplicate_issues": duplicates
    }


def validate_amounts_node(state: DataQualityState) -> DataQualityState:
    issues = []

    for index, record in enumerate(state["records"]):
        amount = record.get("amount")

        try:
            float(amount)
        except (TypeError, ValueError):
            issues.append({
                "row": index,
                "amount": amount,
                "record": record
            })

    return {
        **state,
        "invalid_amount_issues": issues
    }


def validate_dates_node(state: DataQualityState) -> DataQualityState:
    from datetime import datetime

    issues = []

    for index, record in enumerate(state["records"]):
        date_value = record.get("date")

        try:
            datetime.fromisoformat(str(date_value))
        except (TypeError, ValueError):
            issues.append({
                "row": index,
                "date": date_value,
                "record": record
            })

    return {
        **state,
        "invalid_date_issues": issues
    }


def score_quality_node(state: DataQualityState) -> DataQualityState:
    total_records = len(state["records"])

    issue_count = (
        len(state["missing_field_issues"])
        + len(state["duplicate_issues"])
        + len(state["invalid_amount_issues"])
        + len(state["invalid_date_issues"])
    )

    if total_records == 0:
        score = 0.0
    else:
        score = max(0.0, 100.0 - ((issue_count / total_records) * 100.0))

    return {
        **state,
        "quality_score": score
    }


def summarize_quality_node(state: DataQualityState) -> DataQualityState:
    summary = f"""
Data Quality Summary

Records Checked: {len(state["records"])}
Quality Score: {state["quality_score"]:.1f}

Missing Field Issues: {len(state["missing_field_issues"])}
Duplicate Issues: {len(state["duplicate_issues"])}
Invalid Amount Issues: {len(state["invalid_amount_issues"])}
Invalid Date Issues: {len(state["invalid_date_issues"])}
""".strip()

    if state["missing_field_issues"]:
        summary += "\n\nMissing Field Issues:"
        for issue in state["missing_field_issues"]:
            summary += f"\n- Row {issue['row']}: missing {issue['field']}"

    if state["duplicate_issues"]:
        summary += "\n\nDuplicate Issues:"
        for issue in state["duplicate_issues"]:
            summary += f"\n- Row {issue['row']}: duplicate key {issue['duplicate_key']}"

    if state["invalid_amount_issues"]:
        summary += "\n\nInvalid Amount Issues:"
        for issue in state["invalid_amount_issues"]:
            summary += f"\n- Row {issue['row']}: invalid amount {issue['amount']}"

    if state["invalid_date_issues"]:
        summary += "\n\nInvalid Date Issues:"
        for issue in state["invalid_date_issues"]:
            summary += f"\n- Row {issue['row']}: invalid date {issue['date']}"

    return {
        **state,
        "data_quality_summary": summary
    }


def build_data_quality_graph():
    builder = StateGraph(DataQualityState)

    builder.add_node("validate_required_fields", validate_required_fields_node)
    builder.add_node("detect_duplicates", detect_duplicates_node)
    builder.add_node("validate_amounts", validate_amounts_node)
    builder.add_node("validate_dates", validate_dates_node)
    builder.add_node("score_quality", score_quality_node)
    builder.add_node("summarize_quality", summarize_quality_node)

    builder.add_edge(START, "validate_required_fields")
    builder.add_edge("validate_required_fields", "detect_duplicates")
    builder.add_edge("detect_duplicates", "validate_amounts")
    builder.add_edge("validate_amounts", "validate_dates")
    builder.add_edge("validate_dates", "score_quality")
    builder.add_edge("score_quality", "summarize_quality")
    builder.add_edge("summarize_quality", END)

    return builder.compile()


graph = build_data_quality_graph()