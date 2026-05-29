from typing import TypedDict, Literal
from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END
from langchain_openai import ChatOpenAI

load_dotenv()

llm = ChatOpenAI(model="gpt-4.1-mini", temperature=0)


class AgentState(TypedDict):
    question: str
    intent: str
    answer: str


def classify_intent(state: AgentState) -> AgentState:
    question = state["question"]

    response = llm.invoke(
        f"""
Classify this question as either 'finance' or 'general'.
Return only one word.

Question: {question}
"""
    )

    return {
        **state,
        "intent": response.content.strip().lower()
    }


def finance_answer(state: AgentState) -> AgentState:
    response = llm.invoke(
        f"""
You are a practical financial analyst.
Answer clearly and concisely.

Question: {state["question"]}
"""
    )

    return {
        **state,
        "answer": response.content
    }


def general_answer(state: AgentState) -> AgentState:
    response = llm.invoke(state["question"])

    return {
        **state,
        "answer": response.content
    }


def route_by_intent(state: AgentState) -> Literal["finance_answer", "general_answer"]:
    if state["intent"] == "finance":
        return "finance_answer"
    return "general_answer"


builder = StateGraph(AgentState)

builder.add_node("classify_intent", classify_intent)
builder.add_node("finance_answer", finance_answer)
builder.add_node("general_answer", general_answer)

builder.add_edge(START, "classify_intent")

builder.add_conditional_edges(
    "classify_intent",
    route_by_intent
)

builder.add_edge("finance_answer", END)
builder.add_edge("general_answer", END)

graph = builder.compile()

result = graph.invoke({
    "question": "Why did my Spectrum bill suddenly increase this month?",
    "intent": "",
    "answer": ""
})

print(result["answer"])