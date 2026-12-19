"""JanSignal: the website. Run with: streamlit run app.py"""
import streamlit as st

import db
from classifier import ranked_departments, train
from grouping import PLACES, find_place, group_complaints

st.set_page_config(page_title="JanSignal", page_icon="📢", layout="wide")


@st.cache_resource(show_spinner="Training the AI...")
def get_model():
    data = db.load_complaints()
    data = data[data["source"] == "kaggle"]
    return train(data["text"].tolist(), data["category"].tolist())


def hotspot_row(hotspots, category, place):
    match = hotspots[(hotspots["category"] == category) & (hotspots["place"] == place)]
    return None if match.empty else match.iloc[0]


def show_dashboard(complaints, hotspots):
    a, b, c = st.columns(3)
    a.metric("Complaints received", f"{len(complaints):,}")
    b.metric("Hotspots to look at", f"{len(hotspots):,}")
    c.metric("Safety complaints", f"{int(complaints['is_safety'].sum()):,}")

    st.subheader("Fix these first")
    left, right = st.columns(2)
    place = left.selectbox("Place", ["All places"] + sorted(PLACES))
    dept = right.selectbox("Department", ["All departments"] + sorted(hotspots["category"].unique()))
    shown = hotspots
    if place != "All places":
        shown = shown[shown["place"] == place]
    if dept != "All departments":
        shown = shown[shown["category"] == dept]
    if shown.empty:
        st.info("No complaints match this filter.")
        return

    st.dataframe(
        shown[["priority_rank", "category", "place", "complaints", "safety_complaints", "priority_score"]],
        hide_index=True,
        width="stretch",
        height=320,
        column_config={
            "priority_rank": "Rank",
            "category": "Department",
            "place": "Place",
            "complaints": "Complaints",
            "safety_complaints": "Safety complaints",
            "priority_score": st.column_config.ProgressColumn(
                "Priority score", format="%d", min_value=0,
                max_value=int(hotspots["priority_score"].max()),
            ),
        },
    )
    st.caption("Priority score: 1 point per complaint, 3 points if it mentions a safety risk.")

    st.subheader("What is going wrong there?")
    options = list(shown[["category", "place"]].itertuples(index=False, name=None))
    category, spot = st.selectbox("Hotspot", options, format_func=lambda o: f"{o[0]}, {o[1]}")
    rows = complaints[(complaints["category"] == category) & (complaints["place"] == spot)]
    issues = group_complaints(rows).groupby("issue")
    for _, group in sorted(issues, key=lambda g: (-int(g[1]["is_safety"].sum()), -len(g[1]))):
        with st.container(border=True):
            label = f"{len(group)} report" + ("s" if len(group) != 1 else "")
            if group["is_safety"].any():
                label += " · safety risk"
            st.caption(label)
            st.text(group["text"].iloc[0])


def show_form(hotspots):
    if "done" in st.session_state:
        st.success(st.session_state.pop("done"))

    st.subheader("Report a problem")
    with st.form("write"):
        text = st.text_area(
            "Describe the problem in Hindi, Hinglish or English", max_chars=500,
            placeholder="Gwalior mein bijli ka taar latak raha hai, accident ka khatra hai",
        )
        st.caption("Please don't include names, phone numbers or ID numbers.")
        checked = st.form_submit_button("Check complaint", type="primary")
    if checked:
        st.session_state.pop("draft", None)
        if len(text.strip()) < 10:
            st.warning("Please describe the problem in a few more words.")
        else:
            st.session_state["draft"] = text.strip()

    draft = st.session_state.get("draft")
    if not draft:
        return

    departments = ranked_departments(get_model(), draft)
    found = find_place(draft)
    with st.form("confirm"):
        st.text(draft)
        category = st.selectbox(
            "Department (the AI's best guess is first, please check it)", departments)
        place = st.selectbox(
            "Place", PLACES, index=PLACES.index(found) if found in PLACES else None,
            placeholder="Choose a place")
        sent = st.form_submit_button("Submit complaint", type="primary")
    if not sent:
        return
    if place is None:
        st.warning("Please choose a place.")
        return

    before = hotspot_row(hotspots, category, place)
    db.add_complaint(draft, category, place)
    after = hotspot_row(db.load_hotspots(), category, place)
    message = f"Complaint saved. {category}, {place} now has {after['complaints']} complaint(s)"
    if before is None:
        message += f" and is a new hotspot at rank {after['priority_rank']}."
    elif after["priority_rank"] != before["priority_rank"]:
        message += f" and moved from rank {before['priority_rank']} to {after['priority_rank']}."
    else:
        message += f" and stays at rank {after['priority_rank']}."
    st.session_state["done"] = message
    del st.session_state["draft"]
    st.rerun()


st.title("📢 JanSignal")
st.write("Turns thousands of citizen complaints into a ranked list of problems to fix.")

try:
    complaints, hotspots = db.load_complaints(), db.load_hotspots()
except Exception as error:
    st.error("Could not connect to Snowflake. Check the secrets file and that sql/setup.sql was run.")
    print("Snowflake error:", error)  # details go to the private log, not the page
    st.stop()

dashboard, report = st.tabs(["Dashboard", "Report a problem"])
with dashboard:
    show_dashboard(complaints, hotspots)
with report:
    show_form(hotspots)

st.caption("Sample data: synthetic citizen grievance dataset from Kaggle. Data and ranking run on Snowflake.")
