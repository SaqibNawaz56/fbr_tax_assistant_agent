from __future__ import annotations

import streamlit as st

from agent_logic import list_tax_documents, read_fbr_rules, run_tax_calculation


st.set_page_config(page_title="FBR Tax Assistant")

st.title("FBR Tax Assistant Agent")
st.write("Read local FBR tax documents through MCP and calculate sales tax for a small business.")

documents = list_tax_documents()
if documents:
    st.caption("MCP sources: " + ", ".join(documents))
else:
    st.warning("No local tax PDFs found. Add PDFs to the fbr_data folder, or keep the sample text file.")

with st.form("tax_form"):
    amount = st.number_input("Sale amount (PKR)", min_value=0.0, value=10000.0, step=1000.0)
    is_registered = st.radio("Buyer active sales tax registered?", ("Yes", "No"), horizontal=True)
    submitted = st.form_submit_button("Calculate tax")

if submitted:
    with st.spinner("Calling MCP tools and reading local tax documents..."):
        result = run_tax_calculation(amount, is_registered == "Yes")

    st.success("Calculation complete")

    col1, col2, col3 = st.columns(3)
    col1.metric("Standard sales tax", f"PKR {result['standard_tax']:,.2f}", f"{result['standard_rate']}%")
    col2.metric("Further tax", f"PKR {result['further_tax']:,.2f}", f"{result['further_rate']}%")
    col3.metric("Total payable", f"PKR {result['total_payable']:,.2f}")

    st.markdown("#### Breakdown")
    st.table(
        {
            "Item": ["Sale amount", "Sales tax", "Further tax", "Total tax", "Total payable"],
            "Amount (PKR)": [
                result["sale_amount"],
                result["standard_tax"],
                result["further_tax"],
                result["total_tax"],
                result["total_payable"],
            ],
        }
    )

with st.expander("View extracted MCP rule text"):
    st.text(read_fbr_rules())
