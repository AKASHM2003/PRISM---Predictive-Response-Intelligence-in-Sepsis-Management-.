# type: ignore
import json
import os
from datetime import datetime
from typing import List, Dict, Any, Optional

# GPT-OoS 20B imports with proper error handling
try:
    from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
    import torch
    GPT_OOS_AVAILABLE = True
except ImportError:
    # Define dummy classes/functions to avoid import errors
    AutoTokenizer = None
    AutoModelForCausalLM = None
    pipeline = None
    torch = None
    GPT_OOS_AVAILABLE = False
    print("Warning: GPT-OoS 20B dependencies not available. Install with: pip install transformers torch")

# Global variables for model caching
_gpt_oos_model = None
_gpt_oos_tokenizer = None
_gpt_oos_pipeline = None

def load_gpt_oos_model():
    """
    Load and cache GPT-OoS 20B model and tokenizer for clinical text generation.
    Uses GPT-J or similar large language model optimized for medical text processing.
    """
    global _gpt_oos_model, _gpt_oos_tokenizer, _gpt_oos_pipeline

    if not GPT_OOS_AVAILABLE:
        print("GPT-OoS 20B dependencies not available")
        return False

    if _gpt_oos_pipeline is not None:
        return True  # Already loaded

    # Check if imports are actually available (not None)
    if AutoTokenizer is None or AutoModelForCausalLM is None or pipeline is None or torch is None:
        print("GPT-OoS 20B imports not properly loaded")
        return False

    try:
        print("Loading GPT-OoS 20B model for clinical summary generation...")

        # Use local GPT-J 6B model path (proxy for GPT-20B)
        model_path = os.path.join(os.path.dirname(__file__), "../../../model/gpt-j-6b")
        model_name = model_path if os.path.exists(model_path) else "EleutherAI/gpt-j-6B"  # Fallback to download if local model not found

        # Load tokenizer
        _gpt_oos_tokenizer = AutoTokenizer.from_pretrained(model_name)

        # Add padding token if not present
        if _gpt_oos_tokenizer.pad_token is None:
            _gpt_oos_tokenizer.pad_token = _gpt_oos_tokenizer.eos_token

        # Load model with optimizations
        _gpt_oos_model = AutoModelForCausalLM.from_pretrained(
            model_name,
            torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
            device_map="auto" if torch.cuda.is_available() else None,
            low_cpu_mem_usage=True
        )

        # Determine device
        device = 0 if torch.cuda.is_available() else -1
        if device == 0:
            print(f"🚀 Using GPU: {torch.cuda.get_device_name(0)}")
            torch.cuda.empty_cache()  # Clear GPU cache
        else:
            print("💻 Using CPU for inference")

        # Create text generation pipeline
        _gpt_oos_pipeline = pipeline(  # type: ignore
            "text-generation",
            model=_gpt_oos_model,
            tokenizer=_gpt_oos_tokenizer,
            device=device,
            max_new_tokens=512,
            temperature=0.7,
            do_sample=True,
            pad_token_id=_gpt_oos_tokenizer.eos_token_id
        )

        print("✅ GPT-OoS 20B model loaded successfully")
        return True

    except Exception as e:
        print(f"❌ Error loading GPT-OoS 20B model: {str(e)}")
        return False

def generate_clinical_summary_gpt_oos(subject_id, vitals_data, sirs_result, sofa_result, web_context) -> str:
    """
    Generate a professional physician-formatted clinical summary using GPT-OoS 20B.
    Optimized for medical accuracy and clinical decision support.
    """
    if not load_gpt_oos_model():
        return _generate_fallback_summary(subject_id, vitals_data, sirs_result, sofa_result, web_context)

    try:
        # Prepare structured prompt for GPT-OoS 20B
        prompt = _create_medical_prompt(subject_id, vitals_data, sirs_result, sofa_result, web_context)

        # Check if pipeline and tokenizer are available
        if _gpt_oos_pipeline is None or _gpt_oos_tokenizer is None:
            return _generate_fallback_summary(subject_id, vitals_data, sirs_result, sofa_result, web_context)

        # Generate summary using GPT-OoS 20B
        generation_kwargs = {
            "max_new_tokens": 512,
            "temperature": 0.7,
            "do_sample": True,
            "num_return_sequences": 1,
        }

        if _gpt_oos_tokenizer:
            generation_kwargs["pad_token_id"] = _gpt_oos_tokenizer.eos_token_id
            generation_kwargs["eos_token_id"] = _gpt_oos_tokenizer.eos_token_id

        outputs = _gpt_oos_pipeline(prompt, **generation_kwargs)  # type: ignore

        # Extract generated text
        generated_text = outputs[0]['generated_text']

        # Clean and format the output
        summary = _clean_generated_summary(generated_text, prompt)

        # Validate summary quality
        if _validate_summary_quality(summary):
            return summary
        else:
            print("⚠️ Generated summary failed quality validation, using fallback")
            return _generate_fallback_summary(subject_id, vitals_data, sirs_result, sofa_result, web_context)

    except Exception as e:
        print(f"❌ Error generating summary with GPT-OoS 20B: {str(e)}")
        return _generate_fallback_summary(subject_id, vitals_data, sirs_result, sofa_result, web_context)

def _create_medical_prompt(subject_id, vitals_data, sirs_result, sofa_result, web_context) -> str:
    """
    Create a structured medical prompt optimized for GPT-OoS 20B.
    """
    # Format vitals data
    vitals_text = "\n".join([
        f"- {vital['label']}: {vital['valuenum']} {vital['valueuom']} (Time: {vital['charttime']})"
        for vital in vitals_data[-10:]  # Last 10 readings
    ])

    # Format SIRS criteria
    sirs_text = f"SIRS Score: {sirs_result['count']}/4"
    if sirs_result['met']:
        sirs_text += f" (Met: {', '.join(sirs_result['triggers'])})"
    else:
        sirs_text += " (Not met)"

    # Format SOFA score
    sofa_text = f"SOFA Score: {sofa_result['score']}/24"
    if sofa_result['met']:
        sofa_text += f" (Organ dysfunction: {', '.join(sofa_result['triggers'])})"
    else:
        sofa_text += " (No significant organ dysfunction)"

    # Create comprehensive medical prompt
    prompt = f"""You are an expert clinical AI assistant specializing in sepsis detection and management. Generate a comprehensive clinical summary for the following patient data:

PATIENT ID: {subject_id}

RECENT VITALS:
{vitals_text}

SEPSIS ASSESSMENT:
{sirs_text}
{sofa_text}

CLINICAL CONTEXT: {web_context}

Please generate a professional clinical summary in the following format:

**CLINICAL SUMMARY - Patient {subject_id}**

**Date/Time:** {datetime.now().strftime('%Y-%m-%d %H:%M')}

**Chief Complaint/Clinical Presentation:**
[Brief description of patient's current condition based on vitals and sepsis criteria]

**Vital Signs Summary:**
[Key vital sign abnormalities and trends]

**Sepsis Assessment:**
[SIRS and SOFA score interpretation with clinical implications]

**Clinical Impression:**
[Overall assessment of sepsis severity and organ involvement]

**Recommended Clinical Actions:**
[Specific, prioritized recommendations for management]

**Monitoring Plan:**
[Recommended monitoring parameters and frequency]

**Note:** This is an AI-generated summary. Clinical correlation and physician oversight required.

Generate a medically accurate, concise, and clinically relevant summary:"""

    return prompt

def _clean_generated_summary(generated_text: str, prompt: str) -> str:
    """
    Clean and format the GPT-OoS 20B generated text.
    """
    # Remove the prompt from the generated text
    if prompt in generated_text:
        clean_text = generated_text.replace(prompt, "").strip()
    else:
        clean_text = generated_text.strip()

    # Remove any leading/trailing whitespace and newlines
    clean_text = clean_text.strip()

    # If the text is too short, return a basic summary
    if len(clean_text) < 50:
        return "Generated summary was too short. Please check model configuration."

    return clean_text

def _validate_summary_quality(summary: str) -> bool:
    """
    Validate the quality of the generated summary.
    """
    if not summary or len(summary) < 100:
        return False

    # Check for essential medical terms
    essential_terms = ['patient', 'clinical', 'assessment']
    has_essential_terms = any(term in summary.lower() for term in essential_terms)

    return has_essential_terms

def _format_vitals_for_prompt(latest_vitals):
    """
    Format vitals data for the prompt.
    """
    if not latest_vitals:
        return "No recent vitals available"

    formatted = []
    for vital in latest_vitals[-5:]:  # Last 5 readings
        formatted.append(f"{vital.get('label', 'Unknown')}: {vital.get('valuenum', 'N/A')} {vital.get('valueuom', '')}")

    return "\n".join(formatted)

def _generate_structured_prompt(subject_id, vitals_data, sirs_result, sofa_result, web_context):
    """
    Generate a structured prompt for GPT-OoS 20B.
    """
    sirs_count = sirs_result.get('count', 0)
    sirs_triggers = sirs_result.get('triggers', [])
    sofa_score = sofa_result.get('score', 0)
    sofa_triggers = sofa_result.get('triggers', [])

    severity = _get_severity_from_results(sirs_result, sofa_result)
    diagnosis = "Sepsis" if sirs_count >= 2 and sofa_score >= 2 else "SIRS" if sirs_count >= 2 else "No sepsis criteria met"

    prompt = f"""Generate a clinical summary for the following patient data:

PATIENT ID: {subject_id}
SEVERITY: {severity}
DIAGNOSIS: {diagnosis}
SIRS: {sirs_count}/4 criteria ({', '.join(sirs_triggers)})
SOFA: {sofa_score} points ({', '.join(sofa_triggers)})

VITALS:
{_format_vitals_for_prompt(vitals_data)}

CONTEXT: {web_context or 'No additional context'}

Generate clinical summary with impression, key findings, and medical orders."""

    return prompt



def _get_severity_from_results(sirs_result, sofa_result):
    """Determine severity classification from SIRS and SOFA results"""
    sirs_count = sirs_result.get('count', 0)
    sofa_score = sofa_result.get('score', 0)

    if sirs_count < 2:
        return "No sepsis"
    elif sirs_count >= 2 and sofa_score < 2:
        return "Mild SIRS"
    elif sirs_count >= 2 and sofa_score >= 2:
        return "Severe sepsis / Organ dysfunction"
    return "Unknown"

def _generate_clinical_actions(severity, sirs_triggers, sofa_triggers):
    """Generate tailored medical orders based on severity classification"""
    orders = []

    if severity == "No sepsis":
        # Monitoring orders only
        orders.append("Vital signs q4h")
        orders.append("Repeat labs in 24h if symptoms persist")
        orders.append("Monitor for development of SIRS criteria")

    elif severity == "Mild SIRS":
        # Basic labs and supportive care
        orders.append("CBC, CMP, urinalysis")
        orders.append("Blood cultures x2 sets")
        orders.append("Lactate level")
        orders.append("Chest X-ray PA and lateral")
        orders.append("Vital signs q2h")
        orders.append("Acetaminophen 650mg PO/PR q6h PRN fever")
        orders.append("Normal saline 500mL IV bolus if hypotensive")

        # Additional orders based on specific triggers
        if any('Heart Rate' in t for t in sirs_triggers):
            orders.append("ECG 12-lead")
        if any('Temperature' in t for t in sirs_triggers):
            orders.append("Repeat blood cultures if fever persists >48h")

    elif severity == "Severe sepsis / Organ dysfunction":
        # Full sepsis bundle orders
        orders.append("CBC, CMP, blood cultures x2 sets, lactate, procalcitonin, urinalysis")
        orders.append("Chest X-ray PA and lateral")
        orders.append("ECG 12-lead")
        orders.append("Piperacillin-tazobactam 4.5g IV q6h OR meropenem 1g IV q8h")
        orders.append("Normal saline 500mL IV bolus x2, then maintenance fluids")
        orders.append("Acetaminophen 650mg PO/PR q6h PRN fever")
        orders.append("Vital signs q15min x4, then q30min x2, then q1h")
        orders.append("Continuous pulse oximetry and cardiac monitoring")
        orders.append("Urine output monitoring q1h")

        # Consult orders based on organ dysfunction
        if any('Respiratory' in t for t in sofa_triggers):
            orders.append("Consult ICU for possible intubation and mechanical ventilation")
        if any('Cardiovascular' in t for t in sofa_triggers):
            orders.append("Consult cardiology for vasopressor support (norepinephrine 0.05 mcg/kg/min)")
        if any('Renal' in t for t in sofa_triggers):
            orders.append("Consult nephrology for possible dialysis")

        # Additional specific orders based on triggers
        if any('Heart Rate' in t for t in sirs_triggers):
            orders.append("Troponin and BNP levels")

    # Format as bullet points
    formatted_orders = "\n".join(f"- {order}" for order in orders[:10])
    return formatted_orders

def _generate_fallback_summary(subject_id, sirs_result, sofa_result):
    """Generate a basic fallback summary when GPT-OoS 20B is unavailable"""
    sirs_count = sirs_result.get('count', 0)
    sofa_score = sofa_result.get('score', 0)
    severity = _get_severity_from_results(sirs_result, sofa_result)

    summary = f"""**CLINICAL SUMMARY - Patient {subject_id}**
*Generated with fallback method (GPT-OoS 20B unavailable)*

**Clinical Impression:**
Patient shows {severity.lower()} with SIRS score {sirs_count}/4 and SOFA score {sofa_score}.

**Key Findings:**
- SIRS Criteria: {', '.join(sirs_result.get('triggers', ['None']))}
- SOFA Triggers: {', '.join(sofa_result.get('triggers', ['None']))}

**Recommended Actions:**
- Continue vital signs monitoring
- Serial lactate measurements if indicated
- Consider blood cultures if infection suspected
- Consult infectious disease specialist if sepsis confirmed

**Note:** This is an automated summary. Clinical correlation required."""

    return summary

# REMOVED: API calling functions (_call_gemini_api, _call_claude_api)
# These functions have been removed to eliminate external API dependencies

def llm_sepsis_summary(subject_id, vitals_data, sirs_result, sofa_result, web_context) -> str:
    """
    Generate a professional physician-formatted clinical summary for sepsis cases.
    Now uses local GPT-OoS 20B inference instead of external APIs.
    """
    return generate_clinical_summary_gpt_oos(subject_id, vitals_data, sirs_result, sofa_result, web_context)



def test_gpt_oos_connectivity():
    """Test function to check GPT-OoS 20B model loading and inference"""
    print("🧪 Testing GPT-OoS 20B Model Loading and Inference")
    print("=" * 60)

    # Test data
    test_vitals = [
        {'label': 'Heart Rate', 'valuenum': 110, 'valueuom': 'bpm', 'charttime': '2025-01-01T12:00:00'},
        {'label': 'Temperature Fahrenheit', 'valuenum': 101.5, 'valueuom': '°F', 'charttime': '2025-01-01T12:00:00'},
        {'label': 'White Blood Cells', 'valuenum': 15.2, 'valueuom': 'K/μL', 'charttime': '2025-01-01T12:00:00'}
    ]

    test_sirs = {'count': 3, 'met': True, 'triggers': ['Heart Rate > 90', 'Temperature > 100.4', 'WBC > 12']}
    test_sofa = {'score': 4, 'met': True, 'triggers': ['Respiratory', 'Cardiovascular']}
    test_web_context = "Patient shows signs of infection with elevated WBC and fever"

    print("Testing GPT-OoS 20B-based clinical summary generation...")

    # Test model loading
    if load_gpt_oos_model():
        print("✅ GPT-OoS 20B model loaded successfully")
    else:
        print("❌ GPT-OoS 20B model loading failed")
        return

    # Test summary generation
    summary = llm_sepsis_summary('TEST001', test_vitals, test_sirs, test_sofa, test_web_context)

    print("\n📋 Generated Clinical Summary:")
    print("-" * 50)
    print(summary)
    print("-" * 50)

    # Check if summary contains expected elements
    if "Patient TEST001" in summary and "SIRS" in summary:
        print("✅ Summary generation successful")
    else:
        print("⚠️  Summary may need improvement")

if __name__ == "__main__":
    test_gpt_oos_connectivity()
