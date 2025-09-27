from langchain.agents import Tool
from agents.tools.sirs_tool import sirs_met
from agents.tools.sofa_tool import sofa_score
from agents.tools.llm_summary import llm_sepsis_summary
from agents.tools.pharma_tool import order_antibiotic
from agents.tools.lab_tool import order_labs
from agents.tools.notify_tool import notify_clinicians
from agents.tools.web_scraper import fetch_care_pathway_snippets

# Define all available tools
toolkit = [
    Tool(
        name="sirs_met",
        func=sirs_met,
        description="Evaluate SIRS criteria for a patient using vitals data. Input should be a JSON string of vitals."
    ),
    Tool(
        name="sofa_score",
        func=sofa_score,
        description="Calculate SOFA score from vitals and lab data. Input should be a JSON string of vitals/labs."
    ),
    Tool(
        name="llm_sepsis_summary",
        func=llm_sepsis_summary,
        description="Generate a sepsis summary and recommendations based on SIRS/SOFA results. Input should be a JSON string with patient data."
    ),
    Tool(
        name="order_antibiotic",
        func=order_antibiotic,
        description="Order appropriate antibiotics for sepsis treatment. Input should be patient details."
    ),
    Tool(
        name="order_labs",
        func=order_labs,
        description="Order laboratory tests for sepsis monitoring. Input should be patient details."
    ),
    Tool(
        name="notify_clinicians",
        func=notify_clinicians,
        description="Send notification to clinicians about sepsis alert and actions taken. Input should be JSON with subject_id and message."
    ),
    Tool(
        name="fetch_care_pathway_snippets",
        func=fetch_care_pathway_snippets,
        description="Fetch sepsis care pathway information from trusted sources. No input required."
    )
]
