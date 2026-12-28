import streamlit as st
import pandas as pd
from datetime import datetime
from urllib.parse import urlparse

from database.operations import (
    get_applications,
    add_application,
    edit_application,
    delete_application,
    get_skills,
    get_job_skills,
    save_job_skills
)

# ==============================
# SINGLE USER
# ==============================

student_id = st.session_state["student_id"]


# ==============================
# APPLICATION STATUSES
# ==============================

statuses = [
    "Interested",
    "Applied",
    "Assessment",
    "Shortlisted",
    "Interview Scheduled",
    "Selected",
    "Rejected"
]


# ==============================
# SUCCESS MESSAGE
# ==============================

if "success_message" in st.session_state:
    st.success(
        st.session_state.pop("success_message")
    )


def show_success(message):
    st.session_state["success_message"] = message
    st.rerun()


# ==============================
# APPLICATION FORM
# ==============================

def application_form(existing=None):

    editing = existing is not None
    data = existing or {}

    if editing:
        form_key = f"edit_{data['application_id']}"
    else:
        form_key = "add_application"

    saved_interview = data.get("interview_date")

    with st.form(form_key):

        col1, col2 = st.columns(2)

        with col1:

            company_name = st.text_input(
                "Company Name *",
                value=data.get("company_name") or "",
                max_chars=150
            )

            job_role = st.text_input(
                "Job Role *",
                value=data.get("job_role") or "",
                max_chars=150
            )

            application_date = st.date_input(
                "Application Date",
                value=data.get("application_date")
            )

            application_deadline = st.date_input(
                "Application Deadline",
                value=data.get("application_deadline")
            )

            package = st.text_input(
                "Package / Stipend",
                value=data.get("package_or_stipend") or "",
                placeholder="Example: 6 LPA",
                max_chars=100
            )

        with col2:

            status = st.selectbox(
                "Application Status",
                statuses,
                index=statuses.index(
                    data.get("status", "Interested")
                )
            )

            application_link = st.text_input(
                "Application Link",
                value=data.get("application_link") or "",
                placeholder="https://example.com",
                max_chars=1000
            )

            interview_date = st.date_input(
                "Interview Date",
                value=(
                    saved_interview.date()
                    if saved_interview else None
                )
            )

            interview_time = st.time_input(
                "Interview Time",
                value=(
                    saved_interview.time()
                    if saved_interview else None
                )
            )

        job_description = st.text_area(
            "Job Description",
            value=data.get("job_description") or "",
            height=120
        )

        notes = st.text_area(
            "Additional Notes",
            value=data.get("notes") or "",
            height=100
        )

        submitted = st.form_submit_button(
            "Save Changes" if editing
            else "Save Application",
            type="primary"
        )

        if submitted:

            company_name = company_name.strip()
            job_role = job_role.strip()
            application_link = application_link.strip()

            # INPUT VALIDATION

            if not company_name or not job_role:
                st.warning(
                    "Company name and job role are required."
                )
                return

            if status != "Interested" and not application_date:
                st.warning(
                    "Enter the application date."
                )
                return

            if (
                application_date
                and application_deadline
                and application_date > application_deadline
            ):
                st.warning(
                    "Application date cannot be after "
                    "the application deadline."
                )
                return

            # VALIDATE APPLICATION LINK

            if application_link:

                try:
                    parsed = urlparse(application_link)

                    if (
                        parsed.scheme not in ("http", "https")
                        or not parsed.hostname
                        or any(
                            c.isspace()
                            for c in application_link
                        )
                    ):
                        raise ValueError

                except ValueError:
                    st.warning(
                        "Enter a valid application URL."
                    )
                    return

            # VALIDATE INTERVIEW DETAILS

            if (
                interview_date is None
            ) != (
                interview_time is None
            ):
                st.warning(
                    "Enter both interview date and time."
                )
                return

            if (
                status == "Interview Scheduled"
                and interview_date is None
            ):
                st.warning(
                    "Enter the interview date and time."
                )
                return

            if (
                interview_date
                and application_date
                and interview_date < application_date
            ):
                st.warning(
                    "Interview date cannot be before "
                    "the application date."
                )
                return

            if interview_date is not None:

                interview_datetime = datetime.combine(
                    interview_date,
                    interview_time
                )

            else:
                interview_datetime = None

            # PREPARE APPLICATION DETAILS

            details = {
                "student_id": student_id,
                "company_name": company_name,
                "job_role": job_role,
                "job_description": (
                    job_description.strip() or None
                ),
                "application_date": application_date,
                "application_deadline": application_deadline,
                "application_link": application_link or None,
                "package_or_stipend": package.strip() or None,
                "status": status,
                "interview_date": interview_datetime,
                "notes": notes.strip() or None
            }

            # EDIT EXISTING APPLICATION

            if editing:

                result = edit_application(
                    application_id=data["application_id"],
                    **details
                )

                if result == 1:
                    show_success(
                        "Application updated successfully!"
                    )

                elif result == 0:
                    st.info("No changes were made.")

            # ADD NEW APPLICATION

            else:

                success = add_application(**details)

                if success:
                    show_success(
                        "Application added successfully!"
                    )


# ==============================
# JOB APPLICATIONS PAGE
# ==============================

st.header("💼 Job Applications")


# ==============================
# ADD APPLICATION
# ==============================

with st.expander("➕ Add New Application"):

    application_form()


# ==============================
# FETCH APPLICATIONS
# ==============================

applications = get_applications(student_id)


if applications is None:

    st.warning("Unable to load applications.")


elif not applications:

    st.info(
        "No applications found. Add your first application."
    )


else:

    df = pd.DataFrame(applications)

    application_options = {
        app["application_id"]:
        f'{app["company_name"]} - {app["job_role"]} '
        f'(ID: {app["application_id"]})'
        for app in applications
    }


    # ==============================
    # EDIT APPLICATION
    # ==============================

    with st.expander("✏️ Edit Application"):

        selected_id = st.selectbox(
            "Select Application to Edit",
            options=list(application_options.keys()),
            format_func=lambda x: application_options[x],
            index=None,
            placeholder="Choose an application",
            key="edit_select"
        )

        if selected_id is not None:

            selected_app = next(
                app for app in applications
                if app["application_id"] == selected_id
            )

            application_form(selected_app)


    # ==============================
    # MANAGE REQUIRED SKILLS
    # ==============================

    with st.expander("🎯 Manage Required Skills"):

        skill_application_id = st.selectbox(
            "Select Application",
            options=list(application_options.keys()),
            format_func=lambda x: application_options[x],
            index=None,
            placeholder="Choose an application",
            key="skill_application"
        )

        if skill_application_id is not None:

            all_skills = get_skills()

            current_skills = get_job_skills(
                skill_application_id,
                student_id
            )

            if (
                all_skills is not None
                and current_skills is not None
            ):

                skill_options = {
                    skill["skill_id"]: skill["skill_name"]
                    for skill in all_skills
                }

                existing_ids = [
                    skill["skill_id"]
                    for skill in current_skills
                ]

                selected_skills = st.multiselect(
                    "Required Technical Skills",
                    options=list(skill_options.keys()),
                    default=existing_ids,
                    format_func=lambda x: skill_options[x],
                    key=f"skills_{skill_application_id}",
                    placeholder="Select required skills"
                )

                st.info(
                    f"Total Required Skills: "
                    f"{len(selected_skills)}"
                )

                confirm_clear = True

                if not selected_skills and existing_ids:

                    st.warning(
                        "All existing skill mappings "
                        "will be removed."
                    )

                    confirm_clear = st.checkbox(
                        "Confirm removal of all required skills",
                        key=f"clear_{skill_application_id}"
                    )

                if st.button(
                    "Save Required Skills",
                    type="primary",
                    disabled=not confirm_clear
                ):

                    success = save_job_skills(
                        skill_application_id,
                        student_id,
                        selected_skills
                    )

                    if success:
                        show_success(
                            "Required skills saved successfully!"
                        )


    # ==============================
    # DELETE APPLICATION
    # ==============================

    with st.expander("🗑️ Delete Application"):

        delete_id = st.selectbox(
            "Select Application to Delete",
            options=list(application_options.keys()),
            format_func=lambda x: application_options[x],
            index=None,
            placeholder="Choose an application",
            key="delete_select"
        )

        if delete_id is not None:

            st.warning(
                "This permanently deletes the application "
                "and its required skill links."
            )

            confirm = st.checkbox(
                f"Confirm deletion of "
                f"{application_options[delete_id]}",
                key=f"confirm_{delete_id}"
            )

            if st.button(
                "Delete Application",
                disabled=not confirm
            ):

                result = delete_application(
                    delete_id,
                    student_id
                )

                if result == 1:
                    show_success(
                        "Application deleted successfully!"
                    )

                elif result == 0:
                    st.warning("Application not found.")


    # ==============================
    # SEARCH AND FILTER
    # ==============================

    st.divider()

    st.subheader("🔍 Search and Filter")

    col1, col2 = st.columns(2)

    with col1:

        search = st.text_input(
            "Search Applications",
            placeholder="Company name or job role"
        )

    with col2:

        status_filter = st.selectbox(
            "Filter by Status",
            ["All"] + statuses
        )

    filtered_df = df.copy()


    # SEARCH BY COMPANY OR JOB ROLE

    if search.strip():

        search = search.strip()

        filtered_df = filtered_df[
            filtered_df["company_name"].str.contains(
                search,
                case=False,
                na=False,
                regex=False
            )
            |
            filtered_df["job_role"].str.contains(
                search,
                case=False,
                na=False,
                regex=False
            )
        ]


    # FILTER BY STATUS

    if status_filter != "All":

        filtered_df = filtered_df[
            filtered_df["status"] == status_filter
        ]


    # ==============================
    # APPLICATION METRICS
    # ==============================

    col1, col2 = st.columns(2)

    col1.metric(
        "Total Applications",
        len(df)
    )

    col2.metric(
        "Matching Applications",
        len(filtered_df)
    )


    # ==============================
    # DISPLAY APPLICATION RECORDS
    # ==============================

    st.subheader("📋 Application Records")

    if filtered_df.empty:

        st.info("No matching applications found.")

    else:

        st.dataframe(
            filtered_df,
            width="stretch",
            hide_index=True,

            column_config={
                "application_id": "ID",

                "company_name": "Company",

                "job_role": "Job Role",

                "job_description": "Description",

                "application_date": "Applied On",

                "application_deadline": "Deadline",

                "application_link": st.column_config.LinkColumn(
                    "Application Link",
                    display_text="Open Link"
                ),

                "package_or_stipend": "Package / Stipend",

                "status": "Status",

                "interview_date": "Interview",

                "notes": "Notes"
            }
        )