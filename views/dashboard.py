import streamlit as st
import pandas as pd
import plotly.express as px
import mysql.connector

from datetime import datetime

from database.connection import get_connection
from database.operations import get_applications


# SINGLE USER
student_id = st.session_state["student_id"]


# FETCH PREPARATION PROGRESS
def get_preparation_progress(student_id):

    connection = get_connection()

    if connection is None:
        return None

    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT
                subject,
                COUNT(*) AS total_topics,

                SUM(
                    CASE
                        WHEN status = 'Completed'
                        THEN 1
                        ELSE 0
                    END
                ) AS completed_topics,

                SUM(study_minutes) AS study_minutes

            FROM preparation_topics

            WHERE student_id = %s

            GROUP BY subject

            ORDER BY subject ASC
        """

        cursor.execute(query, (student_id,))

        return cursor.fetchall()

    except mysql.connector.Error:

        st.error("Unable to load preparation progress.")
        return None

    finally:
        connection.close()


# DASHBOARD HEADER
st.title("🏠 Placement Dashboard")

st.caption(
    "Track your applications, interviews and preparation progress."
)

st.divider()


# FETCH APPLICATIONS
applications = get_applications(student_id)

progress_data = get_preparation_progress(student_id)


# APPLICATION METRICS
if applications is None:

    st.warning("Application data is unavailable.")

elif not applications:

    st.info("Add your first job application to get started.")

else:

    df = pd.DataFrame(applications)

    df["interview_date"] = pd.to_datetime(
        df["interview_date"],
        errors="coerce"
    )

    df["application_date"] = pd.to_datetime(
        df["application_date"],
        errors="coerce"
    )

    total = len(df)

    pending = df[
        df["status"].isin(
            ["Applied", "Assessment"]
        )
    ].shape[0]

    shortlisted = df[
        df["status"] == "Shortlisted"
    ].shape[0]

    upcoming = df[
        (df["status"] == "Interview Scheduled")
        &
        (df["interview_date"] >= datetime.now())
    ]

    interviews = len(upcoming)

    selected = df[
        df["status"] == "Selected"
    ].shape[0]

    rejected = df[
        df["status"] == "Rejected"
    ].shape[0]


    # METRIC CARDS
    st.subheader("Application Overview")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "💼 Total Applications",
            total,
            border=True
        )

    with col2:
        st.metric(
            "⏳ Pending",
            pending,
            border=True
        )

    with col3:
        st.metric(
            "✅ Shortlisted",
            shortlisted,
            border=True
        )

    col4, col5, col6 = st.columns(3)

    with col4:
        st.metric(
            "📅 Upcoming Interviews",
            interviews,
            border=True
        )

    with col5:
        st.metric(
            "🏆 Offers Received",
            selected,
            border=True
        )

    with col6:
        st.metric(
            "❌ Rejected",
            rejected,
            border=True
        )

    st.divider()


    # APPLICATION CHARTS
    st.subheader("📊 Application Analytics")

    chart1, chart2 = st.columns(2)


    # DONUT CHART
    with chart1:

        status_counts = (
            df["status"]
            .value_counts()
            .reset_index()
        )

        status_counts.columns = [
            "Status",
            "Count"
        ]

        colors = {
            "Interested": "#94A3B8",
            "Applied": "#3B82F6",
            "Assessment": "#F59E0B",
            "Shortlisted": "#8B5CF6",
            "Interview Scheduled": "#06B6D4",
            "Selected": "#22C55E",
            "Rejected": "#EF4444"
        }

        fig = px.pie(
            status_counts,
            names="Status",
            values="Count",
            color="Status",
            color_discrete_map=colors,
            hole=0.60,
            title="Application Status Distribution"
        )

        fig.update_traces(
            textinfo="percent+value"
        )

        fig.update_layout(
            height=380,
            margin=dict(
                l=10,
                r=10,
                t=60,
                b=20
            )
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )


    # MONTHLY BAR CHART
    with chart2:

        monthly_df = df.dropna(
            subset=["application_date"]
        ).copy()

        if not monthly_df.empty:

            monthly_df["Month"] = (
                monthly_df["application_date"]
                .dt.strftime("%Y-%m")
            )

            monthly_counts = (
                monthly_df.groupby("Month")
                .size()
                .reset_index(name="Applications")
            )

            fig2 = px.bar(
                monthly_counts,
                x="Month",
                y="Applications",
                title="Monthly Applications",
                text="Applications",
                color_discrete_sequence=["#6366F1"]
            )

            fig2.update_layout(
                height=380,
                xaxis_type="category",
                yaxis_tickformat="d",
                margin=dict(
                    l=10,
                    r=10,
                    t=60,
                    b=20
                )
            )

            st.plotly_chart(
                fig2,
                width="stretch"
            )

        else:

            st.info("No dated applications available.")


    # UPCOMING INTERVIEWS
    st.divider()

    st.subheader("📅 Upcoming Interviews")

    if not upcoming.empty:

        upcoming = upcoming.sort_values(
            by="interview_date"
        )

        interview_table = upcoming[
            [
                "company_name",
                "job_role",
                "interview_date"
            ]
        ].copy()

        interview_table.columns = [
            "Company",
            "Job Role",
            "Interview Date"
        ]

        st.dataframe(
            interview_table,
            width="stretch",
            hide_index=True
        )

    else:

        st.info("No upcoming interviews scheduled.")


    # RECENT APPLICATIONS
    st.divider()

    st.subheader("💼 Recent Applications")

    recent_df = df[
        [
            "company_name",
            "job_role",
            "application_date",
            "status"
        ]
    ].head(5).copy()

    recent_df.columns = [
        "Company",
        "Job Role",
        "Application Date",
        "Status"
    ]

    st.dataframe(
        recent_df,
        width="stretch",
        hide_index=True
    )


# PREPARATION PROGRESS
st.divider()

st.subheader("📚 Preparation Progress")

if progress_data is None:

    st.warning("Preparation data is unavailable.")

elif not progress_data:

    st.info("No preparation topics added yet.")

else:

    total_topics = sum(
        int(item["total_topics"])
        for item in progress_data
    )

    completed_topics = sum(
        int(item["completed_topics"])
        for item in progress_data
    )

    total_minutes = sum(
        int(item["study_minutes"] or 0)
        for item in progress_data
    )

    overall_progress = (
        completed_topics / total_topics * 100
        if total_topics else 0
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Completed Topics",
        f"{completed_topics}/{total_topics}",
        border=True
    )

    col2.metric(
        "Overall Progress",
        f"{overall_progress:.1f}%",
        border=True
    )

    hours = total_minutes // 60
    minutes = total_minutes % 60

    col3.metric(
        "Total Study Time",
        f"{hours}h {minutes}m",
        border=True
    )

    st.write("")

    for item in progress_data:

        subject = item["subject"]

        total = int(item["total_topics"])

        completed = int(item["completed_topics"])

        percentage = (
            completed / total * 100
            if total else 0
        )

        st.write(
            f"**{subject}** — "
            f"{completed}/{total} topics completed"
        )

        st.progress(
            percentage / 100,
            text=f"{percentage:.1f}%"
        )