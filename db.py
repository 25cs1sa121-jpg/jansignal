"""All communication with Snowflake lives in this file."""
import base64
import uuid

import pandas as pd
import snowflake.connector
import streamlit as st


@st.cache_resource(validate=lambda conn: not conn.is_closed(), show_spinner=False)
def _connection():
    settings = dict(st.secrets["snowflake"])
    settings["private_key"] = base64.b64decode(settings["private_key"])
    return snowflake.connector.connect(
        **settings, client_session_keep_alive=True, login_timeout=20
    )


def _read(sql):
    with _connection().cursor() as cur:
        cur.execute(sql)
        return pd.DataFrame(cur.fetchall(), columns=[c[0].lower() for c in cur.description])


@st.cache_data(ttl=60, show_spinner="Reading complaints from Snowflake...")
def load_complaints():
    return _read(
        "SELECT complaint_text AS text, category, place, is_safety, source "
        "FROM COMPLAINTS_ENRICHED"
    )


@st.cache_data(ttl=60, show_spinner="Ranking hotspots in Snowflake...")
def load_hotspots():
    return _read("SELECT * FROM HOTSPOTS ORDER BY priority_rank, category, place")


def add_complaint(text, category, place):
    # The %s placeholders keep user text separate from the SQL command.
    with _connection().cursor() as cur:
        cur.execute(
            "INSERT INTO COMPLAINTS "
            "(grievance_id, complaint_text, category, place, source, created_at) "
            "SELECT %s, %s, %s, %s, 'website', CURRENT_TIMESTAMP()",
            (f"WEB-{uuid.uuid4().hex[:12]}", text, category, place),
        )
    load_complaints.clear()
    load_hotspots.clear()
