import os

import pandas as pd
import requests
import streamlit as st

API_BASE = os.getenv("API_BASE_URL", "http://localhost:8000")

st.set_page_config(page_title="AI Formula Builder", layout="wide")
st.title("AI Formula Builder")
st.caption("Contractor CRM (windows / roofing / siding) — natural language to formula")


def api_get(path):
    return requests.get(f"{API_BASE}{path}", timeout=10)


def api_post(path, json=None):
    return requests.post(f"{API_BASE}{path}", json=json, timeout=30)


try:
    api_get("/health").raise_for_status()
except requests.exceptions.RequestException:
    st.error(
        f"Can't reach the API at {API_BASE}. Start it with:\n\n"
        "`uvicorn app.main:app --reload`"
    )
    st.stop()

tab_jobs, tab_generate, tab_formulas = st.tabs(["Jobs", "Generate Formula", "Saved Formulas"])

with tab_jobs:
    st.subheader("Job records")
    jobs = api_get("/jobs").json()
    if jobs:
        df = pd.DataFrame(jobs)[
            [
                "id",
                "customer_name",
                "city",
                "state",
                "job_type",
                "material_type",
                "job_value",
                "stage",
                "tags",
                "computed_fields",
            ]
        ]
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No jobs yet. Run `python seed.py` or add one below.")

    with st.expander("Add a job"):
        with st.form("add_job", clear_on_submit=True):
            col1, col2, col3 = st.columns(3)
            customer_name = col1.text_input("Customer name")
            city = col2.text_input("City")
            state = col3.text_input("State", max_chars=2)

            col4, col5, col6 = st.columns(3)
            job_type = col4.selectbox("Job type", ["roofing", "siding", "windows", "gutters"])
            material_type = col5.text_input("Material type", value="asphalt_shingle")
            stage = col6.selectbox(
                "Stage", ["lead", "quoted", "won", "lost", "in_progress", "completed"]
            )

            col7, col8, col9 = st.columns(3)
            measurement_sqft = col7.number_input("Measurement (sqft)", min_value=0.0, value=0.0)
            window_count = col8.number_input("Window count", min_value=0, value=0)
            job_value = col9.number_input("Job value ($)", min_value=0.0, value=0.0)

            lead_source = st.text_input("Lead source", value="Google Ads")

            if st.form_submit_button("Create job"):
                payload = {
                    "customer_name": customer_name,
                    "city": city,
                    "state": state,
                    "lead_source": lead_source,
                    "job_type": job_type,
                    "material_type": material_type,
                    "measurement_sqft": measurement_sqft,
                    "window_count": window_count,
                    "job_value": job_value,
                    "stage": stage,
                }
                response = api_post("/jobs", payload)
                if response.status_code == 200:
                    st.success("Job created.")
                    st.rerun()
                else:
                    st.error(response.text)

with tab_generate:
    st.subheader("Describe the formula in plain English")
    st.caption(
        "Try: \"if job_value is over 15000 tag as premium_lead\" or "
        "\"commission is 10% of job_value plus 50\""
    )
    prompt = st.text_input("Prompt", key="formula_prompt")

    if st.button("Generate"):
        response = api_post("/formulas/generate", {"prompt": prompt})
        if response.status_code == 200:
            st.session_state["proposal"] = response.json()
            st.session_state["proposal_prompt"] = prompt
        else:
            st.session_state.pop("proposal", None)
            st.error(response.json().get("detail", response.text))

    proposal = st.session_state.get("proposal")
    if proposal:
        st.markdown("#### Proposed formula")
        st.json(proposal)
        col1, col2 = st.columns(2)
        if col1.button("Confirm & Save"):
            create_payload = {
                "name": proposal["name"],
                "prompt": st.session_state["proposal_prompt"],
                "formula_type": proposal["formula_type"],
                "target_field": proposal["target_field"],
                "expression": proposal["expression"],
                "description": proposal["description"],
            }
            saved = api_post("/formulas", create_payload)
            if saved.status_code == 200:
                st.success(f"Saved as formula #{saved.json()['id']}.")
                st.session_state.pop("proposal", None)
            else:
                st.error(saved.text)
        if col2.button("Discard"):
            st.session_state.pop("proposal", None)
            st.rerun()

with tab_formulas:
    st.subheader("Saved formulas")
    formulas = api_get("/formulas").json()
    if not formulas:
        st.info("No formulas saved yet. Generate one in the previous tab.")
    for formula in formulas:
        with st.container(border=True):
            st.markdown(f"**#{formula['id']} {formula['name']}** — `{formula['formula_type']}`")
            st.text(f"Prompt: {formula['prompt']}")
            st.code(formula["expression"], language="python")
            st.text(formula["description"])
            st.text(f"Active: {formula['is_active']}")
            if st.button("Execute", key=f"exec_{formula['id']}"):
                result = api_post(f"/formulas/{formula['id']}/execute")
                if result.status_code == 200:
                    st.success(result.json())
                else:
                    st.error(result.text)
