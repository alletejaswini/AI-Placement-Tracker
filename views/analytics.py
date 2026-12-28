import mysql.connector
import pandas as pd
import plotly.express as px
import streamlit as st

from database.connection import get_connection


def fetch_analytics_data(query, values):
    connection = get_connection()
    if connection is None:
        return None

    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, values)
        return cursor.fetchall()

    except mysql.connector.Error as err:
        st.error(f"Database error: {err}")
        return None

    finally:
        connection.close()


def get_applications_data(student_id):
    query = """
        SELECT
            application_id,
            company_name,
            job_role,
            status,
            interview_date
        FROM job_applications
        WHERE student_id = %s
    """
    return fetch_analytics_data(query, (student_id,))


def get_preparation_data(student_id):
    query = """
        SELECT
            topic_id,
            subject,
            topic_name,
            status,
            difficulty,
            study_minutes
        FROM preparation_topics
        WHERE student_id = %s
    """
    return fetch_analytics_data(query, (student_id,))


def get_study_plans_data(student_id):
    query = """
        SELECT
            sp.plan_id,
            pt.subject,
            pt.topic_name,
            sp.study_date,
            sp.planned_minutes,
            sp.priority,
            sp.status,
            sp.source
        FROM study_plans AS sp
        JOIN preparation_topics AS pt
        ON sp.topic_id = pt.topic_id
        WHERE pt.student_id = %s
    """
    return fetch_analytics_data(query, (student_id,))


def show_analytics_page():
    st.title("📊 Reports and Analytics")
    st.caption("Track your placement applications, preparation progress, and study plan consistency.")

    student_id = st.session_state["student_id"]

    applications = get_applications_data(student_id) or []
    topics = get_preparation_data(student_id) or []
    plans = get_study_plans_data(student_id) or []

    apps_df = pd.DataFrame(applications)
    topics_df = pd.DataFrame(topics)
    plans_df = pd.DataFrame(plans)

    total_apps = len(apps_df)
    interviews_count = (
        int(apps_df["interview_date"].notna().sum())
        if not apps_df.empty and "interview_date" in apps_df.columns
        else 0
    )
    total_topics = len(topics_df)
    completed_topics = (
        len(topics_df[topics_df["status"] == "Completed"])
        if not topics_df.empty
        else 0
    )
    prep_progress = (completed_topics / total_topics * 100) if total_topics else 0.0

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Applications", total_apps, border=True)
    col2.metric("Interviews Scheduled", interviews_count, border=True)
    col3.metric("Topics Completed", f"{completed_topics}/{total_topics}", border=True)
    col4.metric("Overall Progress", f"{prep_progress:.1f}%", border=True)

    st.divider()

    tab_apps, tab_prep, tab_plans = st.tabs(
        ["Applications", "Preparation", "Study Plans"]
    )

    with tab_apps:
        st.subheader("Job Applications Overview")

        if apps_df.empty:
            st.info("No job applications recorded yet.")
        else:
            status_counts = (
                apps_df["status"]
                .value_counts()
                .reset_index()
            )
            status_counts.columns = ["Status", "Count"]

            fig_apps = px.pie(
                status_counts,
                names="Status",
                values="Count",
                hole=0.55,
                title="Application Status Distribution"
            )
            st.plotly_chart(fig_apps, use_container_width=True)

            st.dataframe(apps_df, use_container_width=True, hide_index=True)

    with tab_prep:
        st.subheader("Preparation Progress Overview")

        if topics_df.empty:
            st.info("No preparation topics added yet.")
        else:
            chart1, chart2 = st.columns(2)

            with chart1:
                study_by_subject = (
                    topics_df.groupby("subject")["study_minutes"]
                    .sum()
                    .reset_index()
                )
                fig_subject = px.bar(
                    study_by_subject,
                    x="subject",
                    y="study_minutes",
                    text="study_minutes",
                    color_discrete_sequence=["#6366F1"],
                    title="Total Study Minutes by Subject",
                    labels={"subject": "Subject", "study_minutes": "Minutes"}
                )
                st.plotly_chart(fig_subject, use_container_width=True)

            with chart2:
                diff_counts = (
                    topics_df["difficulty"]
                    .value_counts()
                    .reset_index()
                )
                diff_counts.columns = ["Difficulty", "Count"]
                fig_diff = px.pie(
                    diff_counts,
                    names="Difficulty",
                    values="Count",
                    hole=0.55,
                    color="Difficulty",
                    color_discrete_map={
                        "Easy": "#22C55E",
                        "Medium": "#F59E0B",
                        "Hard": "#EF4444"
                    },
                    title="Topics by Difficulty"
                )
                st.plotly_chart(fig_diff, use_container_width=True)

            topic_status = (
                topics_df.groupby(["subject", "status"])
                .size()
                .reset_index(name="Count")
            )
            fig_topic_status = px.bar(
                topic_status,
                x="subject",
                y="Count",
                color="status",
                barmode="stack",
                title="Subject-wise Topic Status"
            )
            st.plotly_chart(fig_topic_status, use_container_width=True)

    with tab_plans:
        st.subheader("Study Plans Consistency")

        if plans_df.empty:
            st.info("No study plans saved yet.")
        else:
            total_planned_mins = int(plans_df["planned_minutes"].sum())
            completed_plans = len(plans_df[plans_df["status"] == "Completed"])
            completion_rate = (completed_plans / len(plans_df) * 100) if len(plans_df) else 0.0

            p_col1, p_col2, p_col3 = st.columns(3)
            p_col1.metric("Total Plans", len(plans_df), border=True)
            p_col2.metric("Completion Rate", f"{completion_rate:.1f}%", border=True)
            p_col3.metric(
                "Total Planned Time",
                f"{total_planned_mins // 60}h {total_planned_mins % 60}m",
                border=True
            )

            c1, c2 = st.columns(2)
            with c1:
                priority_counts = (
                    plans_df["priority"]
                    .value_counts()
                    .reset_index()
                )
                priority_counts.columns = ["Priority", "Count"]
                fig_priority = px.bar(
                    priority_counts,
                    x="Priority",
                    y="Count",
                    text="Count",
                    color="Priority",
                    color_discrete_map={
                        "High": "#EF4444",
                        "Medium": "#F59E0B",
                        "Low": "#22C55E"
                    },
                    title="Study Plans by Priority"
                )
                st.plotly_chart(fig_priority, use_container_width=True)

            with c2:
                source_counts = (
                    plans_df["source"]
                    .value_counts()
                    .reset_index()
                )
                source_counts.columns = ["Source", "Count"]
                fig_source = px.pie(
                    source_counts,
                    names="Source",
                    values="Count",
                    hole=0.55,
                    title="AI vs Manual Study Plans"
                )
                st.plotly_chart(fig_source, use_container_width=True)


show_analytics_page()