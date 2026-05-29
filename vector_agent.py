from typing import TypedDict, List
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langgraph.graph import StateGraph, START, END

load_dotenv()

llm = ChatOpenAI(model="gpt-4.1-mini", temperature=0)
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")


class State(TypedDict):
    question: str
    context: List[Document]
    answer: str


docs = [
    Document(
        page_content="FinIntel helps small businesses analyze transaction data, detect anomalies, and summarize spending patterns.",
        metadata={"source": "product_overview"}
    ),
    Document(
        page_content="The duplicate detection feature identifies repeated transactions by comparing merchant, amount, and transaction date.",
        metadata={"source": "duplicate_detection"}
    ),
    Document(
        page_content="The executive summary feature generates a concise business-facing explanation of spending changes, risks, and recommendations.",
        metadata={"source": "executive_summary"}
    ),
    Document(
        page_content="Suspicious transaction detection flags unusually large transactions, unknown merchants, and unexpected category changes.",
        metadata={"source": "suspicious_transactions"}
    ),
]

vector_store = InMemoryVectorStore(embeddings)
vector_store.add_documents(docs)


def retrieve_node(state: State) -> State:
    retrieved_docs = vector_store.similarity_search(
        state["question"],
        k=2
    )

    return {
        **state,
        "context": retrieved_docs
    }


def answer_node(state: State) -> State:
    context_text = "\n\n".join(
        doc.page_content for doc in state["context"]
    )

    response = llm.invoke(
        f"""
You are a FinIntel assistant.

Answer the user's question using only the context below.
If the context is insufficient, say so.

Context:
{context_text}

Question:
{state["question"]}
"""
    )

    return {
        **state,
        "answer": response.content
    }

def build_vector_agent_graph():
    builder = StateGraph(State)

    builder.add_node("retrieve", retrieve_node)
    builder.add_node("answer", answer_node)

    builder.add_edge(START, "retrieve")
    builder.add_edge("retrieve", "answer")
    builder.add_edge("answer", END)

    return builder.compile()

graph = build_vector_agent_graph()

# result = graph.invoke({
#     "question": "How does FinIntel find suspicious transactions?",
#     "context": [],
#     "answer": ""
# })

# print("=== RETRIEVED CONTEXT ===")
# for doc in result["context"]:
#     print("-", doc.metadata["source"], ":", doc.page_content)

# print("\n=== ANSWER ===")
# print(result["answer"])