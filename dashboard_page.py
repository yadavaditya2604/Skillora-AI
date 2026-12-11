import html

import pandas as pd
import streamlit as st

from common import render_html
from database import get_candidate_by_email, get_saved_resume_by_email, get_user_dashboard_metrics
from interview_state import load_completed_session_for_results
from profession_catalog import format_experience_years, infer_profession_category, parse_experience_years
from saved_interviews_ui import render_saved_interviews_section


def dashboard():
    user = st.session_state.get("user")
    if not user or not user.get("email"):
        st.warning("Please log in to view your dashboard.")
        st.page_link("pages/0_Login.py", label="Go to Login", icon=":material/login:")
        st.stop()

    account_email = user["email"].strip().lower()
    display_name = (user.get("name") or "Candidate").strip()
    first_name = display_name.split()[0] if display_name else "Candidate"

    metrics = get_user_dashboard_metrics(account_email)
    db_candidate = get_candidate_by_email(account_email) or {}
    saved_resume = get_saved_resume_by_email(account_email) or st.session_state.get("saved_resume")
    if saved_resume and str(saved_resume.get("resume_text") or "").strip():
        st.session_state["saved_resume"] = {
            "resume_name": str(saved_resume.get("resume_name") or "Saved Resume.pdf").strip(),
            "resume_text": str(saved_resume.get("resume_text")).strip(),
        }
        saved_resume = st.session_state["saved_resume"]
    else:
        saved_resume = None

    session_candidate = st.session_state.get("candidate") or {}
    if str(session_candidate.get("email", "")).strip().casefold() != account_email:
        session_candidate = {}

    profile_role = session_candidate.get("role") or db_candidate.get("role") or "Not configured yet"
    profile_category = session_candidate.get("profession_category") or infer_profession_category(profile_role)
    profile_exp = format_experience_years(
        parse_experience_years(
            session_candidate.get("experience")
            if session_candidate.get("experience") not in (None, "")
            else db_candidate.get("experience", 0.0),
            default=0.0,
        )
    )

    with st.container(border=True, key="dashboard_hero"):
        h_left, h_right = st.columns([2, 1], vertical_alignment="center", gap="large")
        with h_left:
            st.badge("SKILLORA AI WORKSPACE", icon=":material/auto_awesome:", color="blue")
            st.title(f"Welcome back, {first_name}")
            st.write(
                "Track your verified interview progress, resume readiness, and AI coaching "
                "insights across technical and non-technical roles."
            )
            cta1, cta2, cta3 = st.columns([1.25, 1.05, 1], gap="small")
            if cta1.button(
                "Start New Interview",
                type="primary",
                icon=":material/rocket_launch:",
                width="stretch",
                key="dash_start_interview_btn",
            ):
                st.switch_page("pages/2_Interview_Setup.py")
            if cta2.button(
                "Profile & Resume",
                type="secondary",
                icon=":material/person:",
                width="stretch",
                key="dash_profile_btn",
            ):
                st.switch_page("pages/1_Candidate_Registration.py")
            if cta3.button(
                "History & Reports",
                type="secondary",
                icon=":material/history:",
                width="stretch",
                key="dash_history_btn",
            ):
                st.switch_page("pages/5_Interview_History.py")

        with h_right:
            resume_pill = (
                f'<span class="skillora-badge skillora-badge-success">Resume Saved: {html.escape(saved_resume["resume_name"][:22])}</span>'
                if saved_resume
                else '<span class="skillora-badge skillora-badge-warn">No Resume Uploaded</span>'
            )
            active_pill = (
                f'<span class="skillora-badge skillora-badge-violet">{metrics["in_progress_count"]} Saved In Progress</span>'
                if metrics["in_progress_count"] > 0
                else '<span class="skillora-badge">Ready to Practice</span>'
            )
            render_html(
                f"""
                <div style="background:rgba(9,16,34,0.58);border:1px solid rgba(96,165,250,0.22);
                            border-radius:16px;padding:1rem 1.1rem;">
                    <div style="font-size:0.76rem;text-transform:uppercase;letter-spacing:0.06em;
                                color:#93C5FD;font-weight:700;margin-bottom:0.4rem;">
                        Active Career Target
                    </div>
                    <div style="font-size:1.05rem;font-weight:700;color:#F8FAFC;margin-bottom:0.35rem;">
                        {html.escape(profile_role)}
                    </div>
                    <div style="font-size:0.84rem;color:#CBD5E1;margin-bottom:0.55rem;">
                        {html.escape(profile_category)} · {html.escape(profile_exp)}
                    </div>
                    <div class="skillora-pill-row" style="margin:0;">
                        {resume_pill}
                        {active_pill}
                    </div>
                </div>
                """
            )

    st.space("small")

    # KPI Row — Strictly real database-derived metrics
    k1, k2, k3, k4 = st.columns(4, gap="medium")
    avg_text = f"{metrics['average_score']}/10" if metrics["average_score"] is not None else "—"
    avg_sub = (
        f"Across {metrics['evaluated_count']} evaluated interview(s)"
        if metrics["evaluated_count"] > 0
        else "Complete an interview to score"
    )
    best_text = f"{metrics['best_score']}/10" if metrics["best_score"] is not None else "—"
    best_sub = (
        f"Latest evaluated: {metrics['latest_score']}/10"
        if metrics["latest_score"] is not None
        else "No evaluated scores yet"
    )

    with k1:
        render_html(
            f"""
            <div class="skillora-kpi-card">
                <div class="skillora-kpi-label">Completed Interviews</div>
                <div class="skillora-kpi-value">{metrics['completed_count']}</div>
                <div class="skillora-kpi-sub">{metrics['total_sessions']} total session(s) recorded</div>
            </div>
            """
        )
    with k2:
        render_html(
            f"""
            <div class="skillora-kpi-card">
                <div class="skillora-kpi-label">Average Score</div>
                <div class="skillora-kpi-value">{avg_text}</div>
                <div class="skillora-kpi-sub">{html.escape(avg_sub)}</div>
            </div>
            """
        )
    with k3:
        render_html(
            f"""
            <div class="skillora-kpi-card">
                <div class="skillora-kpi-label">Best Score</div>
                <div class="skillora-kpi-value">{best_text}</div>
                <div class="skillora-kpi-sub">{html.escape(best_sub)}</div>
            </div>
            """
        )
    with k4:
        render_html(
            f"""
            <div class="skillora-kpi-card">
                <div class="skillora-kpi-label">Questions Answered</div>
                <div class="skillora-kpi-value">{metrics['total_questions_answered']}</div>
                <div class="skillora-kpi-sub">{metrics['in_progress_count']} session(s) saved in progress</div>
            </div>
            """
        )

    st.space("small")

    # Saved In-Progress Interviews
    with st.container(border=True, key="dashboard_saved_section"):
        st.subheader("Saved & In-Progress Interviews")
        render_saved_interviews_section(account_email, key_prefix="dashboard_saved")

    st.space("small")

    perf_col, activity_col = st.columns([1.3, 1], gap="large", vertical_alignment="top")

    with perf_col:
        with st.container(border=True, key="dashboard_perf_card"):
            st.subheader("Interview Performance Overview")
            trend = metrics["score_trend"]
            if len(trend) >= 2:
                st.caption("Chronological average score progression (real evaluated sessions only, scale 0–10).")
                trend_df = pd.DataFrame(trend).set_index("label")[["score"]]
                trend_df.columns = ["Average Score (/10)"]
                st.bar_chart(trend_df, height=240)
            elif len(trend) == 1:
                only = trend[0]
                pct = min(100, int(round(only["score"] * 10)))
                render_html(
                    f"""
                    <div style="padding:0.75rem 0;">
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <strong style="color:#F8FAFC;">{html.escape(only['role'])}</strong>
                            <span class="skillora-badge skillora-badge-success">{only['score']}/10</span>
                        </div>
                        <div class="skillora-progress-track">
                            <div class="skillora-progress-fill" style="width:{pct}%;"></div>
                        </div>
                        <div style="font-size:0.84rem;color:#94A3B8;margin-top:0.35rem;">
                            Recorded {html.escape(only['date'] or 'recently')}. Complete a second evaluated interview to display your trend chart.
                        </div>
                    </div>
                    """
                )
            else:
                st.info(
                    "No evaluated interview scores recorded yet. Complete your first interview "
                    "to unlock real score analytics and coaching feedback."
                )

    with activity_col:
        with st.container(border=True, key="dashboard_recent_card"):
            st.subheader("Recent Completed Results")
            recent_completed = metrics["recent_completed"]
            if not recent_completed:
                st.info("Completed interviews will appear here with quick access to full results and PDF downloads.")
            else:
                for rec in recent_completed:
                    score_badge = (
                        f"{rec['average_score']}/10"
                        if rec["average_score"] is not None
                        else "Unscored"
                    )
                    date_str = str(rec.get("created_at") or "")[:10] or "Recent"
                    r_left, r_right = st.columns([2, 1], vertical_alignment="center")
                    with r_left:
                        st.markdown(f"**{rec['role']}**")
                        st.caption(
                            f"{date_str} · {rec['interview_mode']} · Score: **{score_badge}**"
                        )
                    with r_right:
                        if st.button(
                            "Results",
                            icon=":material/visibility:",
                            width="stretch",
                            key=f"dash_view_res_{rec['session_id']}",
                        ):
                            if load_completed_session_for_results(user, rec["session_id"]):
                                st.switch_page("pages/4_Results.py")
                            else:
                                st.error("Could not open this interview's results.")
                    st.divider()
                st.page_link(
                    "pages/5_Interview_History.py",
                    label="Open full Interview History",
                    icon=":material/history:",
                )


dashboard_page = st.Page(
    dashboard,
    title="Dashboard",
    icon=":material/dashboard:",
    url_path="dashboard",
)
