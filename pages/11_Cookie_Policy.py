import streamlit as st

_COOKIE_POLICY_NOTE = (
    "Notice: This Cookie Policy explains standard cookie categories and describes the essential "
    "sign-in cookie used by Skillora AI. Optional analytics and marketing tracking are not active."
)

st.badge("COOKIE INFORMATION", icon=":material/cookie:", color="blue")
st.title("Cookie Policy")
st.caption("Overview of essential sign-in storage and standard web cookie categories.")

st.info(_COOKIE_POLICY_NOTE, icon=":material/info:")

with st.container(border=True, key="legal_card"):
    st.markdown(
        """
### 1. What Cookies Are
Cookies are small text files stored by your web browser when you visit a website. Web applications use cookies or similar browser storage tokens to preserve login sessions, remember workspace settings, or understand site usage.

### 2. Essential Cookies
Essential cookies support core technical functionality required for basic page routing, security boundaries, and session continuity. Without essential session storage, authenticated features cannot remain active across reloads.

### 3. Authentication Cookies
Skillora AI uses an essential sign-in cookie (`skillora_login`) solely to keep a signed-in user authenticated across page navigation and browser refreshes. Clicking **Sign out** revokes and clears that active session token.

### 4. Preference Cookies
Preference cookies on web platforms store optional interface settings such as layout density, voice reader defaults, or dismissed notices. Optional preference cookies are not used for tracking on Skillora AI.

### 5. Analytics Cookies
Analytics cookies on commercial websites measure page visits, feature usage, and error rates to help teams improve usability. Skillora AI does **not** load third-party analytics trackers or telemetry cookies.

### 6. Marketing Cookies
Marketing cookies are used on external sites for campaign measurement or ad personalization. Skillora AI does **not** use marketing, advertising, or cross-site tracking cookies.

### 7. Cookie Duration
- **Session vs. Persistent Cookies:** Session cookies expire when your browser closes, whereas persistent cookies stay active until their scheduled expiration or manual removal.
- **Sign-In Cookie Duration:** The essential `skillora_login` authentication cookie carries up to a 30-day expiration unless cleared earlier via **Sign out**.

### 8. Managing Browser Cookies
You can inspect, restrict, or delete cookies anytime inside your browser's Privacy & Security settings (such as Chrome, Edge, Firefox, or Safari). Blocking essential session cookies may prevent you from staying logged into Skillora AI.
"""
    )

st.space("small")
nav1, nav2, nav3 = st.columns(3, gap="small")
with nav1:
    st.page_link("pages/7_Cookie_Settings.py", label="Open Cookie Settings", icon=":material/tune:", width="stretch")
with nav2:
    st.page_link("pages/13_Legal_Policies.py", label="Back to Legal & Policies", icon=":material/gavel:", width="stretch")
with nav3:
    st.page_link("pages/6_Privacy_Policy.py", label="Privacy Policy", icon=":material/lock:", width="stretch")
