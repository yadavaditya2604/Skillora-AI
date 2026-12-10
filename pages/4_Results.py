import html
import io
import re

import pandas as pd
import streamlit as st

from common import render_html
from dashboard_page import dashboard_page
from evaluation import generate_pdf_report
from interview_agent import extract_score, generate_overall_interview_analysis, is_ai_error
from interview_state import persist_interview_progress
from profession_catalog import infer_profession_category

_SECTION_ICON_MAP = {
    "overall assessment": ":material/analytics:",
    "strengths to keep using": ":material/verified:",
    "priority areas to improve": ":material/trending_up:",
    "answer structure and clarity": ":material/format_list_bulleted:",
    "role-focused preparation": ":material/work:",
    "7-day practice plan": ":material/calendar_month:",
    "next interview checklist": ":material/checklist:",
}


def _parse_coaching_sections(markdown_text):
    """Split Gemini overall assessment markdown into structured `(heading, body)` sections."""
    text = str(markdown_text or "").strip()
    if not text:
        return []
    sections = []
    current_title = None
    current_lines = []
    for raw_line in text.splitlines():
        stripped = raw_line.strip()
        if stripped.startswith("## "):
            if current_title or current_lines:
                body = "\n".join(current_lines).strip()
                if body:
                    sections.append((current_title or "Summary", body))
            current_title = stripped[3:].strip()
            current_lines = []
        else:
            current_lines.append(raw_line)
    if current_title or current_lines:
        body = "\n".join(current_lines).strip()
        if body:
            sections.append((current_title or "Overall Assessment", body))
    return sections


def _performance_tier(avg_score):
    if avg_score is None:
        return "Unscored", "skillora-badge"
    if avg_score >= 8.0:
        return "Strong Readiness", "skillora-badge-success"
    if avg_score >= 6.5:
        return "Solid Foundation", "skillora-badge"
    if avg_score >= 4.5:
        return "Developing", "skillora-badge-warn"
    return "Needs Focused Practice", "skillora-badge-warn"


user = st.session_state.get("user")
if not user or not user.get("email"):
    st.warning("Please log in to view your interview results.")
    st.page_link("pages/0_Login.py", label="Go to Login", icon=":material/login:")
    st.stop()

candidate = st.session_state.get("candidate") or {}
questions_text = st.session_state.get("interview_questions", "")
questions = [q.strip() for q in questions_text.splitlines() if q.strip()]
answers = st.session_state.get("answers", {})
evaluations = st.session_state.get("evaluations", {})
session_id = st.session_state.get("interview_session_id")
answered_indices = sorted(
    idx for idx, ans in answers.items()
    if str(ans).strip() and not str(ans).strip().startswith("[Unanswered")
)

if not candidate or (not answered_indices and not evaluations and not questions):
    with st.container(border=True, key="results_empty_card"):
        st.subheader("No Interview Results Loaded")
        st.write(
            "Complete an interview or select a completed session from **Interview History** "
            "to review scores, coaching, and download your multi-page PDF report."
        )
        c1, c2 = st.columns(2, gap="small")
        if c1.button("Open Interview History", type="primary", icon=":material/history:", width="stretch", key="res_empty_hist"):
            st.switch_page("pages/5_Interview_History.py")
        if c2.button("Start New Interview", type="secondary", icon=":material/tune:", width="stretch", key="res_empty_setup"):
            st.switch_page("pages/2_Interview_Setup.py")
    st.stop()

role_name = candidate.get("role", "General Role")
category_name = candidate.get("profession_category") or infer_profession_category(role_name)
experience_str = candidate.get("experience", "0 years (Fresher)")
interview_mode = (
    "With Resume"
    if str(candidate.get("resume_text") or "").strip()
    and str(candidate.get("resume_name") or "").casefold() != "no resume provided"
    else "Without Resume"
)
total_questions = len(questions) if questions else max(len(answers), 1)
answered_count = len(answered_indices)
skipped_count = max(0, total_questions - answered_count)

all_scores = []
question_score_rows = []
result_items = []
for idx in range(total_questions):
    q_text = questions[idx] if idx < len(questions) else f"Question {idx + 1}"
    raw_ans = str(answers.get(idx, "")).strip()
    raw_eval = str(evaluations.get(idx, "")).strip()
    is_answered = bool(raw_ans and not raw_ans.startswith("[Unanswered"))
    ans_display = raw_ans if is_answered else "[Unanswered — skipped before completion]"

    q_score = None
    if is_answered and raw_eval and not is_ai_error(raw_eval):
        q_score = extract_score(raw_eval)
        if q_score is not None:
            all_scores.append(float(q_score))
            question_score_rows.append({"Question": f"Q{idx + 1}", "Score": float(q_score)})

    eval_display = (
        raw_eval
        if raw_eval
        else ("Not answered by candidate." if not is_answered else "Evaluation pending.")
    )
    result_items.append({
        "index": idx + 1,
        "question": q_text,
        "answer": ans_display,
        "evaluation": eval_display,
        "score": q_score,
        "answered": is_answered,
    })

avg_score = round(sum(all_scores) / len(all_scores), 1) if all_scores else None
best_score = round(max(all_scores), 1) if all_scores else None
completion_pct = int(round((answered_count / max(1, total_questions)) * 100))
tier_label, tier_cls = _performance_tier(avg_score)

with st.container(border=True, key="results_hero"):
    h_left, h_right = st.columns([2.1, 1], vertical_alignment="center", gap="large")
    with h_left:
        st.badge("AI INTERVIEW ASSESSMENT REPORT", icon=":material/emoji_events:", color="blue")
        st.title(f"{role_name} — Results")
        render_html(
            f"""
            <div class="skillora-pill-row">
                <span class="skillora-badge">{html.escape(candidate.get('name', 'Candidate'))}</span>
                <span class="skillora-badge">{html.escape(category_name)}</span>
                <span class="skillora-badge skillora-badge-violet">{html.escape(str(experience_str))}</span>
                <span class="skillora-badge">{html.escape(interview_mode)}</span>
                <span class="skillora-badge {tier_cls}">{html.escape(tier_label)}</span>
            </div>
            """
        )
    with h_right:
        score_big = f"{avg_score} / 10" if avg_score is not None else "Pending"
        score_pct = min(100, int(round(avg_score * 10))) if avg_score is not None else 0
        render_html(
            f"""
            <div style="background:rgba(9,16,34,0.68);border:1px solid rgba(56,189,248,0.34);
                        border-radius:18px;padding:1rem 1.2rem;text-align:center;">
                <div style="font-size:0.75rem;text-transform:uppercase;letter-spacing:0.08em;
                            color:#93C5FD;font-weight:700;">Overall Average Score</div>
                <div style="font-size:2.1rem;font-weight:800;color:#F8FAFC;margin:0.2rem 0;">{html.escape(score_big)}</div>
                <div class="skillora-progress-track">
                    <div class="skillora-progress-fill" style="width:{score_pct}%;"></div>
                </div>
                <div style="font-size:0.82rem;color:#94A3B8;margin-top:0.35rem;">
                    {answered_count}/{total_questions} Answered ({completion_pct}%)
                </div>
            </div>
            """
        )

st.space("small")

# KPI Strip
k1, k2, k3, k4 = st.columns(4, gap="medium")
with k1:
    render_html(
        f"""
        <div class="skillora-kpi-card">
            <div class="skillora-kpi-label">Questions Answered</div>
            <div class="skillora-kpi-value">{answered_count} / {total_questions}</div>
            <div class="skillora-kpi-sub">{skipped_count} skipped before finish</div>
        </div>
        """
    )
with k2:
    render_html(
        f"""
        <div class="skillora-kpi-card">
            <div class="skillora-kpi-label">Average Score</div>
            <div class="skillora-kpi-value">{f'{avg_score}/10' if avg_score is not None else '—'}</div>
            <div class="skillora-kpi-sub">Calculated from {len(all_scores)} scored response(s)</div>
        </div>
        """
    )
with k3:
    render_html(
        f"""
        <div class="skillora-kpi-card">
            <div class="skillora-kpi-label">Highest Question</div>
            <div class="skillora-kpi-value">{f'{best_score}/10' if best_score is not None else '—'}</div>
            <div class="skillora-kpi-sub">{tier_label}</div>
        </div>
        """
    )
with k4:
    render_html(
        f"""
        <div class="skillora-kpi-card">
            <div class="skillora-kpi-label">Interview Mode</div>
            <div class="skillora-kpi-value" style="font-size:1.35rem;padding-top:0.2rem;">{html.escape(interview_mode)}</div>
            <div class="skillora-kpi-sub">Session ID: {html.escape(str(session_id or 'Active'))}</div>
        </div>
        """
    )

st.space("small")

# Real Per-Question Score Visualization (only shown when real scores exist)
if question_score_rows:
    with st.container(border=True, key="results_chart_card"):
        st.subheader("Question-by-Question Score Breakdown")
        st.caption("Actual Gemini evaluation scores across answered questions (scale 0–10).")
        score_df = pd.DataFrame(question_score_rows).set_index("Question")
        st.bar_chart(score_df, height=230)

st.space("small")

# Overall AI Interview Coaching Section (preserves Retry + 503/429 handling)
analysis = st.session_state.get("final_interview_analysis", "")
analysis_error = st.session_state.get("final_interview_analysis_error", "")
analysis_attempted = st.session_state.get("_final_interview_analysis_attempted", False)

with st.container(border=True, key="results_coaching_container"):
    c_head, c_retry = st.columns([2.2, 1], vertical_alignment="center")
    with c_head:
        st.subheader("Overall AI Assessment & Coaching")
    with c_retry:
        retry_clicked = (
            st.button(
                "Retry Overall AI Evaluation",
                type="secondary",
                icon=":material/refresh:",
                width="stretch",
                key="retry_overall_ai_eval",
            )
            if answered_count > 0
            else False
        )

    if retry_clicked:
        st.session_state.pop("final_interview_analysis_error", None)
        st.session_state["final_interview_analysis"] = ""
        st.session_state["_final_interview_analysis_attempted"] = False
        analysis = ""
        analysis_error = ""
        analysis_attempted = False

    if answered_count == 0:
        st.info(
            "No questions were answered in this session, so overall AI coaching was not generated."
        )
    else:
        if (not analysis or is_ai_error(analysis)) and (not analysis_attempted or retry_clicked):
            with st.status("Generating overall AI coaching assessment...", expanded=True) as status_box:
                note = st.empty()
                note.write(
                    f"Analyzing your {answered_count} answered question(s) for **{role_name}**..."
                )

                def _on_eval_retry(attempt, max_attempts, delay, _err):
                    note.warning(
                        f"Gemini is temporarily busy. Retrying automatically "
                        f"(attempt {attempt + 1} of {max_attempts})..."
                    )

                generated = generate_overall_interview_analysis(
                    candidate,
                    questions,
                    answers,
                    evaluations,
                    on_retry=_on_eval_retry,
                )
                st.session_state["_final_interview_analysis_attempted"] = True
                if is_ai_error(generated):
                    st.session_state["final_interview_analysis"] = ""
                    st.session_state["final_interview_analysis_error"] = generated
                    status_box.update(label="Overall AI assessment temporarily unavailable", state="error")
                else:
                    st.session_state["final_interview_analysis"] = generated
                    st.session_state.pop("final_interview_analysis_error", None)
                    status_box.update(label="Overall AI coaching complete!", state="complete")
                persist_interview_progress()

            analysis = st.session_state.get("final_interview_analysis", "")
            analysis_error = st.session_state.get("final_interview_analysis_error", "")

        if analysis and not is_ai_error(analysis):
            sections = _parse_coaching_sections(analysis)
            if len(sections) >= 2:
                for idx_sec in range(0, len(sections), 2):
                    pair = sections[idx_sec : idx_sec + 2]
                    cols = st.columns(len(pair), gap="medium")
                    for col_idx, (col, (heading, body)) in enumerate(zip(cols, pair)):
                        icon = _SECTION_ICON_MAP.get(heading.casefold(), ":material/insights:")
                        with col:
                            with st.container(border=True, key=f"coach_card_{idx_sec}_{col_idx}"):
                                st.markdown(f"#### {icon} {heading}")
                                st.markdown(body)
            else:
                st.markdown(analysis)
        elif analysis_error:
            st.error(analysis_error)
            st.caption(
                "All your individual answers and scores remain safely saved. "
                "Click **Retry Overall AI Evaluation** above when ready."
            )

st.space("small")

# Multi-Page Professional PDF Download & Actions
pdf_col, nav_col = st.columns([1.4, 1], gap="medium", vertical_alignment="center")
with pdf_col:
    with st.container(border=True, key="results_pdf_card"):
        st.subheader("Download Professional PDF Report")
        st.caption(
            "Includes Cover & Executive Overview, Performance Analysis chart, "
            "Strengths & Action Plan, and Question-by-Question Assessment."
        )
        safe_role = re.sub(r"[^A-Za-z0-9_-]+", "_", role_name).strip("_") or "Interview"
        pdf_filename = f"Skillora_Report_{safe_role}_{session_id or 'Latest'}.pdf"
        try:
            pdf_buffer = io.BytesIO()
            generate_pdf_report(
                candidate,
                result_items,
                pdf_buffer,
                overall_analysis=analysis if (analysis and not is_ai_error(analysis)) else None,
                session_meta={
                    "session_id": session_id or "Active",
                    "profession_category": category_name,
                    "interview_mode": interview_mode,
                    "average_score": avg_score,
                    "best_score": best_score,
                    "answered_count": answered_count,
                    "total_questions": total_questions,
                    "completion_pct": completion_pct,
                },
            )
            pdf_buffer.seek(0)
            st.download_button(
                "Download Multi-Page PDF Report",
                data=pdf_buffer.getvalue(),
                file_name=pdf_filename,
                mime="application/pdf",
                type="primary",
                icon=":material/picture_as_pdf:",
                width="stretch",
                key="results_download_pdf_btn",
            )
        except Exception as pdf_error:
            st.error(f"Could not generate PDF report: {pdf_error}")

with nav_col:
    with st.container(border=True, key="results_actions_card"):
        st.subheader("Next Actions")
        if st.button(
            "Start Another Interview",
            type="primary",
            icon=":material/rocket_launch:",
            width="stretch",
            key="res_action_new",
        ):
            st.switch_page("pages/2_Interview_Setup.py")
        if st.button(
            "Back to Dashboard",
            type="secondary",
            icon=":material/dashboard:",
            width="stretch",
            key="res_action_dash",
        ):
            st.switch_page(dashboard_page)
        if st.button(
            "View Interview History",
            type="secondary",
            icon=":material/history:",
            width="stretch",
            key="res_action_hist",
        ):
            st.switch_page("pages/5_Interview_History.py")

st.space("small")

# Question-by-Question Assessment Cards
with st.container(border=True, key="results_questions_section"):
    st.subheader("Question-by-Question Assessment")
    filter_choice = st.segmented_control(
        "Filter questions",
        ["All", "Answered", "Skipped"],
        default="All",
        key="results_q_filter",
    ) or "All"

    visible_items = [
        item for item in result_items
        if filter_choice == "All"
        or (filter_choice == "Answered" and item["answered"])
        or (filter_choice == "Skipped" and not item["answered"])
    ]
    if not visible_items:
        st.info("No questions match the selected filter.")
    else:
        for item in visible_items:
            q_num = item["index"]
            score_val = item["score"]
            if score_val is not None:
                badge_html = f'<span class="skillora-badge skillora-badge-success">Score: {score_val:g}/10</span>'
            elif item["answered"]:
                badge_html = '<span class="skillora-badge">Evaluated</span>'
            else:
                badge_html = '<span class="skillora-badge skillora-badge-warn">Skipped</span>'

            with st.expander(
                f"Question {q_num}: {item['question'][:90]}{'...' if len(item['question']) > 90 else ''}",
                expanded=(q_num == 1),
            ):
                render_html(f'<div class="skillora-pill-row">{badge_html}</div>')
                st.markdown(f"**Question:** {item['question']}")
                st.markdown(f"**Your Answer:**  \n{item['answer']}")
                if item["answered"]:
                    st.markdown("**AI Evaluation & Feedback:**")
                    if is_ai_error(item["evaluation"]):
                        st.error(item["evaluation"])
                    else:
                        st.info(item["evaluation"])
                else:
                    st.caption("This question was skipped before finishing the interview.")
