from typing import Callable, Dict, Any
from retry_agent import graph as retry_graph


def run_with_retry(
    route: str,
    agent_func: Callable[[str, Dict[str, Any]], str],
    question: str,
    input_data: Dict[str, Any],
    max_attempts: int = 2
) -> str:
    attempt = 1

    while attempt <= max_attempts:
        try:
            return agent_func(question, input_data)

        except Exception as ex:
            error_message = str(ex)

            retry_result = retry_graph.invoke({
                "route": route,
                "attempt": attempt,
                "max_attempts": max_attempts,
                "error_message": error_message,
                "should_retry": False,
                "retry_reason": "",
                "retry_issues": []
            })

            if not retry_result["should_retry"]:
                return f"""
                    Agent failed.

                    Route: {route}
                    Attempt: {attempt}
                    Error: {error_message}

                    Retry Decision:
                    {retry_result["retry_reason"]}

                    Issues:
                    - {chr(10).join(retry_result["retry_issues"])}
                    """.strip()

            attempt += 1

    return f"Agent failed after {max_attempts} attempts."