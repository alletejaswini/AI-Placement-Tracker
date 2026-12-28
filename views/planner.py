from datetime import date
import pandas as pd
import streamlit as st

from database.planner_operations import (
    add_study_plan,
    delete_study_plan,
    get_incomplete_topics,
    get_missing_job_skills,
    get_study_plans,
    get_subject_progress,
    get_upcoming_interviews,
    get_weak_topics,
    save_ai_study_plan,
    update_study_plan
)
from services.planner_ai import generate_study_plan


def show_planner_page():
    st.title("AI Study Planner")

    student_id = st.session_state["student_id"]

    incomplete_topics = get_incomplete_topics(student_id) or []
    upcoming_interviews = get_upcoming_interviews(student_id) or []
    weak_topics = get_weak_topics(student_id) or []
    subject_progress = get_subject_progress(student_id) or []
    missing_skills = get_missing_job_skills(student_id) or []
    saved_plans = get_study_plans(student_id) or []

    existing_minutes = {}
    for plan in saved_plans:
        plan_date = str(plan["study_date"])
        existing_minutes[plan_date] = (
            existing_minutes.get(plan_date, 0) + int(plan["planned_minutes"])
        )

    tab_generate, tab_manage = st.tabs(["Generate AI Plan", "Saved Plans & Manage"])

    with tab_generate:
        st.subheader("Create Personalized Study Plan")

        col1, col2, col3 = st.columns(3)
        with col1:
            plan_type = st.selectbox("Plan Duration", ["Daily (1 Day)", "Weekly (7 Days)"])
        with col2:
            start_date = st.date_input("Start Date", value=date.today())
        with col3:
            available_minutes = st.number_input(
                "Available Minutes / Day",
                min_value=15,
                max_value=720,
                value=120,
                step=15
            )

        number_of_days = 1 if plan_type == "Daily (1 Day)" else 7

        col_a, col_b, col_c = st.columns(3)
        col_a.metric("Incomplete Topics", len(incomplete_topics))
        col_b.metric("Upcoming Interviews", len(upcoming_interviews))
        col_c.metric("Weak Topics", len(weak_topics))

        if st.button("Generate AI Study Plan", type="primary"):
            with st.spinner("Generating your personalized study plan..."):
                result = generate_study_plan(
                    incomplete_topics=incomplete_topics,
                    upcoming_interviews=upcoming_interviews,
                    weak_topics=weak_topics,
                    subject_progress=subject_progress,
                    missing_skills=missing_skills,
                    available_minutes=int(available_minutes),
                    number_of_days=number_of_days,
                    start_date=start_date,
                    existing_minutes=existing_minutes
                )
                if result:
                    st.session_state["generated_study_plan"] = result

        generated_plan = st.session_state.get("generated_study_plan")
        if generated_plan:
            st.success("Study plan generated!")
            if generated_plan.get("summary"):
                st.write(generated_plan["summary"])

            tasks_df = pd.DataFrame(generated_plan["tasks"])
            display_cols = [
                "study_date",
                "subject",
                "topic_name",
                "planned_minutes",
                "priority",
                "activity"
            ]
            st.dataframe(tasks_df[display_cols], use_container_width=True)

            st.caption(f"Total Scheduled Time: {generated_plan['total_minutes']} minutes")

            if generated_plan.get("tips"):
                st.markdown("**Preparation Tips**")
                for tip in generated_plan["tips"]:
                    st.write(f"- {tip}")

            col_save, col_clear = st.columns(2)
            with col_save:
                if st.button("Save AI Plan to Database", type="primary"):
                    if save_ai_study_plan(generated_plan["tasks"]):
                        st.success("AI study plan saved!")
                        del st.session_state["generated_study_plan"]
                        st.rerun()
            with col_clear:
                if st.button("Clear Preview"):
                    del st.session_state["generated_study_plan"]
                    st.rerun()

    with tab_manage:
        st.subheader("Your Saved Study Plans")

        if saved_plans:
            plans_df = pd.DataFrame(saved_plans)
            show_cols = [
                "plan_id",
                "study_date",
                "subject",
                "topic_name",
                "planned_minutes",
                "priority",
                "status",
                "source",
                "activity"
            ]
            st.dataframe(plans_df[show_cols], use_container_width=True)
        else:
            st.info("No study plans saved yet.")

        st.divider()
        st.subheader("Add Manual Study Plan")

        if incomplete_topics:
            topic_options = {
                f"{t['subject']} - {t['topic_name']} ({t['difficulty']})": t["topic_id"]
                for t in incomplete_topics
            }
            with st.form("add_manual_plan_form"):
                selected_topic_label = st.selectbox("Topic", list(topic_options.keys()))
                m_col1, m_col2, m_col3 = st.columns(3)
                with m_col1:
                    manual_date = st.date_input("Study Date", value=date.today(), key="manual_date")
                with m_col2:
                    manual_minutes = st.number_input(
                        "Planned Minutes",
                        min_value=10,
                        max_value=720,
                        value=60,
                        step=10,
                        key="manual_minutes"
                    )
                with m_col3:
                    manual_priority = st.selectbox("Priority", ["High", "Medium", "Low"], index=1)
                manual_activity = st.text_input("Activity / Goal")
                submitted = st.form_submit_button("Add Study Plan")

                if submitted:
                    new_id = add_study_plan(
                        student_id=student_id,
                        topic_id=topic_options[selected_topic_label],
                        study_date=manual_date,
                        planned_minutes=int(manual_minutes),
                        priority=manual_priority,
                        source="Manual",
                        activity=manual_activity.strip() or None
                    )
                    if new_id:
                        st.success("Study plan added!")
                        st.rerun()
        else:
            st.info("Add pending topics in Preparation Tracker to create a manual plan.")

        if saved_plans:
            st.divider()
            st.subheader("Update or Delete Plan")

            plan_options = {
                f"#{p['plan_id']} | {p['study_date']} | {p['topic_name']} ({p['status']})": p
                for p in saved_plans
            }
            selected_label = st.selectbox("Select Plan", list(plan_options.keys()))
            selected_plan = plan_options[selected_label]

            with st.form("update_plan_form"):
                u_col1, u_col2, u_col3, u_col4 = st.columns(4)
                with u_col1:
                    upd_date = st.date_input(
                        "Date",
                        value=pd.to_datetime(selected_plan["study_date"]).date(),
                        key="upd_date"
                    )
                with u_col2:
                    upd_minutes = st.number_input(
                        "Minutes",
                        min_value=10,
                        max_value=720,
                        value=int(selected_plan["planned_minutes"]),
                        step=10,
                        key="upd_minutes"
                    )
                with u_col3:
                    priorities = ["High", "Medium", "Low"]
                    upd_priority = st.selectbox(
                        "Priority",
                        priorities,
                        index=priorities.index(selected_plan["priority"])
                    )
                with u_col4:
                    statuses = ["Pending", "In Progress", "Completed"]
                    upd_status = st.selectbox(
                        "Status",
                        statuses,
                        index=statuses.index(selected_plan["status"])
                    )
                upd_activity = st.text_input(
                    "Activity",
                    value=selected_plan.get("activity") or ""
                )
                upd_submitted = st.form_submit_button("Update Plan")

                if upd_submitted:
                    updated = update_study_plan(
                        plan_id=selected_plan["plan_id"],
                        student_id=student_id,
                        study_date=upd_date,
                        planned_minutes=int(upd_minutes),
                        priority=upd_priority,
                        status=upd_status,
                        activity=upd_activity.strip() or None
                    )
                    if updated:
                        st.success("Plan updated!")
                        st.rerun()

            if st.button("Delete Selected Plan"):
                deleted = delete_study_plan(selected_plan["plan_id"], student_id)
                if deleted:
                    st.success("Plan deleted!")
                    st.rerun()


show_planner_page()