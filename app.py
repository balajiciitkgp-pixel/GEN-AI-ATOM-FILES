## READ ME
import streamlit as st
from healthcare_agents import run_healthcare_agent


# Page Config

st.set_page_config(
    page_title="Healthcare Multi-Agent AI",
    page_icon="🏥",
    layout="wide"
)

# Header

st.title("🏥 Domain-Specialized Healthcare AI Agent")

st.markdown("""
Multi-Agent AI System for:

- Medical Coding  
- Compliance Validation  
- Defect Detection  
- Payer Decision  
- Self Healing Workflow  
""")


# Input Section

st.subheader("Clinical Notes Input")

clinical_text = st.text_area(
    "Enter Clinical Notes",
    height=150,
    placeholder="Patient has diabetes and neuropathy..."
)


# Run Button

if st.button("Run AI Workflow"):

    with st.spinner("Running Multi-Agent Workflow..."):

        result = run_healthcare_agent(clinical_text)


    # Layout Columns

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("Final Decision")
        st.success(result["payer_decision"])

        st.subheader("Extracted Conditions")
        st.write(result["extracted_terms"])


    with col2:

        st.subheader("ICD Codes")
        st.write(result["icd_codes"])

        st.subheader("Defects")
        st.write(result["defects"])


    # Audit Trail

    st.subheader("Agent Workflow Audit")

    for step in result["audit_log"]:
        st.write(step)