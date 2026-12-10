import streamlit as st

_COOKIE_SETTINGS_NOTE = (
    "Notice: Optional analytics and marketing cookies are not active on Skillora AI. "
    "The preference controls below update an on-screen preview only and do not modify browser cookies."
)

st.badge("PRIVACY PREFERENCES", icon=":material/tune:", color="blue")
st.title("Cookie Settings")
st.caption("Review cookie categories and preview optional preference settings for this session view.")

st.info(_COOKIE_SETTINGS_NOTE, icon=":material/info:")

st.session_state.setdefault("demo_cookie_pref", True)
st.session_state.setdefault("demo_cookie_analytics", False)
st.session_state.setdefault("demo_cookie_marketing", False)

with st.container(border=True, key="legal_card"):
    st.subheader("Preview Your Preferences")
    st.warning(
        "Preview Only: Adjusting toggles or clicking buttons below updates only this "
        "on-screen preview. No actual browser cookies, tracking scripts, or persistent "
        "browser storage preferences are created, changed, or saved."
    )

    with st.container(border=True, key="cookie_cat_essential"):
        st.checkbox(
            "Essential Cookies – Always Active",
            value=True,
            disabled=True,
            help="Required for core sign-in session functionality.",
            key="demo_ck_essential_box",
        )
        st.caption(
            "Supports essential workspace sign-in continuity and security routing. Cannot be disabled."
        )

    with st.container(border=True, key="cookie_cat_pref"):
        pref_val = st.toggle(
            "Preference Cookies",
            value=bool(st.session_state["demo_cookie_pref"]),
            key="demo_ck_pref_toggle",
        )
        st.caption(
            "Illustrative category for remembering interface layout, language, or voice reader defaults."
        )

    with st.container(border=True, key="cookie_cat_analytics"):
        analytics_val = st.toggle(
            "Analytics Cookies",
            value=bool(st.session_state["demo_cookie_analytics"]),
            key="demo_ck_analytics_toggle",
        )
        st.caption(
            "Illustrative category for anonymized usage metrics. No analytics scripts are active on Skillora AI."
        )

    with st.container(border=True, key="cookie_cat_marketing"):
        marketing_val = st.toggle(
            "Marketing Cookies",
            value=bool(st.session_state["demo_cookie_marketing"]),
            key="demo_ck_marketing_toggle",
        )
        st.caption(
            "Illustrative category for promotional attribution. No marketing trackers exist on this platform."
        )

    st.space("small")
    b1, b2, b3 = st.columns(3, gap="small")
    accept_all = b1.button(
        "Accept All",
        type="primary",
        width="stretch",
        key="demo_ck_accept_all",
    )
    save_prefs = b2.button(
        "Save Preferences",
        type="secondary",
        width="stretch",
        key="demo_ck_save_prefs",
    )
    reject_opt = b3.button(
        "Reject Optional Cookies",
        type="secondary",
        width="stretch",
        key="demo_ck_reject_opt",
    )

    if accept_all:
        st.session_state["demo_cookie_pref"] = True
        st.session_state["demo_cookie_analytics"] = True
        st.session_state["demo_cookie_marketing"] = True
        st.session_state["demo_cookie_status_msg"] = (
            "On-screen preview updated with all optional categories selected. "
            "No actual browser cookie preferences were saved or changed."
        )
        st.rerun()
    elif reject_opt:
        st.session_state["demo_cookie_pref"] = False
        st.session_state["demo_cookie_analytics"] = False
        st.session_state["demo_cookie_marketing"] = False
        st.session_state["demo_cookie_status_msg"] = (
            "On-screen preview updated to Essential Cookies only. "
            "No actual browser cookie preferences were saved or changed."
        )
        st.rerun()
    elif save_prefs:
        st.session_state["demo_cookie_pref"] = pref_val
        st.session_state["demo_cookie_analytics"] = analytics_val
        st.session_state["demo_cookie_marketing"] = marketing_val
        st.session_state["demo_cookie_status_msg"] = (
            f"On-screen preview refreshed (Preference={pref_val}, Analytics={analytics_val}, Marketing={marketing_val}). "
            "No actual browser cookie preferences were saved or changed."
        )
        st.rerun()

    status_msg = st.session_state.get("demo_cookie_status_msg")
    if status_msg:
        st.info(status_msg, icon=":material/visibility:")

st.space("small")
nav1, nav2 = st.columns(2, gap="small")
with nav1:
    st.page_link("pages/11_Cookie_Policy.py", label="Read Cookie Policy", icon=":material/cookie:", width="stretch")
with nav2:
    st.page_link("pages/13_Legal_Policies.py", label="Back to Legal & Policies", icon=":material/gavel:", width="stretch")
