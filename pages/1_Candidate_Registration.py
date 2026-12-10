import html

import streamlit as st

from common import render_html
from database import get_candidate_by_email, get_saved_resume_by_email, save_candidate
from profession_catalog import (
    CUSTOM_ROLE_OPTION,
    format_experience_years,
    get_category_names,
    get_roles_for_category,
    infer_profession_category,
    parse_experience_years,
    resolve_role_selection,
)
from resume_parser import extract_resume_text

user = st.session_state.get("user")
if not user or not user.get("email"):
    with st.container(border=True, key="profile_auth_gate"):
        st.warning("Please log in to manage your Skillora AI candidate profile and saved resume.")
        st.page_link("pages/0_Login.py", label="Go to Login", icon=":material/login:")
    st.stop()

auth_email = user["email"].strip().lower()
auth_name = user.get("name", "").strip()

db_profile = get_candidate_by_email(auth_email) or {}
db_saved_resume = get_saved_resume_by_email(auth_email)
session_candidate = st.session_state.get("candidate") or {}
if str(session_candidate.get("email", "")).strip().casefold() != auth_email:
    session_candidate = {}

effective_saved_resume = db_saved_resume or st.session_state.get("saved_resume")
if effective_saved_resume and str(effective_saved_resume.get("resume_text") or "").strip():
    st.session_state["saved_resume"] = {
        "resume_name": str(effective_saved_resume.get("resume_name") or "Saved Resume.pdf").strip(),
        "resume_text": str(effective_saved_resume.get("resume_text")).strip(),
    }
    effective_saved_resume = st.session_state["saved_resume"]
else:
    effective_saved_resume = None

existing_name = (
    session_candidate.get("name")
    or db_profile.get("name")
    or auth_name
)
existing_role = (
    session_candidate.get("role")
    or db_profile.get("role")
    or "Software Developer"
)
existing_exp_years = parse_experience_years(
    session_candidate.get("experience")
    if session_candidate.get("experience") not in (None, "")
    else db_profile.get("experience", 0.0),
    default=0.0,
)
categories = get_category_names()
existing_category = (
    session_candidate.get("profession_category")
    or infer_profession_category(existing_role)
)
if existing_category not in categories:
    existing_category = categories[0]

with st.container(border=True, key="profile_hero"):
    hero_left, hero_right = st.columns([2.1, 1], vertical_alignment="center")
    with hero_left:
        st.badge("PROFILE & CAREER IDENTITY", icon=":material/person:", color="blue")
        st.title("Candidate Profile")
        st.write(
            "Save your profession, experience, and PDF resume once. Interview Setup "
            "automatically detects your saved resume across sessions and logins."
        )
    with hero_right:
        resume_badge = (
            '<span class="skillora-badge skillora-badge-success">Resume Saved & Ready</span>'
            if effective_saved_resume
            else '<span class="skillora-badge skillora-badge-warn">No Resume Uploaded Yet</span>'
        )
        render_html(
            f"""
            <div class="skillora-pill-row" style="justify-content:flex-end;">
                <span class="skillora-badge">{html.escape(auth_email)}</span>
                {resume_badge}
            </div>
            """
        )

st.space("small")

form_col, preview_col = st.columns([1.45, 1], gap="large", vertical_alignment="top")

with form_col:
    with st.container(border=True, key="profile_form_card"):
        st.subheader("1. Personal Information")
        p_col1, p_col2 = st.columns(2, gap="medium")
        with p_col1:
            name = st.text_input(
                "Full Name",
                value=existing_name,
                placeholder="e.g., Aditya Yadav",
                key="profile_name_input",
            )
        with p_col2:
            st.text_input(
                "Account Email",
                value=auth_email,
                disabled=True,
                help="Bound to your authenticated account for strict interview ownership.",
                key="profile_email_locked",
            )

        st.divider()
        st.subheader("2. Professional Information")

        profession_category = st.selectbox(
            "Profession Category",
            options=categories,
            index=categories.index(existing_category),
            key="profile_category_select",
        )

        category_roles = get_roles_for_category(profession_category)
        default_dropdown_role, default_custom_role = resolve_role_selection(
            profession_category,
            existing_role,
        )
        role_idx = (
            category_roles.index(default_dropdown_role)
            if default_dropdown_role in category_roles
            else 0
        )

        role_col, exp_col = st.columns([1.25, 1], gap="medium")
        with role_col:
            selected_role_option = st.selectbox(
                "Primary Job Role",
                options=category_roles,
                index=role_idx,
                key="profile_role_select",
            )
        with exp_col:
            exp_years = st.number_input(
                "Years of Experience",
                min_value=0.0,
                max_value=40.0,
                value=float(existing_exp_years),
                step=0.5,
                format="%.1f",
                help="0.0 = Fresher, 0.5 = 6 months, up to 40.0 years.",
                key="profile_experience_input",
            )

        custom_role_text = ""
        if selected_role_option == CUSTOM_ROLE_OPTION:
            custom_role_text = st.text_input(
                "Custom Job Title",
                value=default_custom_role,
                placeholder="e.g., Technical Recruiter, Cloud Architect, Retail Supervisor",
                key="profile_custom_role_input",
            )

        skills_text = st.text_input(
            "Key Skills / Focus Areas (Optional)",
            value=session_candidate.get("skills", ""),
            placeholder="e.g., Python, SQL, FastAPI  or  Client Discovery, Negotiation, CRM",
            key="profile_skills_input",
        )

        st.caption(f"Experience calibration: **{format_experience_years(exp_years)}**")

        st.divider()
        st.subheader("3. Resume Management")

        if effective_saved_resume:
            word_count = len(effective_saved_resume["resume_text"].split())
            with st.container(border=False, key="resume_ready_card"):
                st.markdown(
                    f"**Saved Resume Ready:** `{effective_saved_resume['resume_name']}`"
                )
                st.caption(
                    f"{word_count:,} extracted words stored for your account. "
                    "Interview Setup will detect this automatically."
                )
            replace_resume = st.toggle(
                "Replace existing saved resume",
                value=False,
                key="profile_replace_resume",
            )
        else:
            with st.container(border=False, key="resume_missing_card"):
                st.markdown("**No PDF resume saved yet**")
                st.caption(
                    "Upload your PDF resume once here to reuse it across interviews, "
                    "or use Without Resume mode anytime in Interview Setup."
                )
            replace_resume = True

        uploaded_pdf = None
        if replace_resume:
            uploaded_pdf = st.file_uploader(
                "Upload PDF Resume (Max 10 MB)",
                type=["pdf"],
                help="Text-based PDF resumes only.",
                key="profile_resume_uploader",
            )

        st.space("small")
        save_col, next_col = st.columns([1.2, 1], gap="medium")
        save_clicked = save_col.button(
            "Save Profile",
            type="primary",
            icon=":material/save:",
            width="stretch",
            key="profile_save_btn",
        )
        setup_clicked = next_col.button(
            "Go to Interview Setup",
            type="secondary",
            icon=":material/tune:",
            width="stretch",
            key="profile_goto_setup_btn",
        )

        if setup_clicked:
            st.switch_page("pages/2_Interview_Setup.py")

        if save_clicked:
            clean_name = (name or "").strip()
            final_role = (
                (custom_role_text or "").strip()
                if selected_role_option == CUSTOM_ROLE_OPTION
                else selected_role_option
            )
            if not clean_name:
                st.error("Please enter your full name before saving.")
            elif not final_role:
                st.error("Please enter your custom job title before saving.")
            else:
                exp_label = format_experience_years(exp_years)
                resume_name = (
                    effective_saved_resume["resume_name"]
                    if effective_saved_resume
                    else "No resume provided"
                )
                resume_text = (
                    effective_saved_resume["resume_text"]
                    if effective_saved_resume
                    else ""
                )

                pdf_error = None
                if uploaded_pdf is not None:
                    with st.spinner("Validating and parsing your PDF resume..."):
                        try:
                            resume_text = extract_resume_text(uploaded_pdf)
                            resume_name = uploaded_pdf.name
                        except ValueError as err:
                            pdf_error = str(err)

                if pdf_error:
                    st.error(pdf_error)
                else:
                    save_candidate(
                        clean_name,
                        auth_email,
                        final_role,
                        exp_label,
                        resume_name,
                        resume_text,
                    )
                    updated_profile = {
                        "name": clean_name,
                        "email": auth_email,
                        "role": final_role,
                        "profession_category": profession_category,
                        "experience": exp_label,
                        "skills": (skills_text or "").strip(),
                        "use_resume": bool(resume_text.strip()),
                        "resume_name": resume_name,
                        "resume_text": resume_text,
                    }
                    st.session_state["candidate"] = updated_profile
                    if resume_text.strip():
                        st.session_state["saved_resume"] = {
                            "resume_name": resume_name,
                            "resume_text": resume_text,
                        }
                    st.session_state["profile_save_feedback"] = (
                        "Profile and resume saved! Interview Setup will automatically detect your saved resume."
                        if resume_text.strip()
                        else "Profile saved! You can upload a resume later or run a Resume-Free interview."
                    )
                    st.rerun()

        feedback_msg = st.session_state.pop("profile_save_feedback", None)
        if feedback_msg:
            st.success(feedback_msg, icon=":material/check_circle:")

with preview_col:
    display_name = existing_name or auth_name or "Candidate"
    initials = "".join(part[0].upper() for part in display_name.split()[:2]) or "S"
    exp_display = format_experience_years(existing_exp_years)
    preview_role = existing_role

    with st.container(border=True, key="profile_summary_card"):
        render_html(
            f"""
            <div style="display:flex;align-items:center;gap:0.9rem;margin-bottom:0.85rem;">
                <div style="width:52px;height:52px;border-radius:16px;display:flex;align-items:center;
                            justify-content:center;font-weight:800;font-size:1.15rem;color:#F8FAFC;
                            background:linear-gradient(135deg,#38BDF8,#3B82F6,#8B5CF6);
                            box-shadow:0 8px 20px rgba(59,130,246,0.35);">
                    {html.escape(initials)}
                </div>
                <div>
                    <div style="font-size:1.1rem;font-weight:700;color:#F8FAFC;">{html.escape(display_name)}</div>
                    <div style="font-size:0.85rem;color:#94A3B8;">{html.escape(auth_email)}</div>
                </div>
            </div>
            <div class="skillora-pill-row">
                <span class="skillora-badge">{html.escape(existing_category)}</span>
                <span class="skillora-badge skillora-badge-violet">{html.escape(exp_display)}</span>
            </div>
            """
        )
        st.markdown(f"**Target Role:** {preview_role}")
        if effective_saved_resume:
            st.markdown(f"**Saved Resume:** `{effective_saved_resume['resume_name']}`")
            with st.expander("Preview extracted resume text", expanded=False):
                preview_text = effective_saved_resume["resume_text"][:1400]
                if len(effective_saved_resume["resume_text"]) > 1400:
                    preview_text += "\n\n..."
                st.text(preview_text)
        else:
            st.markdown("**Saved Resume:** Not uploaded yet")
            st.caption(
                "Tip: Even without a resume, Skillora creates tailored questions from your "
                "profession category, job role, and experience."
            )

        st.divider()
        st.page_link(
            "pages/2_Interview_Setup.py",
            label="Launch Interview Setup",
            icon=":material/play_arrow:",
        )
        st.page_link(
            "pages/5_Interview_History.py",
            label="View Saved & Past Interviews",
            icon=":material/history:",
        )
