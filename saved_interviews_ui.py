import streamlit as st

from database import delete_interview_session, get_saved_interviews
from interview_state import (
    clear_active_interview_state,
    restore_interview_session_by_id,
)
from question_page_registry import get_question_page


def render_saved_interviews_section(owner_email, *, key_prefix="saved"):
    """Render all In-Progress interviews for owner_email with Continue and Delete actions."""
    notice = st.session_state.pop(f"{key_prefix}_notice", None)
    if notice:
        st.success(notice)

    error_notice = st.session_state.pop(f"{key_prefix}_error", None)
    if error_notice:
        st.error(error_notice)

    if not owner_email:
        return

    try:
        saved_sessions = get_saved_interviews(owner_email)
    except Exception as error:
        st.error(f"Could not load saved interviews: {error}")
        return

    if not saved_sessions:
        st.info(
            "You have no saved in-progress interviews right now. "
            "Start a new interview from Setup and use Exit interview anytime to pause."
        )
        return

    for item in saved_sessions:
        session_id = item["session_id"]
        confirm_key = f"{key_prefix}_confirm_delete_{session_id}"

        with st.container(border=True, key=f"{key_prefix}_interview_card_{session_id}"):
            head_col, badge_col = st.columns([3.5, 1.5], vertical_alignment="center")
            with head_col:
                st.markdown(f"### {item['job_role']}")
                st.caption(
                    f"{item['profession_category']} · {item['experience']}"
                )
            with badge_col:
                mode_label = "With Resume" if item["use_resume"] else "Without Resume"
                st.badge("In Progress", icon=":material/pause_circle:", color="orange")
                st.caption(mode_label)

            meta_col1, meta_col2, meta_col3 = st.columns(3, gap="medium")
            meta_col1.caption("LAST UPDATED")
            meta_col1.write(item["updated_at"] or item["started_at"] or "Not available")
            meta_col2.caption("PROGRESS")
            meta_col2.write(
                f"{item['answered_questions']} / {item['total_questions']} answered "
                f"({item['progress_pct']}%)"
            )
            meta_col3.caption("DIFFICULTY")
            meta_col3.write(item["difficulty"])

            st.progress(min(max(item["progress_pct"] / 100.0, 0.0), 1.0))

            if st.session_state.get(confirm_key):
                st.warning(
                    f"Delete saved interview **{item['job_role']}**? "
                    "This removes only this saved session and its answers; "
                    "your profile and other interviews remain safe."
                )
                yes_col, cancel_col = st.columns(2, gap="small")
                if yes_col.button(
                    "Yes, delete interview",
                    type="primary",
                    icon=":material/delete_forever:",
                    width="stretch",
                    key=f"{key_prefix}_yes_del_{session_id}"
                ):
                    try:
                        deleted = delete_interview_session(session_id, owner_email)
                        if deleted:
                            if st.session_state.get("interview_session_id") == session_id:
                                clear_active_interview_state()
                            st.session_state.pop(confirm_key, None)
                            st.session_state[f"{key_prefix}_notice"] = (
                                f"Deleted saved interview: {item['job_role']}."
                            )
                            st.rerun()
                        else:
                            st.session_state.pop(confirm_key, None)
                            st.session_state[f"{key_prefix}_error"] = (
                                "Could not delete this interview or access was denied."
                            )
                            st.rerun()
                    except Exception:
                        st.session_state.pop(confirm_key, None)
                        st.session_state[f"{key_prefix}_error"] = (
                            "An error occurred while deleting the saved interview."
                        )
                        st.rerun()

                if cancel_col.button(
                    "Cancel",
                    type="secondary",
                    width="stretch",
                    key=f"{key_prefix}_cancel_del_{session_id}"
                ):
                    st.session_state.pop(confirm_key, None)
                    st.rerun()
            else:
                cont_col, del_col = st.columns([2, 1], gap="small")
                if cont_col.button(
                    "Continue interview",
                    type="primary",
                    icon=":material/play_arrow:",
                    width="stretch",
                    key=f"{key_prefix}_continue_{session_id}"
                ):
                    restored = restore_interview_session_by_id(
                        st.session_state.get("user"),
                        session_id
                    )
                    if not restored:
                        st.error(
                            "This saved interview could not be restored "
                            "(it may already be completed or unavailable)."
                        )
                    elif not st.session_state.get("practice_completed", False):
                        st.switch_page("pages/10_Practice_Question.py")
                    else:
                        target_page = get_question_page(
                            st.session_state.get("current_question", 0)
                        )
                        st.switch_page(target_page or "pages/3_Interview_Test.py")

                if del_col.button(
                    "Delete interview",
                    type="secondary",
                    icon=":material/delete:",
                    width="stretch",
                    key=f"{key_prefix}_delete_{session_id}"
                ):
                    st.session_state[confirm_key] = True
                    st.rerun()
