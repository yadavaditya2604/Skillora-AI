import streamlit as st
from threading import RLock


QUESTION_URL_PREFIX = "interview-question-"
PRACTICE_URL_PATH = "practice-question"
MINIMUM_QUESTION_PAGES = 25
_QUESTION_PAGES = {}
_PAGE_LOCK = RLock()


def build_question_pages(question_count):
    """Register stable, hidden routes for question-by-question interview pages."""
    count = max(MINIMUM_QUESTION_PAGES, int(question_count or 0))
    with _PAGE_LOCK:
        for index in range(count):
            if index in _QUESTION_PAGES:
                continue

            def render_question(index=index):
                from interview_question import render_interview_question

                render_interview_question(index)

            _QUESTION_PAGES[index] = st.Page(
                render_question,
                title=f"Question {index + 1}",
                icon=":material/chat:",
                url_path=f"{QUESTION_URL_PREFIX}{index + 1}",
                visibility="hidden",
            )

        return [_QUESTION_PAGES[index] for index in range(count)]


def get_question_page(index):
    try:
        return _QUESTION_PAGES.get(int(index))
    except (TypeError, ValueError):
        return None
