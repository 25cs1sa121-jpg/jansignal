"""JanSignal: starts the website. Run with: streamlit run app.py"""
import streamlit as st

import auth
import ui
import views

LOGO = """<svg xmlns="http://www.w3.org/2000/svg" width="150" height="32" viewBox="0 0 150 32">
<circle cx="16" cy="16" r="5" fill="#E8961E"/>
<circle cx="16" cy="16" r="9.5" fill="none" stroke="#E8961E" stroke-width="2" opacity=".6"/>
<circle cx="16" cy="16" r="14" fill="none" stroke="#E8961E" stroke-width="2" opacity=".3"/>
<text x="38" y="22.5" font-family="Inter, Segoe UI, sans-serif" font-size="18" font-weight="700" fill="#17857C">JanSignal</text>
</svg>"""

st.set_page_config(page_title="JanSignal", page_icon="📢", layout="wide")
st.logo(LOGO, size="large")
ui.apply_styles()

user = auth.current_user()
pages = {
    "dashboard": st.Page(views.dashboard_page, title="Dashboard", icon=":material/dashboard:", default=True),
    "report": st.Page(views.report_page, title="Report a problem", icon=":material/campaign:", url_path="report"),
    "about": st.Page(views.about_page, title="How it works", icon=":material/info:", url_path="how-it-works"),
    "account": st.Page(views.account_page, title=user or "Sign in",
                       icon=":material/account_circle:", url_path="account"),
}
st.session_state["pages"] = pages
st.navigation(list(pages.values()), position="top").run()
