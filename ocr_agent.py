from typing import TypedDict
from pathlib import Path

from PIL import Image
import pytesseract
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END


load_dotenv()

llm = ChatOpenAI(model="gpt-4.1-mini", temperature=0)

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)


class State(TypedDict):
    image_path: str
    extracted_text: str
    answer: str
    error: str


def ocr_extract_node(state: State) -> State:
    image_path = state.get("image_path", "")

    if not image_path:
        return {
            **state,
            "error": "image_path is empty. Please provide a valid image path."
        }

    path = Path(image_path)

    if not path.exists():
        return {
            **state,
            "error": f"Image file not found: {image_path}"
        }

    try:
        image = Image.open(path)
        text = pytesseract.image_to_string(image)

        return {
            **state,
            "extracted_text": text,
            "error": ""
        }

    except Exception as ex:
        return {
            **state,
            "error": f"OCR extraction failed: {ex}"
        }


def analyze_text_node(state: State) -> State:
    if state.get("error"):
        return {
            **state,
            "answer": state["error"]
        }

    extracted_text = state.get("extracted_text", "")

    if not extracted_text.strip():
        return {
            **state,
            "answer": "OCR completed, but no readable text was extracted."
        }

    response = llm.invoke(
        f"""
You are FinIntel, an AI document analyst.

The following text was extracted from an image using OCR.

Tasks:
1. Summarize the document.
2. Identify possible merchants, dates, amounts, or transaction-like fields.
3. Mention if the OCR text looks incomplete or messy.

OCR text:
{extracted_text}
"""
    )

    return {
        **state,
        "answer": response.content
    }


def build_ocr_graph():
    builder = StateGraph(State)

    builder.add_node("ocr_extract", ocr_extract_node)
    builder.add_node("analyze_text", analyze_text_node)

    builder.add_edge(START, "ocr_extract")
    builder.add_edge("ocr_extract", "analyze_text")
    builder.add_edge("analyze_text", END)

    return builder.compile()


graph = build_ocr_graph()


# if __name__ == "__main__":
#     result = graph.invoke({
#         "image_path": r"c:\2026learn\sampletransaction.png",
#         "extracted_text": "",
#         "answer": "",
#         "error": ""
#     })

#     print("=== OCR TEXT ===")
#     print(result["extracted_text"])

#     print("\n=== AI ANALYSIS ===")
#     print(result["answer"])