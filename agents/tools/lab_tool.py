from langchain_core.tools import tool

@tool
def order_labs(subject_id: int, labs: list = ["Lactate", "Blood Culture"]) -> str:
    """Order important labs for sepsis workup."""
    return f"🧪 Ordered labs {', '.join(labs)} for patient {subject_id}"
