import streamlit as st
from datetime import datetime

from database.operations import (
    get_student_profile,
    get_student_skills,
    get_target_roles,
    get_skills,
    update_student_profile,
    update_student_skills,
    update_target_roles
)


# ==============================
# STUDENT ID
# ==============================

student_id = st.session_state["student_id"]


# ==============================
# PAGE HEADER
# ==============================

st.title("👤 My Profile")

st.caption(
    "Manage your academic details, technical skills "
    "and career preferences."
)

st.divider()


# ==============================
# SUCCESS MESSAGE
# ==============================

if "profile_success" in st.session_state:
    st.success(
        st.session_state.pop("profile_success")
    )


def show_success(message):
    st.session_state["profile_success"] = message
    st.rerun()


# ==============================
# FETCH STUDENT DATA
# ==============================

profile = get_student_profile(student_id)

student_skills = get_student_skills(student_id)

target_roles = get_target_roles(student_id)

all_skills = get_skills()


# ==============================
# PROFILE INFORMATION
# ==============================

if profile is None:

    st.error("Student profile could not be loaded.")
    st.stop()


st.subheader(f"Welcome, {profile['name']}! 👋")

st.write(
    f"🎓 {profile['degree']} - "
    f"{profile['specialization']}"
)

st.caption(
    f"Graduating in {profile['graduation_year']}"
)


# ==============================
# PROFILE METRICS
# ==============================

col1, col2, col3 = st.columns(3)

with col1:

    st.metric(
        "🎓 CGPA",
        (
            f"{float(profile['cgpa']):.2f}"
            if profile["cgpa"] is not None
            else "Not entered"
        ),
        border=True
    )

with col2:

    st.metric(
        "💻 Technical Skills",
        len(student_skills)
        if student_skills is not None
        else "Unavailable",
        border=True
    )

with col3:

    st.metric(
        "🎯 Target Roles",
        len(target_roles)
        if target_roles is not None
        else "Unavailable",
        border=True
    )


st.divider()


# ==============================
# PROFILE TABS
# ==============================

tab1, tab2, tab3 = st.tabs(
    [
        "👤 Personal Details",
        "💻 Technical Skills",
        "🎯 Target Job Roles"
    ]
)


# ==============================
# TAB 1 - PERSONAL DETAILS
# ==============================

with tab1:

    st.subheader("Personal Information")

    with st.form("profile_form"):

        col1, col2 = st.columns(2)

        with col1:

            name = st.text_input(
                "Full Name",
                value=profile["name"],
                max_chars=100
            )

            degree = st.text_input(
                "Degree",
                value=profile["degree"],
                max_chars=50
            )

            specialization = st.text_input(
                "Specialization",
                value=profile["specialization"],
                max_chars=100
            )

        with col2:

            graduation_year = st.number_input(
                "Graduation Year",
                min_value=2000,
                max_value=max(
                    datetime.now().year + 20,
                    int(profile["graduation_year"])
                ),
                value=int(profile["graduation_year"]),
                step=1
            )

            cgpa = st.number_input(
                "CGPA",
                min_value=0.0,
                max_value=10.0,
                value=(
                    float(profile["cgpa"])
                    if profile["cgpa"] is not None
                    else None
                ),
                step=0.01,
                format="%.2f"
            )

        save_profile = st.form_submit_button(
            "💾 Save Profile",
            type="primary"
        )

        if save_profile:

            if (
                not name.strip()
                or not degree.strip()
                or not specialization.strip()
            ):

                st.warning(
                    "Please fill all required fields."
                )

            elif cgpa is None:

                st.warning("Please enter your CGPA.")

            else:

                success = update_student_profile(
                    student_id,
                    name,
                    degree,
                    specialization,
                    graduation_year,
                    cgpa
                )

                if success:

                    show_success(
                        "Profile updated successfully!"
                    )


# ==============================
# TAB 2 - TECHNICAL SKILLS
# ==============================

with tab2:

    st.subheader("Technical Skills")

    st.caption(
        "Select the technologies and skills you know."
    )

    if student_skills is None or all_skills is None:

        st.warning("Skills could not be loaded.")

    else:

        skill_options = {
            skill["skill_id"]: skill["skill_name"]
            for skill in all_skills
        }

        current_skill_ids = [
            skill["skill_id"]
            for skill in student_skills
        ]

        st.write("**Your Current Skills**")

        if student_skills:

            skill_names = [
                skill["skill_name"]
                for skill in student_skills
            ]

            st.write(" • ".join(skill_names))

        else:

            st.info("No skills added yet.")

        st.write("")

        selected_skills = st.multiselect(
            "Select Technical Skills",
            options=list(skill_options.keys()),
            default=current_skill_ids,
            format_func=lambda x: skill_options[x],
            key="profile_skills"
        )

        st.info(
            f"Selected Skills: {len(selected_skills)}"
        )

        confirm_clear_skills = True

        if not selected_skills and current_skill_ids:

            st.warning(
                "Saving will remove all your current skills."
            )

            confirm_clear_skills = st.checkbox(
                "Confirm removal of all skills"
            )

        if st.button(
            "💾 Save Skills",
            type="primary",
            disabled=not confirm_clear_skills
        ):

            success = update_student_skills(
                student_id,
                selected_skills
            )

            if success:

                show_success(
                    "Technical skills updated successfully!"
                )


# ==============================
# TAB 3 - TARGET JOB ROLES
# ==============================

with tab3:

    st.subheader("Career Preferences")

    st.caption(
        "Choose the job roles you want to prepare for."
    )

    if target_roles is None:

        st.warning("Target roles could not be loaded.")

    else:

        available_roles = [
            "AI Engineer",
            "Machine Learning Engineer",
            "Generative AI Engineer",
            "Python Developer",
            "Data Analyst",
            "Data Scientist",
            "Software Developer",
            "Backend Developer",
            "Full Stack Developer",
            "Cloud Engineer",
            "Data Engineer",
            "Business Analyst",
            "NLP Engineer",
            "Computer Vision Engineer",
            "MLOps Engineer"
        ]

        current_roles = [
            role["role_name"]
            for role in target_roles
        ]

        role_options = sorted(
            set(available_roles + current_roles)
        )

        st.write("**Your Current Target Roles**")

        if current_roles:

            for role in current_roles:
                st.write(f"🎯 {role}")

        else:

            st.info("No target roles selected.")

        st.write("")

        selected_roles = st.multiselect(
            "Select Target Job Roles",
            options=role_options,
            default=current_roles,
            key="profile_roles"
        )

        custom_role = st.text_input(
            "Add a Custom Job Role",
            placeholder="Example: AI Research Intern",
            max_chars=150
        )

        final_roles = selected_roles.copy()

        if custom_role.strip():

            existing_names = {
                role.casefold()
                for role in final_roles
            }

            if custom_role.strip().casefold() not in existing_names:
                final_roles.append(custom_role.strip())

        st.info(
            f"Selected Roles: {len(final_roles)}"
        )

        confirm_clear_roles = True

        if not final_roles and current_roles:

            st.warning(
                "Saving will remove all your target roles."
            )

            confirm_clear_roles = st.checkbox(
                "Confirm removal of all target roles"
            )

        if st.button(
            "💾 Save Target Roles",
            type="primary",
            disabled=not confirm_clear_roles
        ):

            success = update_target_roles(
                student_id,
                final_roles
            )

            if success:

                show_success(
                    "Target job roles updated successfully!"
                )