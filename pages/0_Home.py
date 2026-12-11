import streamlit as st

if st.session_state.get("user"):
    from dashboard_page import dashboard

    dashboard()
    st.stop()

from database import get_candidate_count
from profession_catalog import PROFESSION_CATEGORIES


# ==========================================
# HERO SECTION
# ==========================================

hero_col, preview_col = st.columns(
    [1.12, 0.88],
    gap="large",
    vertical_alignment="center"
)

with hero_col.container(key="home_hero"):
    st.badge(
        "AI-POWERED INTERVIEW PLATFORM",
        icon=":material/auto_awesome:",
        color="blue"
    )
    st.markdown(
        '<h1><span class="skillora-gradient-text">'
        'Master Your Next Interview</span> With Personalized AI Coaching.</h1>',
        unsafe_allow_html=True
    )
    st.write(
        "Prepare for technical, business, sales, HR, finance, creative, and "
        "operations roles with role-tailored questions, realistic voice "
        "practice, and structured AI feedback."
    )
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        if st.button(
            "Start Interview",
            type="primary",
            icon=":material/arrow_forward:",
            key="home_start_practice"
        ):
            st.switch_page("pages/0_Signup.py")
        st.markdown(
            '<a class="skillora-nav-anchor" href="#key-features" '
            'style="border:1px solid rgba(96,165,250,.45); padding:.55rem 1rem;">'
            'Explore Features ↓</a>',
            unsafe_allow_html=True
        )
        st.page_link(
            "pages/0_Login.py",
            label="Log in",
            icon=":material/login:"
        )
    st.caption(
        "With or without a resume · Piper voice reading · Instant AI evaluation & PDF reports"
    )

with preview_col:
    with st.container(border=True, key="home_preview"):
        st.image(
            "assets/hero-ai-interview.jpg",
            width="stretch",
            alt="Candidate practicing an AI-guided interview at a modern desk"
        )
        st.badge(
            "LIVE SESSION PREVIEW",
            icon=":material/record_voice_over:",
            color="violet"
        )
        st.caption("SOFTWARE DEVELOPER · 2 YEARS · TIMED PRACTICE")
        st.subheader("Walk me through a challenging system bottleneck you diagnosed and fixed.")
        with st.container(border=True):
            st.caption("VOICE & TEXT READY")
            st.write(
                "Listen with Piper TTS, respond by voice or typing, and get "
                "instant scorecards and coaching."
            )

try:
    registered_candidates = get_candidate_count()
except Exception:
    registered_candidates = 0

total_roles = sum(len(roles) for roles in PROFESSION_CATEGORIES.values())

st.space("medium")
with st.container(border=True, key="home_stats_band"):
    s1, s2, s3, s4 = st.columns(4, gap="medium")
    s1.metric("Registered candidates", registered_candidates)
    s2.metric("Profession categories", len(PROFESSION_CATEGORIES))
    s3.metric("Curated job roles", f"{total_roles}+")
    s4.metric("Voice & text modes", "2-Way AI")


# ==========================================
# 1. HOW SKILLORA WORKS
# ==========================================

st.markdown('<div id="how-it-works" class="skillora-anchor-target"></div>', unsafe_allow_html=True)
st.space("large")
st.badge("HOW SKILLORA WORKS", icon=":material/route:", color="blue")
st.subheader("From setup to structured feedback in four simple steps")
st.caption("Built for first-time interviewees and experienced professionals alike.")

steps = [
    (
        "home_step_1",
        "01",
        ":material/person_add:",
        "Create your account",
        "Sign up securely in seconds with persistent account-scoped interview storage."
    ),
    (
        "home_step_2",
        "02",
        ":material/tune:",
        "Configure your interview",
        "Choose With Resume (PDF) or Without Resume, pick your profession, exact years of experience, and skills."
    ),
    (
        "home_step_3",
        "03",
        ":material/record_voice_over:",
        "Warm up & practice",
        "Test voice controls in an untimed warm-up, then answer 8 timed questions one at a time."
    ),
    (
        "home_step_4",
        "04",
        ":material/insights:",
        "Review & improve",
        "Inspect per-question scores, overall 7-day coaching plans, and downloadable PDF reports."
    ),
]

step_cols = st.columns(4, gap="medium")
for col, (key, num, icon, title, desc) in zip(step_cols, steps):
    with col.container(border=True, height="stretch", key=key):
        st.caption(f"STEP {num}")
        st.markdown(f"#### {icon} {title}")
        st.write(desc)


# ==========================================
# 2. KEY FEATURES
# ==========================================

st.markdown('<div id="key-features" class="skillora-anchor-target"></div>', unsafe_allow_html=True)
st.space("large")
st.badge("KEY FEATURES", icon=":material/stars:", color="violet")
st.subheader("Everything you need for realistic interview preparation")

features = [
    (
        "home_feature_1",
        ":material/work:",
        "Multi-profession intelligence",
        "Domain-authentic questions across Tech, Business, Sales, HR, Finance, Design, Education, and custom roles."
    ),
    (
        "home_feature_2",
        ":material/description:",
        "Resume or resume-free setup",
        "Upload a PDF resume for project-specific questions or start immediately without a resume."
    ),
    (
        "home_feature_3",
        ":material/volume_up:",
        "Piper voice reading & controls",
        "Questions are read aloud clearly in Male or Female voices, with instant Stop Reading and Replay."
    ),
    (
        "home_feature_4",
        ":material/timer:",
        "Smart question-aware timer",
        "Time adapts to question complexity (+15s buffer), waits for reading to finish, and pauses when you exit."
    ),
    (
        "home_feature_5",
        ":material/mic:",
        "Dual voice & text input",
        "Use browser Hold-to-Speak, local Start/Stop microphone recording, or type cleanly without losing drafts."
    ),
    (
        "home_feature_6",
        ":material/picture_as_pdf:",
        "Actionable coaching & PDFs",
        "Get 0–10 scoring, suggested better answers, 7-day practice plans, and clean PDF performance reports."
    ),
]

for row_start in range(0, len(features), 3):
    cols = st.columns(3, gap="medium")
    for col, (key, icon, title, desc) in zip(cols, features[row_start:row_start + 3]):
        with col.container(border=True, height="stretch", key=key):
            st.markdown(f"#### {icon} {title}")
            st.write(desc)


# ==========================================
# 3. AI-POWERED INTERVIEW PROCESS
# ==========================================

st.space("large")
proc_left, proc_right = st.columns([0.95, 1.05], gap="large", vertical_alignment="center")
with proc_left:
    with st.container(border=True, key="home_process_card"):
        st.image(
            "assets/interview-session.jpg",
            width="stretch",
            alt="Modern professional interview conversation"
        )
        st.caption("Distraction-free fullscreen interview workspace")

with proc_right:
    st.badge("AI-POWERED INTERVIEW PROCESS", icon=":material/psychology:", color="blue")
    st.subheader("Structured, progressive questioning tailored to your level")
    st.write(
        "Skillora calibrates every session to your exact years of experience "
        "(from 0-year fresher to 40-year senior leader) and chosen difficulty."
    )
    st.markdown("- **Warm-up before pressure:** Check your mic and speakers on an untimed intro question.")
    st.markdown("- **Easy to challenging flow:** Questions progress naturally from foundational to scenario-based depth.")
    st.markdown("- **Exit or Finish anytime:** Pause and resume later from Saved Interviews, or Finish early for immediate results.")
    st.markdown("- **Built-in resilience:** Automatic retry handling protects your answers during AI traffic spikes.")


# ==========================================
# 4. RESUME-BASED & RESUME-FREE INTERVIEWS
# ==========================================

st.space("large")
st.badge("FLEXIBLE START", icon=":material/compare_arrows:", color="violet")
st.subheader("Two ways to start — with or without a resume")

mode_a, mode_b = st.columns(2, gap="medium")
with mode_a.container(border=True, height="stretch", key="home_mode_resume"):
    st.badge("OPTION A · PERSONALIZED", icon=":material/upload_file:", color="blue")
    st.markdown("### Interview with Resume")
    st.write(
        "Upload your PDF resume and let Skillora extract your projects, tools, "
        "and work history to ask targeted follow-up questions."
    )
    st.caption("✓ Validates readable PDFs safely  ✓ References real resume skills  ✓ Tailored to role & experience")

with mode_b.container(border=True, height="stretch", key="home_mode_no_resume"):
    st.badge("OPTION B · INSTANT START", icon=":material/bolt:", color="green")
    st.markdown("### Interview without Resume")
    st.write(
        "No PDF ready? Simply choose your profession category, target job title, "
        "years of experience, and optional skills to start in seconds."
    )
    st.caption("✓ Zero PDF upload required  ✓ Never invents fake resume details  ✓ Pure role & domain practice")


# ==========================================
# 5. MULTIPLE PROFESSIONAL CATEGORIES
# ==========================================

st.markdown('<div id="professions" class="skillora-anchor-target"></div>', unsafe_allow_html=True)
st.space("large")
st.badge("MULTIPLE PROFESSIONS", icon=":material/domain:", color="blue")
st.subheader("Designed for every career path — not just software engineers")

prof_left, prof_right = st.columns([1.15, 0.85], gap="large", vertical_alignment="center")
with prof_left:
    cat_items = list(PROFESSION_CATEGORIES.items())
    for idx in range(0, len(cat_items), 2):
        row_cols = st.columns(2, gap="small")
        for col, (cat_name, roles) in zip(row_cols, cat_items[idx:idx + 2]):
            with col.container(border=True, height="stretch", key=f"home_prof_{idx}_{cat_name[:8]}"):
                st.markdown(f"**{cat_name}**")
                st.caption(", ".join(roles[:5]) + ("..." if len(roles) > 5 else ""))

with prof_right:
    with st.container(border=True, key="home_prof_visual"):
        st.image(
            "assets/multi-profession-team.jpg",
            width="stretch",
            alt="Diverse professionals preparing for interviews across industries"
        )
        st.markdown("**Custom Job Titles & Exact Experience**")
        st.caption(
            "Don't see your exact title? Enter any custom role and specify experience "
            "from 0 years (Fresher) up to 40 years in 0.5-year steps."
        )


# ==========================================
# 6. VOICE-BASED INTERVIEW EXPERIENCE
# ==========================================

st.space("large")
voice_left, voice_right = st.columns([0.9, 1.1], gap="large", vertical_alignment="center")
with voice_left:
    with st.container(border=True, key="home_voice_card"):
        st.image(
            "assets/voice-ai-studio.jpg",
            width="stretch",
            alt="Studio microphone and laptop for voice-based AI interview practice"
        )
        st.caption("Piper neural TTS + real-time speech recognition")

with voice_right:
    st.badge("VOICE EXPERIENCE", icon=":material/graphic_eq:", color="violet")
    st.subheader("Natural spoken questions and effortless voice answers")
    st.write(
        "Hear every question read completely without cutoffs, interrupt anytime with "
        "Stop Reading, and respond naturally using voice or keyboard."
    )
    st.markdown("- **Complete Piper playback:** Plays the full sentence cleanly through the final word.")
    st.markdown("- **Reading-aware timer:** Countdown begins only after reading completes or is stopped.")
    st.markdown("- **Final 30-second alert:** Clear orange \"Wrap up your answer\" reminder before timeout.")
    st.markdown("- **Two voice capture options:** Browser Hold-to-Speak or local Start/Stop recording.")


# ==========================================
# 7. INTERVIEW EVALUATION & FEEDBACK
# ==========================================

st.space("large")
st.badge("EVALUATION & COACHING", icon=":material/workspace_premium:", color="blue")
st.subheader("Clear scoring, constructive feedback, and portable PDF reports")

eval_left, eval_right = st.columns([1.05, 0.95], gap="large", vertical_alignment="center")
with eval_left:
    with st.container(border=True, key="home_eval_card"):
        st.badge("SAMPLE AI EVALUATION", icon=":material/grade:", color="green")
        st.markdown("### Score: 8.5 / 10")
        st.progress(0.85)
        st.markdown("**What you did well**")
        st.caption("Clear structure, specific metrics, and logical prioritization under constraints.")
        st.markdown("**Areas for improvement**")
        st.caption("Quantify the before-and-after impact earlier in your opening sentence.")
        st.markdown("**Overall coaching & PDF**")
        st.caption("Includes a 7-day personalized practice plan, pre-interview checklist, and one-click PDF export.")

with eval_right:
    with st.container(border=True, key="home_eval_photo"):
        st.image(
            "assets/interview-conversation.jpg",
            width="stretch",
            alt="Candidate discussing feedback after a practice interview"
        )
        st.caption("Track improvement across every session in Interview History.")


# ==========================================
# 8. WHY CHOOSE SKILLORA
# ==========================================

st.space("large")
st.badge("WHY CHOOSE SKILLORA", icon=":material/verified:", color="violet")
st.subheader("Built for serious practice without clutter")

why_items = [
    ("home_why_1", ":material/fullscreen:", "Distraction-free focus", "Fullscreen interview mode hides header, footer, and chat so you stay locked in."),
    ("home_why_2", ":material/trending_flat:", "Forward-only realism", "Simulates real interview pacing where submitted answers stay locked."),
    ("home_why_3", ":material/pause_circle:", "Save & resume control", "Exit mid-interview with your exact question, drafts, and timer preserved."),
    ("home_why_4", ":material/security:", "Private by design", "Your profiles, answers, and history remain strictly scoped to your account."),
]

why_cols = st.columns(4, gap="medium")
for col, (key, icon, title, desc) in zip(why_cols, why_items):
    with col.container(border=True, height="stretch", key=key):
        st.markdown(f"#### {icon} {title}")
        st.write(desc)


# ==========================================
# 9. FINAL CALL TO ACTION
# ==========================================

st.space("large")
with st.container(border=True, key="home_cta"):
    cta_left, cta_right = st.columns([2.6, 1.4], vertical_alignment="center", gap="medium")
    with cta_left:
        st.badge("READY TO PRACTICE?", icon=":material/rocket_launch:", color="blue")
        st.subheader("Start your personalized AI interview in under a minute.")
        st.write(
            "Create a free practice account, pick your profession, and get instant, "
            "actionable feedback on every answer."
        )
    with cta_right:
        if st.button(
            "Start Your Interview",
            type="primary",
            icon=":material/arrow_forward:",
            width="stretch",
            key="home_create_account"
        ):
            st.switch_page("pages/0_Signup.py")
        if st.button(
            "Log in to existing account",
            type="secondary",
            icon=":material/login:",
            width="stretch",
            key="home_cta_login"
        ):
            st.switch_page("pages/0_Login.py")
