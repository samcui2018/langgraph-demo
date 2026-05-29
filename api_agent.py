from typing import TypedDict, Dict, Any
import requests
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END

load_dotenv()

llm = ChatOpenAI(model="gpt-4.1-mini", temperature=0)


class State(TypedDict):
    symbol: str
    api_data: Dict[str, Any]
    answer: str


def call_price_api(symbol: str) -> Dict[str, Any]:
    url = "https://api.coinbase.com/v2/prices/spot?currency=USD"

    response = requests.get(url, timeout=10)
    response.raise_for_status()

    return response.json()


def load_market_data_node(state: State) -> State:
    data = call_price_api(state["symbol"])

    return {
        **state,
        "api_data": data
    }


def explain_market_data_node(state: State) -> State:
    response = llm.invoke(
        f"""
You are a financial analyst.

Explain this API result in plain English.

Symbol:
{state["symbol"]}

API data:
{state["api_data"]}
"""
    )

    return {
        **state,
        "answer": response.content
    }

def build_api_graph():
    builder = StateGraph(State)

    builder.add_node("load_market_data", load_market_data_node)
    builder.add_node("explain_market_data", explain_market_data_node)

    builder.add_edge(START, "load_market_data")
    builder.add_edge("load_market_data", "explain_market_data")
    builder.add_edge("explain_market_data", END)

    return builder.compile()

graph = build_api_graph()



result = graph.invoke({
    "symbol": "BTC",
    "api_data": {},
    "answer": ""
})

print("=== API DATA ===")
print(result["api_data"])

print("\n=== AI ANSWER ===")
print(result["answer"])