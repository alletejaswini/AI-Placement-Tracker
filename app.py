import streamlit as st

from views.auth import show_auth_page

st.set_page_config(
    page_title="AI Placement Tracker",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

if "student_id" not in st.session_state:
    show_auth_page()
    st.stop()

navigation = st.navigation(
    {
        "Overview": [
            st.Page(
                "views/dashboard.py",
                title="Dashboard",
                icon="🏠",
                default=True
            ),
            st.Page(
                "views/profile.py",
                title="My Profile",
                icon="👤"
            )
        ],
        "Applications": [
            st.Page(
                "views/applications.py",
                title="Job Applications",
                icon="💼"
            ),
            st.Page(
                "views/skill_gap.py",
                title="AI Skill Gap Analyzer",
                icon="🎯"
            )
        ],
        "Preparation": [
            st.Page(
                "views/interview.py",
                title="AI Interview Preparation",
                icon="🎤"
            ),
            st.Page(
                "views/preparation.py",
                title="Preparation Tracker",
                icon="📚"
            ),
            st.Page(
                "views/planner.py",
                title="AI Study Planner",
                icon="🧠"
            )
        ],
        "Insights": [
            st.Page(
                "views/calendar_view.py",
                title="Placement Calendar",
                icon="📅"
            ),
            st.Page(
                "views/analytics.py",
                title="Reports and Analytics",
                icon="📊"
            )
        ]
    }
)

with st.sidebar:
    st.divider()
    st.subheader("🎓 Placement Tracker")
    st.caption(f"Logged in as: {st.session_state.get('student_name', 'Student')}")
    if st.button("Logout", use_container_width=True):
        st.session_state.clear()
        st.rerun()
    st.caption("Version 1.0")

navigation.run()