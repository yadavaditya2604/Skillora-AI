import html

import streamlit as st

from common import render_html
from database import get_candidate_by_email, get_saved_resume_by_email, save_candidate, start_interview_session
from interview_agent import (
    generate_interview_questions,
    is_ai_error,
    parse_interview_questions,
)
from interview_state import clear_active_interview_state, persist_interview_progress
from profession_catalog import (
    CUSTOM_ROLE_OPTION,
    INTERVIEW_DIFFICULTIES,
    format_experience_years,
    get_category_names,
    get_roles_for_category,
    infer_profession_category,
    parse_experience_years,
    resolve_role_selection,
)
from question_page_registry import get_question_page
from resume_parser import extract_resume_text

if st.session_state.pop("_start_interview_after_generation", False):
    st.switch_page("pages/10_Practice_Question.py")

user = st.session_state.get("user")
if not user or not user.get("email"):
    st.warning("Please log in to configure and start an interview.")
    st.page_link("pages/0_Login.py", label="Go to Login", icon=":material/login:")
    st.stop()

account_email = user["email"].strip().lower()

# Hydrate profile & persisted saved resume so Setup detects saved PDFs across logins & resume-free runs.
db_candidate = get_candidate_by_email(account_email) or {}
db_saved_resume = get_saved_resume_by_email(account_email)
session_candidate = st.session_state.get("candidate") or {}
if str(session_candidate.get("email", "")).strip().casefold() != account_email:
    session_candidate = {}

saved_resume = db_saved_resume or st.session_state.get("saved_resume")
if saved_resume and str(saved_resume.get("resume_text") or "").strip():
    st.session_state["saved_resume"] = {
        "resume_name": str(saved_resume.get("resume_name") or "Saved Resume.pdf").strip(),
        "resume_text": str(saved_resume.get("resume_text")).strip(),
    }
    saved_resume = st.session_state["saved_resume"]
else:
    saved_resume = None

default_name = (
    session_candidate.get("name")
    or db_candidate.get("name")
    or user.get("name", "")
)
default_role = (
    session_candidate.get("role")
    or db_candidate.get("role")
    or ""
)
default_category = session_candidate.get("profession_category") or infer_profession_category(default_role)
categories = get_category_names()
if default_category not in categories:
    default_category = categories[0]

default_exp_years = parse_experience_years(
    session_candidate.get("experience")
    if session_candidate.get("experience") not in (None, "")
    else db_candidate.get("experience"),
    default=0.0,
)
default_use_resume = bool(
    session_candidate["use_resume"]
    if "use_resume" in session_candidate
    else saved_resume is not None
)

with st.container(border=True, key="setup_hero"):
    hero_left, hero_right = st.columns([2.1, 1], vertical_alignment="center")
    with hero_left:
        st.badge("STEP-BY-STEP INTERVIEW BUILDER", icon=":material/tune:", color="blue")
        st.title("Configure Your AI Interview")
        st.write(
            "Choose resume-based or resume-free personalization, calibrate difficulty to your "
            "exact role and experience, and begin with an untimed warm-up question."
        )
    with hero_right:
        resume_pill = (
            f'<span class="skillora-badge skillora-badge-success">Saved Resume: {html.escape(saved_resume["resume_name"][:24])}</span>'
            if saved_resume
            else '<span class="skillora-badge">Resume-Free or Upload PDF</span>'
        )
        render_html(
            f"""
            <div class="skillora-pill-row" style="justify-content:flex-end;">
                {resume_pill}
                <span class="skillora-badge skillora-badge-violet">8 Questions + Warm-Up</span>
            </div>
            """
        )

# Surface active in-progress interview banner prominently if one exists.
if (
    "interview_questions" in st.session_state
    and not st.session_state.get("interview_session_completed", False)
):
    questions_raw = st.session_state["interview_questions"]
    active_list = [line.strip() for line in questions_raw.splitlines() if line.strip()]
    answered_count = len(st.session_state.get("answers", {}))
    active_role = (session_candidate.get("role") or "Active Interview")
    with st.container(border=True, key="setup_active_banner"):
        b_left, b_right = st.columns([2.2, 1], vertical_alignment="center")
        with b_left:
            st.markdown(
                f"**Saved interview in progress — {active_role}**  \n"
                f"{answered_count} of {len(active_list)} questions answered. "
                "Your timer and saved responses are preserved."
            )
        with b_right:
            if st.button(
                "Continue saved interview",
                type="primary",
                icon=":material/play_circle:",
                width="stretch",
                key="setup_continue_active_btn",
            ):
                if not st.session_state.get("practice_completed", False):
                    st.switch_page("pages/10_Practice_Question.py")
                else:
                    current = st.session_state.get("current_question", 0)
                    current_question_page = get_question_page(current)
                    if current_question_page is not None:
                        st.switch_page(current_question_page)
                    else:
                        st.error("The current question page is not available. Start a new interview below.")

st.space("small")

main_col, summary_col = st.columns([1.5, 1], gap="large", vertical_alignment="top")

with main_col:
    with st.container(border=True, key="interview_setup_form_card"):
        # Step 1: Interview Mode & Saved Resume Detection
        st.markdown("### 1. Choose Interview Mode")
        mode_choice = st.radio(
            "Personalization mode",
            ["Option A: Interview with Resume (PDF)", "Option B: Interview without Resume"],
            index=0 if default_use_resume else 1,
            horizontal=True,
            key="setup_mode_radio",
        )
        use_resume = mode_choice.startswith("Option A")

        uploaded_resume = None
        if use_resume:
            if saved_resume is not None:
                word_count = len(saved_resume["resume_text"].split())
                with st.container(border=False, key="resume_ready_card"):
                    st.markdown(
                        f"**Saved Resume Detected:** `{saved_resume['resume_name']}`"
                    )
                    st.caption(
                        f"Loaded automatically from your profile ({word_count:,} words ready). "
                        "No re-upload required."
                    )
                replace_saved = st.toggle(
                    "Upload a different PDF resume instead",
                    value=False,
                    key="setup_replace_saved_resume",
                )
                if replace_saved:
                    uploaded_resume = st.file_uploader(
                        "Upload replacement PDF resume",
                        type=["pdf"],
                        key="setup_replace_resume_uploader",
                    )
            else:
                with st.container(border=False, key="resume_missing_card"):
                    st.markdown("**No saved resume found yet**")
                    st.caption(
                        "Upload a text-based PDF resume below (it will also be saved to your profile for future sessions)."
                    )
                uploaded_resume = st.file_uploader(
                    "Upload your resume (PDF)",
                    type=["pdf"],
                    key="setup_initial_resume_uploader",
                )
        else:
            st.info(
                "Resume-free mode active: Gemini generates role-specific questions strictly from "
                "your profession category, job role, years of experience, and optional skills. "
                "Your previously saved profile resume remains untouched."
            )

        st.divider()

        # Step 2: Profession & Job Role
        st.markdown("### 2. Profession & Target Job Role")
        cat_col, role_col = st.columns(2, gap="medium")
        with cat_col:
            profession_category = st.selectbox(
                "Profession category",
                categories,
                index=categories.index(default_category),
                key="setup_profession_category",
            )

        category_roles = get_roles_for_category(profession_category)
        default_dropdown_role, default_custom_role = resolve_role_selection(
            profession_category, default_role
        )
        role_index = (
            category_roles.index(default_dropdown_role)
            if default_dropdown_role in category_roles
            else 0
        )
        with role_col:
            selected_role = st.selectbox(
                "Job role",
                category_roles,
                index=role_index,
                key="setup_job_role",
            )

        custom_role = ""
        if selected_role == CUSTOM_ROLE_OPTION:
            custom_role = st.text_input(
                "Custom job title",
                value=default_custom_role,
                placeholder="Enter your exact job title",
                key="setup_custom_job_role",
            )

        st.divider()

        # Step 3: Experience & Skills
        st.markdown("### 3. Experience & Focus Areas")
        name_col, exp_col = st.columns(2, gap="medium")
        with name_col:
            candidate_name = st.text_input(
                "Candidate name",
                value=default_name,
                placeholder="Your full name",
                key="setup_candidate_name",
            )
        with exp_col:
            experience_years = st.number_input(
                "Years of experience",
                min_value=0.0,
                max_value=40.0,
                value=default_exp_years,
                step=0.5,
                format="%.1f",
                help="0.0 = Fresher, 0.5 = 6 months, or enter up to 40 years.",
                key="setup_experience_years",
            )
            formatted_experience = format_experience_years(experience_years)
            st.caption(f"Calibrated level: **{formatted_experience}**")

        skills = st.text_input(
            "Relevant skills / focus areas (optional)",
            value=session_candidate.get("skills", ""),
            placeholder="e.g., React, SQL, System Design  or  B2B Discovery, Negotiation, CRM",
            key="setup_skills",
        )

        st.divider()

        # Step 4: Voice & Difficulty
        st.markdown("### 4. Interview Settings")
        voice_col, diff_col = st.columns(2, gap="medium")
        with voice_col:
            voice_gender = st.selectbox(
                "Question reading voice",
                ["Male", "Female"],
                index=0 if st.session_state.get("voice_gender", "Male") == "Male" else 1,
                key="setup_voice_gender",
            )
        with diff_col:
            default_diff = st.session_state.get(
                "interview_difficulty",
                INTERVIEW_DIFFICULTIES[0],
            )
            diff_index = (
                INTERVIEW_DIFFICULTIES.index(default_diff)
                if default_diff in INTERVIEW_DIFFICULTIES
                else 0
            )
            interview_difficulty = st.selectbox(
                "Interview difficulty",
                INTERVIEW_DIFFICULTIES,
                index=diff_index,
                key="setup_difficulty",
            )

        st.space("small")
        is_generating = bool(st.session_state.get("_generating_questions_lock"))
        generate_clicked = st.button(
            "Start AI Interview (8 Questions + Warm-Up)",
            width="stretch",
            type="primary",
            icon=":material/rocket_launch:",
            disabled=is_generating,
            key="setup_generate_questions",
        )

with summary_col:
    preview_role = (
        custom_role.strip()
        if selected_role == CUSTOM_ROLE_OPTION and custom_role.strip()
        else (selected_role if selected_role != CUSTOM_ROLE_OPTION else "Custom Role")
    )
    mode_label = "With Resume (PDF)" if use_resume else "Without Resume"
    active_resume_label = (
        uploaded_resume.name
        if uploaded_resume is not None
        else (saved_resume["resume_name"] if (use_resume and saved_resume) else "Not selected")
    )

    with st.container(border=True, key="setup_preview_card"):
        st.subheader("Live Interview Blueprint")
        render_html(
            f"""
            <div class="skillora-pill-row">
                <span class="skillora-badge">{html.escape(profession_category)}</span>
                <span class="skillora-badge skillora-badge-violet">{html.escape(formatted_experience)}</span>
            </div>
            """
        )
        st.markdown(f"**Target Role:** {preview_role}")
        st.markdown(f"**Mode:** {mode_label}")
        if use_resume:
            st.markdown(f"**Resume Source:** `{active_resume_label}`")
        st.markdown(f"**Difficulty:** {interview_difficulty}")
        st.markdown(f"**Voice Reader:** {voice_gender} (Piper TTS)")

        st.divider()
        st.markdown("**What happens next**")
        st.caption("1. Untimed **Warm-Up** question to test audio and mic comfort.")
        st.caption("2. **8 tailored timed questions** read aloud with Stop Reading support.")
        st.caption("3. Pause anytime with **Exit Interview** or complete early via **Finish Interview**.")
        st.caption("4. Detailed AI scoring, coaching & downloadable multi-page PDF report.")

        st.divider()
        st.page_link(
            "pages/1_Candidate_Registration.py",
            label="Manage Profile & Saved Resume",
            icon=":material/person:",
        )

if generate_clicked:
    final_role = custom_role.strip() if selected_role == CUSTOM_ROLE_OPTION else selected_role
    if not candidate_name.strip():
        st.error("Please enter your candidate name.")
    elif not final_role:
        st.error("Please enter a custom job title.")
    elif use_resume and uploaded_resume is None and saved_resume is None:
        st.error(
            "Please upload a PDF resume, or switch to 'Option B: Interview without Resume'."
        )
    else:
        st.session_state["_generating_questions_lock"] = True
        try:
            if use_resume:
                if uploaded_resume is not None:
                    resume_text = extract_resume_text(uploaded_resume)
                    resume_name = uploaded_resume.name
                    st.session_state["saved_resume"] = {
                        "resume_name": resume_name,
                        "resume_text": resume_text,
                    }
                else:
                    resume_text = saved_resume["resume_text"]
                    resume_name = saved_resume.get("resume_name", "Saved Resume.pdf")
            else:
                resume_text = ""
                resume_name = "No resume provided"

            updated_candidate = {
                "name": candidate_name.strip(),
                "email": account_email,
                "role": final_role,
                "profession_category": profession_category,
                "experience": formatted_experience,
                "skills": skills.strip(),
                "use_resume": use_resume,
                "resume_name": resume_name,
                "resume_text": resume_text,
            }
            save_candidate(
                updated_candidate["name"],
                updated_candidate["email"],
                updated_candidate["role"],
                updated_candidate["experience"],
                updated_candidate["resume_name"],
                updated_candidate["resume_text"],
            )
            st.session_state["candidate"] = updated_candidate

            with st.status(
                f"Preparing your {final_role} interview...",
                expanded=True,
            ) as status_box:
                status_note = st.empty()
                status_note.write(
                    f"Generating 8 personalized questions for **{final_role}** "
                    f"({formatted_experience})..."
                )

                def _on_retry(attempt, max_attempts, delay, _err):
                    status_note.warning(
                        f"Gemini is experiencing high demand. Retrying automatically "
                        f"(attempt {attempt + 1} of {max_attempts})..."
                    )

                questions = generate_interview_questions(
                    updated_candidate["name"],
                    updated_candidate["role"],
                    updated_candidate["experience"],
                    updated_candidate["resume_text"],
                    profession_category=updated_candidate["profession_category"],
                    skills=updated_candidate["skills"],
                    use_resume=updated_candidate["use_resume"],
                    difficulty=interview_difficulty,
                    on_retry=_on_retry,
                )

                if is_ai_error(questions):
                    status_box.update(label="Could not generate questions", state="error")
                    st.error(
                        questions
                        if isinstance(questions, str) and questions.strip()
                        else "AI could not generate interview questions. Please try again."
                    )
                else:
                    question_list = parse_interview_questions(questions)
                    if not question_list:
                        status_box.update(label="Unexpected response format", state="error")
                        st.error(
                            "AI returned an unexpected question format. "
                            "Please click Start AI Interview to try again."
                        )
                    else:
                        status_box.update(label="Interview ready!", state="complete")
                        normalized_questions = "\n".join(question_list)
                        saved_resume_copy = st.session_state.get("saved_resume")
                        clear_active_interview_state()
                        if saved_resume_copy:
                            st.session_state["saved_resume"] = saved_resume_copy
                        st.session_state["candidate"] = updated_candidate
                        st.session_state["interview_questions"] = normalized_questions
                        st.session_state["current_question"] = 0
                        st.session_state["answers"] = {}
                        st.session_state["evaluations"] = {}
                        st.session_state["show_evaluation"] = False
                        st.session_state["auto_read_question"] = 0
                        st.session_state["voice_gender"] = voice_gender
                        st.session_state["interview_difficulty"] = interview_difficulty
                        st.session_state["practice_completed"] = False

                        session_id = start_interview_session(
                            account_email,
                            len(question_list),
                            owner_email=account_email,
                        )
                        st.session_state["interview_session_id"] = session_id
                        st.session_state["interview_session_completed"] = False
                        persist_interview_progress()

                        st.success(
                            f"{len(question_list)} personalized interview questions generated!"
                        )
                        st.session_state["_start_interview_after_generation"] = True
                        st.session_state.pop("_generating_questions_lock", None)
                        st.rerun()

        except ValueError as validation_error:
            st.error(f"Resume validation error: {validation_error}")
        except Exception as error:
            st.error(f"Could not set up your interview: {error}")
        finally:
            st.session_state.pop("_generating_questions_lock", None)
