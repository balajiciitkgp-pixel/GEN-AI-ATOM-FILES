from langgraph.graph import StateGraph, END
from typing import TypedDict, List
from datetime import datetime


# -----------------------------
# Fake LLM
# -----------------------------

def fake_llm(prompt):

    prompt = prompt.lower()

    if "extract medical conditions" in prompt:

        conditions = []

        if "diabetes" in prompt:
            conditions.append("diabetes")

        if "neuropathy" in prompt:
            conditions.append("neuropathy")

        if "pain" in prompt:
            conditions.append("chronic pain")

        if "headache" in prompt:
            conditions.append("headache")

        if "hypertension" in prompt:
            conditions.append("hypertension")

        if not conditions:
            return "no condition"

        return ",".join(conditions)


    if "validate" in prompt:

        if "unknown" in prompt:
            return "INVALID"

        if "diabetes" in prompt and "hba1c" not in prompt:
            return "INVALID"

        return "VALID"


    if "correct" in prompt:
        return "E11,G63,G89"

    return "VALID"


# -----------------------------
# State
# -----------------------------

class MedicalState(TypedDict):
    text: str
    extracted_terms: List[str]
    icd_codes: List[str]
    validation_status: str
    payer_decision: str
    error_flag: bool
    defects: List[str]
    retry_count: int
    audit_log: List


# -----------------------------
# ICD Database
# -----------------------------

ICD_DB = {

    "diabetes": "E11",
    "neuropathy": "G63",
    "chronic pain": "G89",
    "chest pain": "R07.9",
    "headache": "R51",
    "hypertension": "I10"
}


# -----------------------------
# Agents
# -----------------------------

def extractor_agent(state):

    prompt = f"Extract medical conditions from: {state['text']}"

    response = fake_llm(prompt)

    terms = [t.strip() for t in response.split(",")]

    state["extracted_terms"] = terms

    state["audit_log"].append(
        ("Extractor", terms, str(datetime.now()))
    )

    return state


def coding_agent(state):

    codes = []

    for term in state["extracted_terms"]:
        code = ICD_DB.get(term, "UNKNOWN")
        codes.append(code)

    state["icd_codes"] = codes

    state["audit_log"].append(
        ("Coding", codes, str(datetime.now()))
    )

    return state


def defect_agent(state):

    defects = []

    for term, code in zip(state["extracted_terms"], state["icd_codes"]):

        if code == "UNKNOWN":
            defects.append(f"Unknown code for {term}")

        if term == "diabetes" and "hba1c" not in state["text"].lower():
            defects.append("Missing HbA1c for diabetes")

    state["defects"] = defects

    state["audit_log"].append(
        ("Defect", defects, str(datetime.now()))
    )

    return state


def validation_agent(state):

    prompt = f"Validate {state['extracted_terms']} {state['icd_codes']}"

    response = fake_llm(prompt)

    if len(state["defects"]) > 0:
        state["validation_status"] = "INVALID"
        state["error_flag"] = True

    elif "INVALID" in response:
        state["validation_status"] = "INVALID"
        state["error_flag"] = True

    else:
        state["validation_status"] = "VALID"
        state["error_flag"] = False

    state["audit_log"].append(
        ("Validation", state["validation_status"], str(datetime.now()))
    )

    return state


def payer_agent(state):

    decision = "APPROVED"

    if state["validation_status"] == "INVALID":
        decision = "DENIED"

    state["payer_decision"] = decision

    state["audit_log"].append(
        ("Payer", decision, str(datetime.now()))
    )

    return state


def correction_agent(state):

    state["retry_count"] += 1

    state["text"] += " hba1c lab result available"

    state["audit_log"].append(
        ("Correction", "Self healed", str(datetime.now()))
    )

    return state


# -----------------------------
# Routing
# -----------------------------

def route_after_validation(state):

    if state["retry_count"] > 2:
        return "Payer"

    if state["error_flag"]:
        return "Correction"

    return "Payer"


def route_after_payer(state):

    if state["payer_decision"] == "DENIED" and state["retry_count"] <= 2:
        return "Correction"

    return "end"


# -----------------------------
# Build Graph
# -----------------------------

def build_graph():

    builder = StateGraph(MedicalState)

    builder.add_node("Extractor", extractor_agent)
    builder.add_node("Coding", coding_agent)
    builder.add_node("Defect", defect_agent)
    builder.add_node("Validation", validation_agent)
    builder.add_node("Payer", payer_agent)
    builder.add_node("Correction", correction_agent)

    builder.set_entry_point("Extractor")

    builder.add_edge("Extractor", "Coding")
    builder.add_edge("Coding", "Defect")
    builder.add_edge("Defect", "Validation")

    builder.add_conditional_edges(
        "Validation",
        route_after_validation,
        {
            "Correction": "Correction",
            "Payer": "Payer"
        }
    )

    builder.add_conditional_edges(
        "Payer",
        route_after_payer,
        {
            "Correction": "Correction",
            "end": END
        }
    )

    builder.add_edge("Correction", "Coding")

    return builder.compile()


# -----------------------------
# Run Function (For UI)
# -----------------------------

def run_healthcare_agent(text):

    graph = build_graph()

    input_data = {

        "text": text,
        "extracted_terms": [],
        "icd_codes": [],
        "validation_status": "",
        "payer_decision": "",
        "error_flag": False,
        "defects": [],
        "retry_count": 0,
        "audit_log": []
    }

    result = graph.invoke(
        input_data,
        {"recursion_limit": 50}
    )

    return result