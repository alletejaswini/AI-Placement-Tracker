import streamlit as st

from database.auth_operations import login_student, register_student


def show_auth_page():
    st.title("🎓 AI Placement Tracker")
    st.caption("Sign in or create an account to manage your personal placement preparation.")

    tab_login, tab_signup = st.tabs(["Login", "Sign Up"])

    with tab_login:
        st.subheader("Welcome Back")
        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login", use_container_width=True)

        if submitted:
            if not email.strip() or not password:
                st.error("Please enter both email and password.")
            else:
                student, message = login_student(email.strip().lower(), password)
                if student:
                    st.session_state["student_id"] = student["student_id"]
                    st.session_state["student_name"] = student["name"]
                    st.session_state["student_email"] = student["email"]
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)

    with tab_signup:
        st.subheader("Create Your Account")
        with st.form("signup_form"):
            name = st.text_input("Full Name")
            email = st.text_input("Email Address")
            password = st.text_input("Password", type="password")
            degree = st.text_input("Degree", value="B.Tech")
            specialization = st.text_input("Specialization", value="CSE (AI & ML)")
            col1, col2 = st.columns(2)
            with col1:
                graduation_year = st.number_input(
                    "Graduation Year",
                    min_value=2024,
                    max_value=2035,
                    value=2028,
                    step=1
                )
            with col2:
                cgpa = st.number_input(
                    "CGPA",
                    min_value=0.0,
                    max_value=10.0,
                    value=8.0,
                    step=0.01
                )
            submitted = st.form_submit_button("Create Account", use_container_width=True)

        if submitted:
            if not name.strip() or not email.strip() or not password:
                st.error("Please fill in name, email, and password.")
            elif len(password) < 6:
                st.error("Password must be at least 6 characters long.")
            else:
                success, message = register_student(
                    name.strip(),
                    email.strip().lower(),
                    password,
                    degree.strip(),
                    specialization.strip(),
                    int(graduation_year),
                    float(cgpa)
                )
                if success:
                    st.success(message)
                else:
                    st.error(message)