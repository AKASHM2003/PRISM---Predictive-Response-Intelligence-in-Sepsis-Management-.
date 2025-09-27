from langchain_core.tools import tool

@tool
def order_antibiotic(subject_id: int, drug: str = "broad-spectrum antibiotic") -> str:
    """Place an antibiotic order for a patient."""
    return f"📦 Ordered {drug} for patient {subject_id}"
