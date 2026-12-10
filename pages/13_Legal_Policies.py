import streamlit as st

_HUB_INTRO_NOTE = (
    "Notice: Browse Skillora AI's privacy, terms, cookie, data-rights, and support resources below. "
    "Interactive privacy controls operate as on-screen previews without external tracking or automated requests."
)

st.badge("GOVERNANCE & HELP HUB", icon=":material/gavel:", color="blue")
st.title("Legal & Policies")
st.caption("Central directory of Skillora AI legal notices, cookie preferences, data rights, and support guides.")

st.info(_HUB_INTRO_NOTE, icon=":material/info:")

cards = [
    (
        "Privacy Policy",
        ":material/lock:",
        "pages/6_Privacy_Policy.py",
        "Overview of account profiles, resume text, interview Q&A, AI evaluation, voice handling, security practices, and retention.",
        "Open Privacy Policy",
        "hub_link_privacy",
    ),
    (
        "Terms & Conditions",
        ":material/description:",
        "pages/8_Terms_of_Service.py",
        "User responsibilities, acceptable use, resume ownership, AI evaluation limits, liability, and governing-law guidelines.",
        "Open Terms & Conditions",
        "hub_link_terms",
    ),
    (
        "Cookie Policy",
        ":material/cookie:",
        "pages/11_Cookie_Policy.py",
        "Clear explanation of essential, authentication, preference, analytics, and marketing cookie categories and duration.",
        "Open Cookie Policy",
        "hub_link_cookie_policy",
    ),
    (
        "Cookie Settings",
        ":material/tune:",
        "pages/7_Cookie_Settings.py",
        "Interactive preference center preview showing cookie category toggles and Accept All / Save / Reject buttons.",
        "Open Cookie Settings",
        "hub_link_cookie_settings",
    ),
    (
        "Data Rights & Data Deletion",
        ":material/shield_person:",
        "pages/9_Data_Deletion.py",
        "Clear explanations of access, correction, export, and deletion rights alongside a non-operational request preview.",
        "Open Data Rights",
        "hub_link_data_rights",
    ),
    (
        "Help & Support",
        ":material/help:",
        "pages/12_Help_Support.py",
        "Guides covering Getting Started, Interview Help, Results & History, Troubleshooting, and contact information.",
        "Open Help & Support",
        "hub_link_support",
    ),
]

for idx in range(0, len(cards), 2):
    row_cards = cards[idx : idx + 2]
    cols = st.columns(len(row_cards), gap="medium")
    for col, (title, icon, target_page, desc, cta_label, container_key) in zip(cols, row_cards):
        with col:
            with st.container(border=True, key=container_key):
                st.subheader(f"{icon} {title}")
                st.write(desc)
                st.page_link(target_page, label=cta_label, icon=icon, width="stretch")
