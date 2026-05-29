from typing import TypedDict, Literal
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END

load_dotenv()

llm = ChatOpenAI(
    model="gpt-4.1-mini",
    temperature=0
)


class State(TypedDict):
    question: str
    category: str
    answer: str


def classify_question(state: State) -> State:
    response = llm.invoke(
        f"""
Classify this question as either:
- finance
- general

Return ONLY one word.

Question:
{state["question"]}
"""
    )

    category = response.content.strip().lower()

    print(f"\n[Classifier] Category = {category}")

    return {
        **state,
        "category": category
    }


def finance_answer(state: State) -> State:
    response = llm.invoke(
        f"""
You are a senior financial analyst.

Provide a concise and practical answer.

Question:
{state["question"]}
"""
    )

    return {
        **state,
        "answer": response.content
    }


def general_answer(state: State) -> State:
    response = llm.invoke(state["question"])

    return {
        **state,
        "answer": response.content
    }


def route_question(
    state: State
) -> Literal["finance_answer", "general_answer"]:

    if state["category"] == "finance":
        return "finance_answer"

    return "general_answer"


builder = StateGraph(State)

builder.add_node(
    "classify_question",
    classify_question
)

builder.add_node(
    "finance_answer",
    finance_answer
)

builder.add_node(
    "general_answer",
    general_answer
)

builder.add_edge(
    START,
    "classify_question"
)

builder.add_conditional_edges(
    "classify_question",
    route_question
)

builder.add_edge(
    "finance_answer",
    END
)

builder.add_edge(
    "general_answer",
    END
)

graph = builder.compile()

result = graph.invoke({
    "question": "Why are restaurants sensitive to inflation?",
    "category": "",
    "answer": ""
})

print("\n=== FINAL ANSWER ===\n")
print(result["answer"])