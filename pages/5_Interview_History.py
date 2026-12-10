import html

import streamlit as st

from common import render_html
from database import (
    delete_interview_session,
    get_session_details,
    get_user_interview_history,
)
from interview_state import clear_active_interview_state, load_completed_session_for_results
from saved_interviews_ui import render_saved_interviews_section

user = st.session_state.get("user")
if not user or not user.get("email"):
    st.warning("Please log in to view your interview history.")
    st.page_link("pages/0_Login.py", label="Go to Login", icon=":material/login:")
    st.stop()

account_email = user["email"].strip().lower()
records = get_user_interview_history(account_email)

completed_records = [r for r in records if r["status"] == "Completed"]
in_progress_count = sum(1 for r in records if r["status"] == "In Progress")
scored_records = [r for r in records if r["average_score"] is not None]
overall_avg = (
    round(sum(r["average_score"] for r in scored_records) / len(scored_records), 1)
    if scored_records
    else None
)

with st.container(border=True, key="history_hero"):
    h_left, h_right = st.columns([2, 1], vertical_alignment="center")
    with h_left:
        st.badge("INTERVIEW ARCHIVE & SAVED SESSIONS", icon=":material/history:", color="blue")
        st.title("Interview History")
        st.write(
            "Resume paused interviews right where you left off, inspect past performance "
            "and AI feedback, open full assessment reports, or manage saved sessions."
        )
    with h_right:
        avg_pill = (
            f'<span class="skillora-badge skillora-badge-success">Avg Score: {overall_avg}/10</span>'
            if overall_avg is not None
            else '<span class="skillora-badge">No Scores Yet</span>'
        )
        render_html(
            f"""
            <div class="skillora-pill-row" style="justify-content:flex-end;">
                <span class="skillora-badge">{len(completed_records)} Completed</span>
                <span class="skillora-badge skillora-badge-violet">{in_progress_count} In Progress</span>
                {avg_pill}
            </div>
            """
        )

notice = st.session_state.pop("history_page_notice", None)
if notice:
    st.success(notice, icon=":material/check_circle:")
err_notice = st.session_state.pop("history_page_error", None)
if err_notice:
    st.error(err_notice)

st.space("small")

with st.container(border=True, key="history_saved_section"):
    st.subheader("Saved In-Progress Interviews")
    render_saved_interviews_section(account_email, key_prefix="history_saved")

st.space("small")

with st.container(border=True, key="history_archive_section"):
    st.subheader("Completed & Recorded Interviews")

    f_col1, f_col2, f_col3 = st.columns([1.4, 1, 1], gap="medium")
    with f_col1:
        role_search = st.text_input(
            "Search by job role or category",
            placeholder="e.g., Software Developer, Sales Executive, HR Manager",
            key="history_search_role",
        ).strip().casefold()
    with f_col2:
        status_filter = st.selectbox(
            "Status filter",
            ["Completed Only", "All Sessions"],
            index=0,
            key="history_status_filter",
        )
    with f_col3:
        mode_filter = st.selectbox(
            "Resume mode",
            ["All Modes", "With Resume", "Without Resume"],
            index=0,
            key="history_mode_filter",
        )

    filtered = []
    for rec in records:
        if status_filter == "Completed Only" and rec["status"] != "Completed":
            continue
        if mode_filter != "All Modes" and rec["interview_mode"] != mode_filter:
            continue
        if role_search:
            haystack = f"{rec['role']} {rec['profession_category']}".casefold()
            if role_search not in haystack:
                continue
        filtered.append(rec)

    if not filtered:
        st.info(
            "No matching interviews found. Adjust your filters or start a new interview from Setup."
        )
        if st.button("Start New Interview", type="primary", icon=":material/rocket_launch:", key="hist_empty_setup"):
            st.switch_page("pages/2_Interview_Setup.py")
    else:
        for rec in filtered:
            session_id = rec["session_id"]
            confirm_key = f"history_confirm_del_{session_id}"
            status_cls = (
                "skillora-badge-success"
                if rec["status"] == "Completed"
                else "skillora-badge-violet"
            )
            mode_cls = (
                "skillora-badge"
                if rec["interview_mode"] == "With Resume"
                else "skillora-badge-warn"
            )
            score_text = (
                f"{rec['average_score']}/10"
                if rec["average_score"] is not None
                else "Unscored"
            )
            date_text = str(rec.get("created_at") or "")[:16].replace("T", " ") or "Recent"

            with st.container(border=True, key=f"history_card_{session_id}"):
                c_info, c_metrics = st.columns([2, 1], gap="medium", vertical_alignment="center")
                with c_info:
                    render_html(
                        f"""
                        <div style="font-size:1.08rem;font-weight:700;color:#F8FAFC;margin-bottom:0.35rem;">
                            {html.escape(rec['role'])}
                        </div>
                        <div class="skillora-pill-row" style="margin:0 0 0.45rem;">
                            <span class="skillora-badge {status_cls}">{html.escape(rec['status'])}</span>
                            <span class="skillora-badge">{html.escape(rec['profession_category'])}</span>
                            <span class="skillora-badge {mode_cls}">{html.escape(rec['interview_mode'])}</span>
                            <span class="skillora-badge">{html.escape(rec['experience'])}</span>
                        </div>
                        <div style="font-size:0.83rem;color:#94A3B8;">
                            Date: {html.escape(date_text)} · Resume: {html.escape(rec['resume_name'])}
                        </div>
                        """
                    )
                with c_metrics:
                    pct = rec["completion_pct"]
                    render_html(
                        f"""
                        <div style="background:rgba(9,16,34,0.62);border:1px solid rgba(96,165,250,0.2);
                                    border-radius:14px;padding:0.75rem 0.9rem;">
                            <div style="display:flex;justify-content:space-between;align-items:center;">
                                <span style="font-size:0.78rem;color:#93C5FD;font-weight:600;">AVERAGE SCORE</span>
                                <strong style="font-size:1.1rem;color:#F8FAFC;">{html.escape(score_text)}</strong>
                            </div>
                            <div class="skillora-progress-track">
                                <div class="skillora-progress-fill" style="width:{pct}%;"></div>
                            </div>
                            <div style="font-size:0.78rem;color:#94A3B8;">
                                {rec['answered_count']} of {rec['total_questions']} answered ({pct}%)
                            </div>
                        </div>
                        """
                    )

                if st.session_state.get(confirm_key):
                    st.warning(
                        f"Delete interview record for **{rec['role']}** ({date_text})? This cannot be undone."
                    )
                    y_col, n_col = st.columns(2, gap="small")
                    if y_col.button(
                        "Yes, delete record",
                        type="primary",
                        icon=":material/delete_forever:",
                        width="stretch",
                        key=f"hist_confirm_yes_{session_id}",
                    ):
                        deleted = delete_interview_session(session_id, owner_email=account_email)
                        st.session_state.pop(confirm_key, None)
                        if deleted:
                            if st.session_state.get("interview_session_id") == session_id:
                                clear_active_interview_state()
                            st.session_state["history_page_notice"] = f"Deleted interview record: {rec['role']}."
                        else:
                            st.session_state["history_page_error"] = "Could not delete record or access was denied."
                        st.rerun()
                    if n_col.button(
                        "Cancel",
                        type="secondary",
                        width="stretch",
                        key=f"hist_confirm_no_{session_id}",
                    ):
                        st.session_state.pop(confirm_key, None)
                        st.rerun()
                else:
                    act1, act2, _spacer = st.columns([1.2, 1, 1.5], gap="small")
                    if act1.button(
                        "View Results & PDF",
                        type="primary",
                        icon=":material/emoji_events:",
                        width="stretch",
                        key=f"hist_view_res_{session_id}",
                    ):
                        if load_completed_session_for_results(user, session_id):
                            st.switch_page("pages/4_Results.py")
                        else:
                            st.error("Unable to load results for this interview session.")

                    if act2.button(
                        "Delete Interview",
                        type="secondary",
                        icon=":material/delete:",
                        width="stretch",
                        key=f"hist_del_btn_{session_id}",
                    ):
                        st.session_state[confirm_key] = True
                        st.rerun()

                with st.expander("Quick inspect questions & saved feedback", expanded=False):
                    details = get_session_details(session_id, owner_email=account_email)
                    if not details:
                        st.caption("No per-question evaluations were saved for this session.")
                    else:
                        for q_idx, (q_txt, a_txt, eval_txt, _ts) in enumerate(details, start=1):
                            st.markdown(f"**Q{q_idx}. {q_txt}**")
                            st.markdown(f"*Your answer:* {a_txt}")
                            st.info(eval_txt)
