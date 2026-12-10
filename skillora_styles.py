"""Unified Skillora SaaS design system CSS."""

SKILLORA_GLOBAL_CSS = """
<style>
html {
    scroll-behavior: smooth;
}

html,
body,
[data-testid="stAppViewContainer"],
main {
    font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    overflow-x: clip;
}

/* Core Skillora Deep Navy & Electric Blue Canvas */
body,
main {
    background:
        radial-gradient(ellipse at 10% 0%, rgba(59, 130, 246, .16), transparent 36rem),
        radial-gradient(ellipse at 92% 12%, rgba(56, 189, 248, .10), transparent 30rem),
        radial-gradient(ellipse at 50% 60%, rgba(139, 92, 246, .06), transparent 40rem),
        #080D1A !important;
}

main .block-container {
    max-width: 1340px;
    padding-left: clamp(1rem, 3vw, 2.75rem);
    padding-right: clamp(1rem, 3vw, 2.75rem);
    padding-bottom: 3.5rem;
}

main h1,
main h2,
main h3,
main h4 {
    color: #F8FAFC;
    letter-spacing: -.025em;
}

main h1 {
    font-size: clamp(1.95rem, 3.4vw, 2.95rem);
    line-height: 1.1;
    font-weight: 800;
    margin-bottom: .5rem;
}

main h2 {
    font-size: clamp(1.45rem, 2.3vw, 2rem);
    line-height: 1.2;
    font-weight: 700;
}

main h3 {
    font-size: clamp(1.12rem, 1.5vw, 1.35rem);
    line-height: 1.3;
    font-weight: 650;
}

main p,
main li {
    color: #E2E8F0;
    line-height: 1.6;
}

main a {
    color: #93C5FD;
    text-decoration-thickness: 1px;
    text-underline-offset: 3px;
}

main a:hover {
    color: #FFFFFF;
}

.skillora-gradient-text {
    background: linear-gradient(120deg, #F8FAFC 10%, #60A5FA 55%, #38BDF8 95%);
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
}

/* Header & Navigation — Full-Width Edge-to-Edge Clickable Bar */
header[data-testid="stHeader"] {
    background: transparent !important;
    border-bottom: none !important;
    pointer-events: none !important;
    height: auto !important;
}

header[data-testid="stHeader"] * {
    pointer-events: none !important;
}

header[data-testid="stHeader"] [data-testid="stToolbarActions"],
header[data-testid="stHeader"] [data-testid="stToolbarActions"] *,
header[data-testid="stHeader"] [data-testid="stMainMenu"],
header[data-testid="stHeader"] [data-testid="stMainMenu"] *,
header[data-testid="stHeader"] [data-testid="stAppDeployButton"],
header[data-testid="stHeader"] [data-testid="stAppDeployButton"] *,
header[data-testid="stHeader"] [data-testid="stStatusWidget"],
header[data-testid="stHeader"] [data-testid="stStatusWidget"] *,
header[data-testid="stHeader"] [data-testid="stExpandSidebarButton"],
header[data-testid="stHeader"] [data-testid="stExpandSidebarButton"] *,
header[data-testid="stHeader"] [data-testid="stSidebarCollapsedControl"],
header[data-testid="stHeader"] [data-testid="stSidebarCollapsedControl"] * {
    pointer-events: auto !important;
}

[data-testid="stDecoration"] {
    display: none !important;
}

.st-key-skillora_nav {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    width: 100%;
    max-width: 100vw;
    margin: 0 !important;
    box-sizing: border-box;
    z-index: 999995;
    min-height: 64px;
    padding: 0.55rem clamp(3.9rem, 5vw, 5.2rem) 0.55rem clamp(1rem, 2.8vw, 2.4rem);
    border: none !important;
    border-bottom: 1px solid rgba(96, 165, 250, 0.24) !important;
    border-radius: 0 !important;
    background: linear-gradient(105deg, rgba(8, 15, 32, 0.96), rgba(15, 29, 58, 0.95), rgba(17, 36, 72, 0.94));
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    box-shadow: 0 12px 36px rgba(2, 8, 23, 0.45), inset 0 -1px 0 rgba(56, 189, 248, 0.14);
    pointer-events: auto !important;
}

.st-key-skillora_nav > div {
    align-items: center !important;
}

.st-key-skillora_nav [data-testid="stElementContainer"] {
    margin: 0 !important;
    position: relative;
    z-index: 2;
}

.skillora-nav-spacer {
    height: 4.7rem;
}

.st-key-skillora_brand {
    display: inline-flex !important;
    align-items: center !important;
    gap: 0.65rem !important;
    padding: 0.15rem 0.75rem 0.15rem 0 !important;
    margin: 0 !important;
    min-height: 42px;
    flex-shrink: 0;
}

.st-key-skillora_brand > div {
    display: flex !important;
    align-items: center !important;
    margin: 0 !important;
    padding: 0 !important;
}

.st-key-skillora_brand [data-testid="stImage"],
.st-key-skillora_brand [data-testid="stImageContainer"],
.st-key-skillora_brand [data-testid="stMarkdownContainer"] {
    display: flex !important;
    align-items: center !important;
    margin: 0 !important;
    padding: 0 !important;
    line-height: 1 !important;
}

.st-key-skillora_brand img {
    display: block !important;
    width: 38px !important;
    height: 38px !important;
    object-fit: contain !important;
    margin: 0 !important;
}

.st-key-skillora_brand p {
    display: inline-flex !important;
    align-items: center !important;
    gap: 0.45rem !important;
    font-size: 1.16rem !important;
    font-weight: 700 !important;
    letter-spacing: -0.02em;
    line-height: 1.15 !important;
    margin: 0 !important;
    padding: 0 !important;
    color: #F8FAFC !important;
    white-space: nowrap;
}

.st-key-skillora_nav [data-testid="stPageLink"],
.st-key-skillora_nav [data-testid="stPageLink-NavLink"] {
    display: inline-flex !important;
    align-items: center !important;
    pointer-events: auto !important;
    cursor: pointer !important;
    position: relative;
    z-index: 3;
}

.st-key-skillora_nav [data-testid="stPageLink-NavLink"] {
    min-height: 38px;
    padding: 0.38rem 0.82rem !important;
    border-radius: 10px !important;
    transition: background-color 160ms ease, color 160ms ease, border-color 160ms ease, transform 160ms ease;
}

/* Skillora SaaS Authenticated Surface Cards & KPI Components */
.skillora-pill-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    align-items: center;
    margin: 0.35rem 0 0.75rem;
}

.skillora-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.28rem 0.72rem;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
    letter-spacing: 0.02em;
    background: rgba(59, 130, 246, 0.16);
    border: 1px solid rgba(96, 165, 250, 0.35);
    color: #BFDBFE;
}

.skillora-badge-success {
    background: rgba(16, 185, 129, 0.14);
    border-color: rgba(52, 211, 153, 0.38);
    color: #A7F3D0;
}

.skillora-badge-warn {
    background: rgba(245, 158, 11, 0.14);
    border-color: rgba(251, 191, 36, 0.38);
    color: #FDE68A;
}

.skillora-badge-violet {
    background: rgba(139, 92, 246, 0.16);
    border-color: rgba(167, 139, 250, 0.38);
    color: #DDD6FE;
}

.skillora-kpi-card {
    background: linear-gradient(155deg, rgba(15, 29, 58, 0.9), rgba(11, 19, 39, 0.94));
    border: 1px solid rgba(96, 165, 250, 0.24);
    border-radius: 18px;
    padding: 1.05rem 1.15rem;
    box-shadow: 0 12px 30px rgba(2, 8, 23, 0.32);
    transition: transform 200ms ease, border-color 200ms ease, box-shadow 200ms ease;
    height: 100%;
}

.skillora-kpi-card:hover {
    transform: translateY(-2px);
    border-color: rgba(56, 189, 248, 0.5);
    box-shadow: 0 18px 36px rgba(2, 8, 23, 0.45);
}

.skillora-kpi-label {
    font-size: 0.78rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #93C5FD;
    margin-bottom: 0.35rem;
}

.skillora-kpi-value {
    font-size: 1.85rem;
    font-weight: 800;
    letter-spacing: -0.03em;
    color: #F8FAFC;
    line-height: 1.15;
}

.skillora-kpi-sub {
    font-size: 0.82rem;
    color: #94A3B8;
    margin-top: 0.32rem;
}

.skillora-progress-track {
    width: 100%;
    height: 8px;
    background: rgba(30, 41, 59, 0.85);
    border-radius: 999px;
    overflow: hidden;
    margin: 0.45rem 0 0.25rem;
}

.skillora-progress-fill {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, #3B82F6, #22D3EE, #818CF8);
    transition: width 480ms cubic-bezier(0.22, 1, 0.36, 1);
}

.st-key-auth_hero_card,
.st-key-dashboard_hero,
.st-key-profile_hero,
.st-key-setup_hero,
.st-key-history_hero,
.st-key-results_hero {
    background: linear-gradient(135deg, rgba(15, 29, 60, 0.92), rgba(23, 44, 88, 0.86), rgba(30, 41, 82, 0.84));
    border: 1px solid rgba(96, 165, 250, 0.28);
    border-radius: 22px;
    padding: 1.45rem 1.65rem;
    box-shadow: 0 20px 44px rgba(2, 8, 23, 0.36);
}

.st-key-resume_ready_card {
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.12), rgba(14, 116, 144, 0.14));
    border: 1px solid rgba(52, 211, 153, 0.42);
    border-radius: 16px;
    padding: 1rem 1.2rem;
}

.st-key-resume_missing_card {
    background: linear-gradient(135deg, rgba(30, 58, 138, 0.18), rgba(15, 23, 42, 0.72));
    border: 1px dashed rgba(96, 165, 250, 0.42);
    border-radius: 16px;
    padding: 1rem 1.2rem;
}

.st-key-skillora_nav a {
    border-radius: 10px;
    font-weight: 600;
    text-decoration: none;
    white-space: nowrap;
    padding: .32rem .65rem;
    color: #CBD5E1;
}

.st-key-skillora_nav a:hover {
    background: rgba(59, 130, 246, .14);
    color: #FFFFFF;
}

[class*="st-key-skillora_nav_active_"] a {
    background: linear-gradient(135deg, rgba(37, 99, 235, .28), rgba(56, 189, 248, .18)) !important;
    border: 1px solid rgba(96, 165, 250, .48);
    color: #F8FAFC !important;
    box-shadow: 0 4px 14px rgba(37, 99, 235, .22);
}

.skillora-nav-anchor {
    display: inline-flex;
    align-items: center;
    padding: .34rem .72rem;
    border-radius: 10px;
    font-size: .92rem;
    font-weight: 600;
    color: #CBD5E1 !important;
    text-decoration: none !important;
    white-space: nowrap;
    transition: background-color 160ms ease, color 160ms ease;
}

.skillora-nav-anchor:hover {
    background: rgba(59, 130, 246, .14);
    color: #FFFFFF !important;
}

.skillora-anchor-target {
    scroll-margin-top: 9.25rem;
}

/* Primary Action Buttons & Inputs (Active Regardless of Reduced-Motion Setting) */
main button:not([aria-haspopup]):not([role="tab"]):not([aria-label="Show password"]):not([aria-label^="Help for"]) {
    background: linear-gradient(135deg, #2563EB, #3B82F6) !important;
    border: 1px solid rgba(147, 197, 253, .55) !important;
    color: #F8FAFC !important;
    border-radius: 12px !important;
    font-weight: 600 !important;
    box-shadow: 0 6px 18px rgba(37, 99, 235, .26);
}

main button:not([aria-haspopup]):not([role="tab"]):not([aria-label="Show password"]):not([aria-label^="Help for"]):hover {
    background: linear-gradient(135deg, #1D4ED8, #60A5FA) !important;
    border-color: #BAE6FD !important;
    box-shadow: 0 10px 24px rgba(59, 130, 246, .38) !important;
}

main button:not([aria-haspopup]):not([role="tab"]):not([aria-label="Show password"]):not([aria-label^="Help for"]):active {
    transform: translateY(0) scale(0.99) !important;
}

main [class*="st-key-recording_toggle_"] button,
main .st-key-practice_recording_toggle button,
main [class*="st-key-evaluate_answer_"] button {
    box-sizing: border-box !important;
    height: 48px !important;
    min-height: 48px !important;
    padding: 10px 14px !important;
    border-radius: 12px !important;
    font-size: 14px !important;
    font-weight: 600 !important;
    line-height: 1.2 !important;
}

main button:focus-visible {
    outline: 3px solid rgba(96, 165, 250, .62) !important;
    outline-offset: 2px;
}

main button[aria-label="Show password"],
main button[aria-label^="Help for"] {
    background: transparent !important;
    border: 0 !important;
    box-shadow: none !important;
    color: #B8CCE5 !important;
    transform: none !important;
}

main button[aria-label="Show password"]:hover,
main button[aria-label^="Help for"]:hover {
    background: #223857 !important;
    box-shadow: none !important;
}

[class*="st-key-exit_interview"] button,
[class*="st-key-stop_question_audio_"] button,
.st-key-stop_practice_audio button {
    background: linear-gradient(135deg, #162640, #1D3354) !important;
    border: 1px solid #486B96 !important;
    color: #E2E8F0 !important;
    box-shadow: none !important;
}

[class*="st-key-exit_interview"] button:hover,
[class*="st-key-stop_question_audio_"] button:hover,
.st-key-stop_practice_audio button:hover {
    background: linear-gradient(135deg, #213A5E, #2C4B78) !important;
    border-color: #7DD3FC !important;
    color: #FFFFFF !important;
    box-shadow: 0 8px 20px rgba(56, 189, 248, .22) !important;
}

[class*="st-key-finish_interview_early_"] button {
    background: linear-gradient(135deg, #1E3A5F, #274C77) !important;
    border: 1px solid rgba(96, 165, 250, .58) !important;
    color: #F1F5F9 !important;
}

[class*="st-key-finish_interview_early_"] button:hover {
    background: linear-gradient(135deg, #264975, #325F94) !important;
    border-color: #93C5FD !important;
    color: #FFFFFF !important;
}

main button:disabled {
    opacity: .55;
    box-shadow: none !important;
    transform: none !important;
}

/* Inputs & Textareas */
main input[type="text"],
main input[type="email"],
main input[type="password"],
main input[type="number"],
main input[type="search"],
main textarea {
    background-color: #13233B !important;
    border: 1px solid #38557C !important;
    border-radius: 12px !important;
    color: #F8FAFC !important;
    caret-color: #7DD3FC;
    transition: background-color 160ms ease, border-color 160ms ease, box-shadow 160ms ease;
}

main input[type="text"]::placeholder,
main input[type="email"]::placeholder,
main input[type="password"]::placeholder,
main input[type="number"]::placeholder,
main input[type="search"]::placeholder,
main textarea::placeholder {
    color: #94A3B8 !important;
    opacity: 1;
}

main input[type="text"]:focus,
main input[type="email"]:focus,
main input[type="password"]:focus,
main input[type="number"]:focus,
main input[type="search"]:focus,
main textarea:focus {
    background-color: #182C4A !important;
    border-color: #60A5FA !important;
    box-shadow: 0 0 0 3px rgba(59, 130, 246, .24) !important;
}

/* Shared Hero & Surface Cards */
.st-key-home_hero,
.st-key-home_cta,
.st-key-dashboard_hero,
.st-key-login_intro,
.st-key-signup_intro {
    box-sizing: border-box;
    padding: clamp(1.35rem, 3vw, 2.6rem);
    border: 1px solid rgba(96, 165, 250, .28);
    border-radius: 24px;
    background:
        radial-gradient(ellipse at 96% 4%, rgba(56, 189, 248, .18), transparent 26rem),
        radial-gradient(ellipse at 4% 96%, rgba(139, 92, 246, .12), transparent 22rem),
        linear-gradient(145deg, #0E172A 0%, #12203B 58%, #16294B 100%);
    box-shadow: 0 24px 56px rgba(2, 8, 23, .38), inset 0 1px 0 rgba(255, 255, 255, .05);
}

:is(
    .st-key-home_preview,
    .st-key-home_stats_band,
    .st-key-home_step_1,
    .st-key-home_step_2,
    .st-key-home_step_3,
    .st-key-home_step_4,
    [class*="st-key-home_feature_"],
    [class*="st-key-home_mode_"],
    [class*="st-key-home_prof_"],
    .st-key-home_voice_card,
    .st-key-home_eval_card,
    [class*="st-key-home_why_"],
    .st-key-home_process_card,
    .st-key-dashboard_action_profile,
    .st-key-dashboard_action_setup,
    .st-key-dashboard_action_practice,
    .st-key-dashboard_action_results,
    .st-key-dashboard_history_banner,
    .st-key-login_form_card,
    .st-key-signup_form_card,
    .st-key-candidate_intro,
    .st-key-candidate_registration,
    .st-key-interview_setup_intro,
    .st-key-interview_setup_form_card,
    .st-key-practice_question_card,
    .st-key-practice_feedback_card,
    .st-key-results_summary,
    .st-key-overall_ai_analysis,
    .st-key-legal_card,
    .st-key-data_rights_demo_ui,
    .st-key-support_demo_contact_card,
    [class*="st-key-cookie_cat_"],
    [class*="st-key-hub_link_"],
    [class*="st-key-submitted_answer_card_"],
    [class*="st-key-evaluation_card_"],
    [class*="st-key-history_session_"],
    [class*="st-key-saved_interview_card_"],
    [class*="st-key-history_saved_interview_card_"],
    [class*="st-key-dashboard_saved_interview_card_"]
) {
    box-sizing: border-box;
    border: 1px solid rgba(71, 101, 145, .44);
    border-radius: 20px;
    background: linear-gradient(145deg, rgba(15, 24, 44, .96), rgba(18, 32, 58, .96));
    box-shadow: 0 14px 34px rgba(2, 8, 23, .26), inset 0 1px 0 rgba(255, 255, 255, .04);
}

:is(
    .st-key-home_step_1,
    .st-key-home_step_2,
    .st-key-home_step_3,
    .st-key-home_step_4,
    [class*="st-key-home_feature_"],
    [class*="st-key-home_mode_"],
    [class*="st-key-home_prof_"],
    [class*="st-key-home_why_"],
    .st-key-dashboard_action_profile,
    .st-key-dashboard_action_setup,
    .st-key-dashboard_action_practice,
    .st-key-dashboard_action_results,
    .st-key-legal_card,
    .st-key-data_rights_demo_ui,
    .st-key-support_demo_contact_card,
    [class*="st-key-cookie_cat_"],
    [class*="st-key-hub_link_"]
) {
    padding: 1.3rem;
}

.st-key-login_form_card,
.st-key-signup_form_card,
.st-key-candidate_registration,
.st-key-interview_setup_form_card {
    padding: clamp(1.15rem, 2.2vw, 1.85rem);
}

/* Interview Workspace Focus Cards — Compact Single-Viewport Layout (Strictly Scoped) */
[data-testid="stAppViewContainer"]:has(.st-key-interview_session_workspace) header[data-testid="stHeader"] {
    height: 0 !important;
    min-height: 0 !important;
}

[data-testid="stAppViewContainer"]:has(.st-key-interview_session_workspace) main .block-container {
    max-width: 1220px !important;
    padding-top: 0.7rem !important;
    padding-bottom: 0.9rem !important;
}

.st-key-interview_session_workspace > div,
.st-key-interview_session_workspace [data-testid="stVerticalBlock"] {
    gap: 0.52rem !important;
}

.st-key-interview_session_workspace [data-testid="stElementContainer"] {
    margin-bottom: 0 !important;
}

.st-key-interview_session_workspace [data-testid="stMarkdownContainer"],
.st-key-interview_session_workspace [data-testid="stMarkdownContainer"] p {
    margin-bottom: 0 !important;
}

.st-key-interview_session_workspace [data-testid="stHorizontalBlock"] {
    width: 100% !important;
    max-width: 100% !important;
    box-sizing: border-box !important;
}

@media (min-width: 761px) {
    .st-key-interview_session_workspace [data-testid="stColumn"] {
        min-width: 0 !important;
        box-sizing: border-box !important;
    }
}

.st-key-interview_session_workspace [data-testid="stProgress"] {
    margin: 0 !important;
}

.st-key-interview_session_workspace [data-testid="stProgressBar"] > div > div {
    height: 5px !important;
}

.skillora-iv-header-meta {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.48rem 0.65rem;
    padding: 0.1rem 0;
}

.skillora-iv-live-chip {
    display: inline-flex;
    align-items: center;
    padding: 0.18rem 0.56rem;
    border-radius: 999px;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    color: #93C5FD;
    background: rgba(37, 99, 235, 0.2);
    border: 1px solid rgba(96, 165, 250, 0.42);
}

.skillora-iv-role-title {
    font-size: 1.06rem;
    font-weight: 700;
    color: #F8FAFC;
    letter-spacing: -0.015em;
}

.skillora-iv-submeta {
    font-size: 0.82rem;
    color: #94A3B8;
}

.st-key-interview_session_workspace [class*="st-key-exit_interview"] button,
.st-key-interview_session_workspace [class*="st-key-finish_interview_early_"] button {
    height: 36px !important;
    min-height: 36px !important;
    padding: 0.25rem 0.75rem !important;
    font-size: 0.84rem !important;
    border-radius: 10px !important;
    white-space: nowrap !important;
}

[class*="st-key-interview_question_card_"] {
    box-sizing: border-box !important;
    width: 100% !important;
    padding: 1rem 1.15rem !important;
    border: 1px solid rgba(96, 165, 250, .4) !important;
    border-radius: 18px !important;
    background:
        radial-gradient(ellipse at 95% 0%, rgba(56, 189, 248, .13), transparent 20rem),
        linear-gradient(145deg, rgba(15, 24, 44, .98), rgba(19, 36, 66, .96)) !important;
    box-shadow: 0 14px 32px rgba(2, 8, 23, .3) !important;
}

.skillora-iv-qmeta-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.5rem;
    margin-bottom: 0.35rem;
}

.skillora-iv-qnum-pill {
    display: inline-flex;
    align-items: center;
    padding: 0.16rem 0.55rem;
    border-radius: 999px;
    font-size: 0.71rem;
    font-weight: 700;
    letter-spacing: 0.05em;
    color: #DBEAFE;
    background: rgba(59, 130, 246, 0.24);
    border: 1px solid rgba(96, 165, 250, 0.45);
}

.skillora-iv-qtime-chip {
    font-size: 0.78rem;
    font-weight: 500;
    color: #93C5FD;
}

.skillora-iv-question-text {
    font-size: clamp(1.04rem, 1.45vw, 1.24rem);
    line-height: 1.42;
    font-weight: 600;
    color: #F8FAFC;
    margin: 0.15rem 0 0.4rem;
}

[class*="st-key-interview_question_card_"] [class*="st-key-read_question_"] button,
[class*="st-key-interview_question_card_"] [class*="st-key-stop_question_audio_"] button {
    height: 34px !important;
    min-height: 34px !important;
    padding: 0.2rem 0.75rem !important;
    font-size: 0.82rem !important;
    border-radius: 10px !important;
}

[class*="st-key-interview_answer_panel_"] {
    box-sizing: border-box !important;
    width: 100% !important;
    padding: 0.95rem 1.15rem !important;
    border: 1px solid rgba(71, 101, 145, .46) !important;
    border-radius: 18px !important;
    background: linear-gradient(155deg, rgba(13, 21, 39, .96), rgba(17, 30, 54, .96)) !important;
    box-shadow: 0 12px 28px rgba(2, 8, 23, .26) !important;
}

.skillora-iv-answer-head {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 0.25rem 0.75rem;
    padding: 0 0 0.2rem 0;
    margin: 0;
    line-height: 1.35;
}

.skillora-iv-answer-label {
    font-size: 0.94rem;
    font-weight: 650;
    color: #F1F5F9;
    line-height: 1.35;
}

.skillora-iv-answer-hint {
    font-size: 0.8rem;
    color: #94A3B8;
    line-height: 1.35;
}

[class*="st-key-question_timer_card_"] {
    box-sizing: border-box !important;
    width: 100% !important;
    max-width: 100% !important;
    margin: 0 !important;
    gap: 0.28rem !important;
    padding: 0.55rem 0.85rem !important;
    border: 1px solid rgba(96, 165, 250, .58) !important;
    border-radius: 14px !important;
    background: linear-gradient(135deg, rgba(37, 99, 235, .24), #111A30 78%) !important;
    box-shadow: 0 8px 20px rgba(37, 99, 235, .16) !important;
    text-align: right;
}

.skillora-timer-eyebrow {
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: #93C5FD;
    line-height: 1.2;
}

.skillora-timer-readout {
    font-size: 1.44rem;
    font-weight: 800;
    font-variant-numeric: tabular-nums;
    letter-spacing: 0.02em;
    color: #F8FAFC;
    line-height: 1.2;
    margin-top: 0.14rem;
}

.skillora-timer-readout.is-urgent {
    color: #FDBA74;
}

.skillora-timer-note {
    font-size: 0.74rem;
    color: #CBD5E1;
    line-height: 1.25;
    margin-top: 0.14rem;
}

/* Images */
.st-key-home_preview img,
.st-key-dashboard_hero img,
.st-key-home_process_card img,
.st-key-home_voice_card img,
.st-key-home_prof_visual img {
    border: 1px solid rgba(147, 197, 253, .28);
    border-radius: 16px;
    object-fit: cover;
}

.st-key-home_preview img {
    max-height: 310px;
}

.st-key-dashboard_hero img {
    max-height: 320px;
}

.st-key-home_process_card img,
.st-key-home_voice_card img,
.st-key-home_prof_visual img {
    max-height: 280px;
}

/* Footer */
.st-key-skillora_footer {
    width: min(calc(100vw - 2rem), 1340px);
    box-sizing: border-box;
    margin: 4.5rem auto 1.25rem;
    padding: clamp(1.35rem, 2.6vw, 2.2rem);
    border: 1px solid rgba(96, 165, 250, .28);
    border-radius: 24px;
    background:
        radial-gradient(ellipse at 8% 0%, rgba(59, 130, 246, .14), transparent 24rem),
        radial-gradient(ellipse at 94% 96%, rgba(139, 92, 246, .08), transparent 22rem),
        linear-gradient(145deg, #0C1427, #111F38);
    box-shadow: 0 24px 54px rgba(2, 8, 23, .32);
}

.st-key-skillora_footer p {
    margin-bottom: .35rem;
}

.st-key-skillora_footer a {
    color: #93C5FD !important;
}

.st-key-skillora_footer .skillora-social-link {
    display: inline-block;
    color: #C7D7EE !important;
    font-weight: 600;
    text-decoration: none !important;
    transition: color 160ms ease, transform 160ms ease;
}

.st-key-skillora_footer .skillora-social-link:hover {
    color: #FFFFFF !important;
    transform: translateX(3px);
}

.st-key-skillora_footer [data-testid="stCaptionContainer"] {
    color: #9FB1CA;
}

/* Floating Support Chatbot */
.st-key-skillora_chatbot {
    position: fixed !important;
    right: 1.25rem;
    bottom: 1.1rem;
    z-index: 1200;
    width: min(24rem, calc(100vw - 2rem));
    display: flex;
    flex-direction: column;
    align-items: flex-end;
}

.st-key-skillora_chat_panel {
    width: 100%;
    max-height: min(68vh, 36rem);
    overflow-y: auto;
    background: linear-gradient(145deg, #0F1A30, #152544);
    border: 1px solid rgba(96, 165, 250, .42);
    border-radius: 20px;
    box-shadow: 0 20px 52px rgba(0, 0, 0, .48);
}

.st-key-skillora_chatbot button {
    box-shadow: 0 10px 26px rgba(37, 99, 235, .32);
}

.st-key-skillora_support_chat_toggle {
    width: fit-content;
    align-self: flex-end;
}

.st-key-skillora_support_chat_toggle button {
    width: 3.45rem;
    height: 3.45rem;
    min-height: 3.45rem;
    padding: 0 !important;
    border-radius: 50% !important;
    justify-content: center;
}

.st-key-skillora_support_chat_toggle button p {
    position: absolute;
    width: 1px;
    height: 1px;
    padding: 0;
    margin: -1px;
    overflow: hidden;
    clip: rect(0, 0, 0, 0);
    white-space: nowrap;
    border: 0;
}

.st-key-skillora_support_chat_toggle button [data-testid="stIconMaterial"] {
    font-size: 1.5rem !important;
}

/* Lightweight Animations (Respecting Reduced Motion) */
@keyframes skillora-rise-in {
    from { opacity: 0; transform: translateY(14px); }
    to { opacity: 1; transform: translateY(0); }
}

@keyframes skillora-float {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-5px); }
}

@media (prefers-reduced-motion: no-preference) {
    .st-key-home_hero,
    .st-key-home_preview,
    .st-key-home_stats_band,
    .st-key-home_step_1,
    .st-key-home_step_2,
    .st-key-home_step_3,
    .st-key-home_step_4,
    [class*="st-key-home_feature_"],
    [class*="st-key-home_mode_"],
    [class*="st-key-home_prof_"],
    .st-key-home_voice_card,
    .st-key-home_eval_card,
    [class*="st-key-home_why_"],
    .st-key-home_process_card,
    .st-key-home_cta,
    .st-key-dashboard_hero,
    .st-key-dashboard_action_profile,
    .st-key-dashboard_action_setup,
    .st-key-dashboard_action_practice,
    .st-key-dashboard_action_results,
    .st-key-login_intro,
    .st-key-login_form_card,
    .st-key-signup_intro,
    .st-key-signup_form_card,
    .st-key-candidate_intro,
    .st-key-interview_setup_intro,
    [class*="st-key-interview_question_card_"],
    .st-key-practice_question_card,
    .st-key-results_summary,
    [class*="st-key-history_session_"],
    .st-key-legal_card {
        animation: skillora-rise-in 480ms cubic-bezier(.2, .75, .25, 1) both;
        transition: transform 200ms ease, box-shadow 200ms ease, border-color 200ms ease;
    }

    .st-key-home_preview {
        animation: skillora-rise-in 520ms cubic-bezier(.2, .75, .25, 1) both,
                   skillora-float 6.5s ease-in-out 600ms infinite;
    }

    :is(
        .st-key-home_step_1,
        .st-key-home_step_2,
        .st-key-home_step_3,
        .st-key-home_step_4,
        [class*="st-key-home_feature_"],
        [class*="st-key-home_mode_"],
        [class*="st-key-home_prof_"],
        [class*="st-key-home_why_"],
        .st-key-dashboard_action_profile,
        .st-key-dashboard_action_setup,
        .st-key-dashboard_action_practice,
        .st-key-dashboard_action_results,
        [class*="st-key-history_session_"],
        [class*="st-key-saved_interview_card_"],
        [class*="st-key-history_saved_interview_card_"],
        [class*="st-key-dashboard_saved_interview_card_"]
    ):hover {
        transform: translateY(-4px);
        border-color: rgba(96, 165, 250, .62);
        box-shadow: 0 20px 42px rgba(18, 39, 82, .38);
    }

    .st-key-home_preview img,
    .st-key-dashboard_hero img,
    .st-key-home_process_card img,
    .st-key-home_voice_card img,
    .st-key-home_prof_visual img {
        transition: transform 280ms ease;
    }

    .st-key-home_preview:hover img,
    .st-key-home_process_card:hover img,
    .st-key-home_voice_card:hover img,
    .st-key-home_prof_visual:hover img {
        transform: scale(1.02);
    }

    .st-key-skillora_brand img {
        transition: transform 180ms ease, filter 180ms ease;
    }

    .st-key-skillora_brand:hover img {
        transform: rotate(-5deg) scale(1.06);
        filter: drop-shadow(0 4px 10px rgba(56, 189, 248, .48));
    }

    @keyframes skilloraSlideUp {
        from {
            opacity: 0;
            transform: translateY(12px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }

    .st-key-auth_hero_card,
    .st-key-dashboard_hero,
    .st-key-profile_hero,
    .st-key-setup_hero,
    .st-key-history_hero,
    .st-key-results_hero,
    .st-key-practice_question_card,
    [class*="st-key-interview_question_card_"],
    .skillora-kpi-card {
        animation: skilloraSlideUp 360ms cubic-bezier(0.22, 1, 0.36, 1) both;
    }

    button,
    a {
        transition: transform 170ms ease, box-shadow 170ms ease, background-color 170ms ease;
    }

    button:hover,
    a:hover {
        transform: translateY(-1px);
    }
}

/* Responsive Breakpoints */
@media (max-width: 960px) {
    .st-key-skillora_nav {
        position: relative;
        top: 0;
        left: 0;
        right: 0;
        width: 100%;
        max-width: 100%;
        margin: 0 0 1rem !important;
        padding: 0.65rem 3.5rem 0.65rem 0.9rem;
        border-radius: 0 !important;
    }

    .skillora-nav-spacer {
        display: none;
    }
}

@media (max-width: 760px) {
    main .block-container {
        padding-left: .9rem;
        padding-right: .9rem;
    }

    [class*="st-key-question_timer_card_"] {
        text-align: left;
    }

    .st-key-skillora_nav {
        padding: 0.55rem 3.1rem 0.55rem 0.75rem;
    }

    .st-key-home_hero,
    .st-key-home_cta,
    .st-key-dashboard_hero,
    .st-key-profile_hero,
    .st-key-setup_hero,
    .st-key-history_hero,
    .st-key-results_hero,
    .st-key-login_intro,
    .st-key-signup_intro {
        padding: 1.1rem;
        border-radius: 18px;
    }

    .st-key-home_preview img,
    .st-key-dashboard_hero img,
    .st-key-home_process_card img,
    .st-key-home_voice_card img,
    .st-key-home_prof_visual img {
        max-height: 220px;
        border-radius: 14px;
    }

    .st-key-skillora_footer {
        width: calc(100vw - 1rem);
        margin-top: 2.5rem;
        padding: 1.15rem;
        border-radius: 18px;
    }
}

@media (max-width: 640px) {
    .st-key-skillora_chatbot {
        right: .65rem;
        bottom: .65rem;
        width: calc(100vw - 1.3rem);
    }
}

@media (prefers-reduced-motion: reduce) {
    html {
        scroll-behavior: auto;
    }

    *,
    *::before,
    *::after {
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
    }
}
</style>
"""
