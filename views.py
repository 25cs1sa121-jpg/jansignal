"""The pages: Dashboard, Report a problem, How it works, Account."""
import altair as alt
import pandas as pd
import streamlit as st

import auth
import db
import ui
from brief import as_text, build_brief
from classifier import ranked_departments, train
from grouping import PLACES, find_place, group_complaints, mentions_safety

# Priority score needed for each level.
CRITICAL, HIGH = 25, 15
LEVELS = ["Critical", "High", "Normal"]


def level_of(score):
    if score >= CRITICAL:
        return "Critical"
    return "High" if score >= HIGH else "Normal"


def plural(count, word):
    return f"{count:,} {word}" + ("" if count == 1 else "s")


def load_data():
    """Complaints and hotspots, live or from the offline copy."""
    complaints, hotspots, online = db.load_all()
    extra = st.session_state.get("offline_rows")
    if not online and extra:  # complaints this visitor tried while offline
        complaints = pd.concat([complaints, pd.DataFrame(extra)], ignore_index=True)
        hotspots = db.rank_hotspots(complaints)
    hotspots = hotspots.assign(level=hotspots["priority_score"].map(level_of))
    return complaints, hotspots, online


@st.cache_resource(show_spinner="Getting the AI ready...")
def get_model():
    data = db.offline_complaints()  # the same Kaggle complaints, so this works offline too
    return train(data["text"].tolist(), data["category"].tolist())


def go_to(page):
    if "pages" in st.session_state:
        st.switch_page(st.session_state["pages"][page])


# ---------- Dashboard ----------

def dashboard_page():
    complaints, hotspots, online = load_data()
    critical = int((hotspots["level"] == "Critical").sum())
    unsafe = int(complaints["is_safety"].sum())

    with st.container(key="hero"):
        ui.hero(f"{len(complaints):,} complaints.<br><em>{critical} hotspots can't wait.</em>",
                "JanSignal reads what citizens write in Hindi, Hinglish and English, "
                "and shows officials which problems to fix first.", online)
        with st.container(horizontal=True):
            if st.button("Report a problem", key="hero_main", icon=":material/campaign:"):
                go_to("report")
            if st.button("How it works", key="hero_second"):
                go_to("about")
    if not online:
        st.warning("Snowflake can't be reached, so you're seeing a saved copy of the Kaggle data. "
                   "Newer complaints will appear when the connection is back.", icon=":material/cloud_off:")

    ui.kpi_cards([
        ("forum", "teal", f"{len(complaints):,}", "Complaints", "Across 14 departments"),
        ("location_on", "teal", f"{len(hotspots):,}", "Hotspots", "One department in one place"),
        ("error", "red", critical, "Critical hotspots", f"Priority score of {CRITICAL} or more"),
        ("health_and_safety", "amber", f"{unsafe:,}", "Safety complaints", "Mention danger, illness or crime"),
    ])

    st.subheader("Fix these first")
    ui.priority_cards(hotspots.head(3).to_dict("records"))

    st.subheader("Every hotspot, ranked")
    left, middle, right = st.columns(3)
    place = left.selectbox("Place", ["All places"] + sorted(PLACES))
    dept = middle.selectbox("Department", ["All departments"] + sorted(hotspots["category"].unique()))
    level = right.selectbox("Urgency", ["All levels"] + LEVELS)
    shown = hotspots
    if place != "All places":
        shown = shown[shown["place"] == place]
    if dept != "All departments":
        shown = shown[shown["category"] == dept]
    if level != "All levels":
        shown = shown[shown["level"] == level]
    if shown.empty:
        st.info("No hotspots match these filters. Try a wider choice.", icon=":material/filter_alt_off:")
    else:
        hotspot_table(shown, int(hotspots["priority_score"].max()))
        action_brief(shown, complaints)
    safety_chart(complaints)


def hotspot_table(shown, top_score):
    table = shown[["priority_rank", "level", "category", "place",
                   "complaints", "safety_complaints", "priority_score"]].copy()
    table["level"] = table["level"].map(lambda name: [name])
    st.dataframe(
        table, hide_index=True, width="stretch", height=min(390, 40 + 35 * len(table)),
        column_config={
            "priority_rank": st.column_config.NumberColumn("Rank", width="small"),
            "level": st.column_config.MultiselectColumn(
                "Urgency", options=LEVELS, color=["red", "orange", "gray"], width="small"),
            "category": "Department",
            "place": "Place",
            "complaints": st.column_config.NumberColumn("Complaints", width="small"),
            "safety_complaints": st.column_config.NumberColumn("Safety", width="small"),
            "priority_score": st.column_config.ProgressColumn(
                "Priority score", format="%d", min_value=0, max_value=top_score, color="primary"),
        })
    st.caption("Priority score: 1 point per complaint, 3 points if it mentions a safety risk. "
               f"Critical is {CRITICAL} or more, High is {HIGH} or more.")


def action_brief(shown, complaints):
    st.subheader("AI action brief")
    options = list(shown[["category", "place", "level"]].itertuples(index=False, name=None))
    category, place, level = st.selectbox(
        "Choose a hotspot", options, format_func=lambda o: f"{o[0]}, {o[1]} ({o[2]})")
    rows = complaints[(complaints["category"] == category) & (complaints["place"] == place)]
    issues = [group for _, group in group_complaints(rows).groupby("issue")]
    issues.sort(key=lambda g: (-int(g["is_safety"].sum()), -len(g)))
    brief = build_brief(category, place, level, issues)

    left, right = st.columns([11, 10])
    with left.container(border=True, key="card-brief", height=430):
        ui.brief_card(brief, level)
        st.download_button("Download brief", as_text(brief).encode("utf-8-sig"),
                           file_name="action-brief.txt", mime="text/plain", icon=":material/download:")
    with right.container(border=True, key="card-voices", height=430):
        st.markdown("**What people are saying**")
        ui.voices([(len(g), bool(g["is_safety"].any()), g["text"].iloc[0]) for g in issues])
    st.caption("AI groups similar complaints. The steps come from a standard checklist for each department, "
               "so please check them before acting.")


def safety_chart(complaints):
    counts = (complaints[complaints["is_safety"]]["category"].value_counts()
              .rename_axis("Department").reset_index(name="Safety complaints"))
    if counts.empty:
        return
    # The number sits in the label, so it stays readable in both themes.
    counts["Label"] = counts["Department"] + "  (" + counts["Safety complaints"].astype(str) + ")"
    st.subheader("Where the safety risks are")
    chart = (
        alt.Chart(counts).mark_bar(size=16, cornerRadiusEnd=4, color="#1F9188")
        .encode(
            y=alt.Y("Label:N", sort="-x", title=None, axis=alt.Axis(labelLimit=280, ticks=False, domain=False)),
            x=alt.X("Safety complaints:Q", axis=None),
            tooltip=["Department", "Safety complaints"])
        .properties(height=alt.Step(30), background="transparent")
        .configure_view(stroke=None))
    with st.container(border=True, key="card-chart"):
        st.altair_chart(chart, width="stretch")
    st.caption("Number of complaints that mention a safety risk, by department.")


# ---------- Report a problem ----------

def hotspot_row(hotspots, category, place):
    match = hotspots[(hotspots["category"] == category) & (hotspots["place"] == place)]
    return None if match.empty else match.iloc[0]


def report_page():
    _, hotspots, online = load_data()
    with st.container(key="hero"):
        ui.hero("Report a problem", "Describe it in your own words. AI suggests the right department, "
                "and you confirm it.", online, small=True)
    if not online:
        st.warning("Snowflake can't be reached. You can try the form, but your complaint won't be saved.",
                   icon=":material/cloud_off:")
    if "done" in st.session_state:
        st.success(st.session_state.pop("done"), icon=":material/check_circle:")

    left, right = st.columns([3, 2], gap="large")
    with left:
        with st.form("write"):
            text = st.text_area(
                "What is the problem?", max_chars=500, height=130,
                placeholder="Gwalior mein bijli ka taar latak raha hai, accident ka khatra hai",
                help="Hindi, Hinglish and English all work.")
            st.caption("Please don't include names, phone numbers or ID numbers.")
            checked = st.form_submit_button("Check complaint", type="primary", icon=":material/search:")
        if checked:
            st.session_state.pop("draft", None)
            if len(text.strip()) < 10:
                st.warning("Please describe the problem in a few more words.")
            else:
                st.session_state["draft"] = text.strip()
        if st.session_state.get("draft"):
            confirm_form(st.session_state["draft"], hotspots, online)
    with right:
        st.subheader("What happens next")
        ui.perks([
            ("psychology", "AI reads it", "It suggests the department most likely to fix the problem."),
            ("fact_check", "You check it", "Change the department or place if the suggestion is wrong."),
            ("trending_up", "The ranking updates", "Your complaint counts straight away. Safety risks count three times."),
        ])
        if not auth.current_user():
            if st.button("Sign in to keep track of your complaints", icon=":material/account_circle:"):
                go_to("account")


def confirm_form(draft, hotspots, online):
    departments = ranked_departments(get_model(), draft)
    found = find_place(draft)
    with st.form("confirm"):
        st.markdown("**Check and submit**")
        st.text(draft)
        left, right = st.columns(2)
        category = left.selectbox("Department", departments, help="The AI's best guess is listed first.")
        place = right.selectbox(
            "Place", PLACES, index=PLACES.index(found) if found in PLACES else None,
            placeholder="Choose a place")
        st.caption("The department is an AI suggestion. Change it if it's wrong.")
        sent = st.form_submit_button("Submit complaint", type="primary", icon=":material/send:")
    if not sent:
        return
    if place is None:
        st.warning("Please choose a place.")
        return

    before = hotspot_row(hotspots, category, place)
    if online:
        try:
            db.add_complaint(draft, category, place, auth.current_user())
        except Exception as error:
            print("Snowflake error:", error)
            st.error("Your complaint was not saved. Please try again.", icon=":material/error:")
            return
        message = "Complaint saved."
    else:
        st.session_state.setdefault("offline_rows", []).append(
            dict(text=draft, category=category, place=place,
                 is_safety=mentions_safety(draft), source="website"))
        message = "Offline: this complaint is only shown to you and was not saved."
    after = hotspot_row(load_data()[1], category, place)
    if after is not None:
        message += f" {category}, {place} now has {plural(after['complaints'], 'complaint')}"
        if before is None:
            message += f" and is a new hotspot at rank {after['priority_rank']}."
        elif after["priority_rank"] != before["priority_rank"]:
            message += f" and moved from rank {before['priority_rank']} to {after['priority_rank']}."
        else:
            message += f" and stays at rank {after['priority_rank']}."
    st.session_state["done"] = message
    del st.session_state["draft"]
    st.rerun()


# ---------- Account ----------

ACCOUNTS_DOWN = "Accounts aren't available right now. You can still use the rest of the site."


def account_page():
    online = db.load_all()[2]
    user = auth.current_user()
    if user:
        my_account(user, online)
        return

    with st.container(key="hero"):
        ui.hero("Your complaints, in one place", "An account is optional. You can report a problem without one.",
                online, small=True)
    left, right = st.columns([5, 4], gap="large")
    with left:
        sign_in_tab, sign_up_tab = st.tabs(["Sign in", "Create account"])
        with sign_in_tab, st.form("sign_in"):
            name = st.text_input("Username", max_chars=20, autocomplete="username")
            password = st.text_input("Password", type="password", autocomplete="current-password")
            if st.form_submit_button("Sign in", type="primary", width="stretch"):
                finish(auth.sign_in, name, password)
        with sign_up_tab, st.form("sign_up"):
            name = st.text_input("Choose a username", max_chars=20, autocomplete="username",
                                 help="3 to 20 letters, numbers or underscores. Don't use your real name.")
            password = st.text_input("Choose a password", type="password", autocomplete="new-password",
                                     help="At least 8 characters.")
            repeated = st.text_input("Repeat the password", type="password", autocomplete="new-password")
            st.caption("This is a student project. Please don't reuse a password from another site.")
            if st.form_submit_button("Create account", type="primary", width="stretch"):
                finish(auth.sign_up, name, password, repeated)
    with right:
        st.subheader("Why create an account?")
        ui.perks([
            ("history", "See what you've reported", "Complaints you send while signed in are listed here."),
            ("visibility_off", "Stay private", "No email or phone number needed. Your username isn't shown to others."),
            ("lock", "Protected password", "We store a scrambled version, never the password itself."),
        ])


def finish(action, *values):
    try:
        problem = action(*values)
    except Exception as error:
        print("Account error:", error)
        problem = ACCOUNTS_DOWN
    if problem:
        st.error(problem, icon=":material/error:")
    else:
        st.rerun()


def my_account(user, online):
    with st.container(key="hero"):
        # Usernames can only contain a-z, 0-9 and _, so this is safe to show in the banner.
        ui.hero(f"Hello, {user}", "Here are the complaints you've sent while signed in.", online, small=True)
    try:
        mine = db.user_complaints(user)
    except Exception as error:
        print("Account error:", error)
        st.warning("Your complaints can't be loaded right now. Please try again in a minute.",
                   icon=":material/cloud_off:")
        mine = None
    if mine is not None and mine.empty:
        st.info("You haven't sent any complaints yet.", icon=":material/inbox:")
    elif mine is not None:
        st.dataframe(mine, hide_index=True, width="stretch", column_config={
            "created_at": st.column_config.DatetimeColumn("Sent", format="D MMM YYYY, h:mm a"),
            "category": "Department", "place": "Place",
            "complaint_text": st.column_config.TextColumn("Complaint", width="large")})
    with st.container(horizontal=True):
        if st.button("Report a problem", type="primary", icon=":material/campaign:"):
            go_to("report")
        if st.button("Sign out", icon=":material/logout:"):
            auth.sign_out()
            st.rerun()


# ---------- How it works ----------

def about_page():
    online = db.load_all()[2]
    with st.container(key="hero"):
        ui.hero("How it works", "From thousands of separate complaints to a short list officials can act on.",
                online, small=True)
    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("From complaint to action")
        ui.perks([
            ("edit_note", "A citizen writes", "In Hindi, Hinglish or English, in their own words."),
            ("psychology", "AI suggests a department",
             "It learned from 3,110 labelled complaints. The citizen confirms or corrects it."),
            ("database", "Snowflake ranks hotspots",
             "It stores each complaint, finds the place, flags safety risks and updates the ranking."),
            ("assignment", "Officials get a brief",
             "AI groups similar complaints and adds the department's checklist."),
        ])
    with right:
        st.subheader("How accurate is the AI?")
        a, b = st.columns(2)
        a.metric("Right on the first guess", "62.5%", border=True)
        b.metric("Right answer in its top 3", "96%", border=True)
        st.caption("Measured on 614 complaints worded differently from the ones it learned from.")
        st.subheader("Good to know")
        st.markdown(
            "- The starting data is a **synthetic** (computer-generated) public-domain dataset from Kaggle, "
            "not real complaints.\n"
            "- Safety risks are found by looking for words such as \"accident\", \"khatra\" and \"बीमारी\".\n"
            "- If Snowflake can't be reached, the site switches to a saved copy of the data.\n"
            "- The website's database login can read and add data, but can't delete it.")
