"""All communication with Snowflake lives here, plus the offline copy of the data."""
import base64
import os
import pathlib
import uuid

import pandas as pd
import snowflake.connector
import streamlit as st

# The data file can be in the data folder or right next to this file.
HERE = pathlib.Path(__file__).parent
OFFLINE_FILE = HERE / "data" / "offline_complaints.csv"
if not OFFLINE_FILE.exists():
    OFFLINE_FILE = HERE / "offline_complaints.csv"


@st.cache_resource(validate=lambda conn: not conn.is_closed(), show_spinner=False)
def _connection():
    if os.environ.get("JANSIGNAL_FORCE_OFFLINE"):  # only used to test offline mode
        raise ConnectionError("offline mode forced")
    settings = dict(st.secrets["snowflake"])
    settings["private_key"] = base64.b64decode(settings["private_key"])
    return snowflake.connector.connect(
        **settings, client_session_keep_alive=True, login_timeout=8, network_timeout=15
    )


def _run(sql, params=None):
    """Runs one SQL command. %s placeholders keep user text separate from the SQL."""
    with _connection().cursor() as cur:
        cur.execute(sql, params)
        if cur.description is None:
            return pd.DataFrame()
        return pd.DataFrame(cur.fetchall(), columns=[c[0].lower() for c in cur.description])


# ---------- Complaints ----------

def offline_complaints():
    return pd.read_csv(OFFLINE_FILE, encoding="utf-8")


def rank_hotspots(complaints):
    """Same ranking as the HOTSPOTS view in Snowflake. Used only in offline mode."""
    known = complaints[complaints["place"] != "Not mentioned"]
    spots = (known.groupby(["category", "place"])
             .agg(complaints=("text", "size"), safety_complaints=("is_safety", "sum"))
             .reset_index())
    spots["priority_score"] = spots["complaints"] + 2 * spots["safety_complaints"]
    spots["priority_rank"] = spots["priority_score"].rank(method="min", ascending=False).astype(int)
    return spots.sort_values(["priority_rank", "category", "place"]).reset_index(drop=True)


@st.cache_data(ttl=60, show_spinner="Loading complaints...")
def load_all():
    """Returns complaints, hotspots and whether they are live from Snowflake."""
    try:
        complaints = _run(
            "SELECT complaint_text AS text, category, place, is_safety, source "
            "FROM COMPLAINTS_ENRICHED")
        hotspots = _run("SELECT * FROM HOTSPOTS ORDER BY priority_rank, category, place")
        return complaints, hotspots, True
    except Exception as error:
        print("Snowflake unavailable, using the offline copy:", error)
        _connection.clear()
        complaints = offline_complaints()
        return complaints, rank_hotspots(complaints), False


def add_complaint(text, category, place, username=None):
    columns = "grievance_id, complaint_text, category, place, source, created_at"
    values = "%s, %s, %s, %s, 'website', CURRENT_TIMESTAMP()"
    params = [f"WEB-{uuid.uuid4().hex[:12]}", text, category, place]
    if username:
        columns, values = columns + ", username", values + ", %s"
        params.append(username)
    _run(f"INSERT INTO COMPLAINTS ({columns}) SELECT {values}", params)
    load_all.clear()


# ---------- Accounts ----------

def create_user(username, password_hash):
    """Returns False if the username is already taken."""
    result = _run(
        "INSERT INTO USERS (username, password_hash, created_at) "
        "SELECT %s, %s, CURRENT_TIMESTAMP() "
        "WHERE NOT EXISTS (SELECT 1 FROM USERS WHERE username = %s)",
        (username, password_hash, username))
    return int(result.iloc[0, 0]) == 1


def get_password_hash(username):
    rows = _run(
        "SELECT password_hash FROM USERS WHERE username = %s ORDER BY created_at LIMIT 1", (username,))
    return None if rows.empty else rows.iloc[0, 0]


def user_complaints(username):
    return _run(
        "SELECT created_at, category, place, complaint_text FROM USER_COMPLAINTS "
        "WHERE username = %s ORDER BY created_at DESC", (username,))
