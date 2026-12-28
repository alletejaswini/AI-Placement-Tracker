from datetime import date
import mysql.connector
import pandas as pd
import streamlit as st

from database.connection import get_connection


def fetch_calendar_data(query, values):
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


def get_calendar_interviews(student_id):
    query = """
        SELECT
            application_id,
            company_name,
            job_role,
            status,
            interview_date
        FROM job_applications
        WHERE student_id = %s
        AND interview_date IS NOT NULL
        ORDER BY interview_date ASC
    """
    return fetch_calendar_data(query, (student_id,))


def get_calendar_study_plans(student_id):
    query = """
        SELECT
            sp.plan_id,
            sp.topic_id,
            pt.subject,
            pt.topic_name,
            sp.study_date,
            sp.planned_minutes,
            sp.priority,
            sp.status,
            sp.source,
            sp.activity
        FROM study_plans AS sp
        JOIN preparation_topics AS pt
        ON sp.topic_id = pt.topic_id
        WHERE pt.student_id = %s
        ORDER BY sp.study_date ASC,
                 FIELD(sp.priority, 'High', 'Medium', 'Low')
    """
    return fetch_calendar_data(query, (student_id,))


def show_calendar_page():
    st.title("📅 Placement Calendar")
    st.caption("View your upcoming interviews and scheduled study sessions in one place.")

    student_id = st.session_state["student_id"]

    interviews = get_calendar_interviews(student_id) or []
    study_plans = get_calendar_study_plans(student_id) or []

    today = date.today()

    upcoming_interviews = [
        item for item in interviews
        if pd.to_datetime(item["interview_date"]).date() >= today
    ]
    completed_plans = [p for p in study_plans if p["status"] == "Completed"]
    pending_minutes = sum(
        int(p["planned_minutes"]) for p in study_plans if p["status"] != "Completed"
    )

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Upcoming Interviews", len(upcoming_interviews), border=True)
    col2.metric("Total Study Plans", len(study_plans), border=True)
    col3.metric("Completed Plans", len(completed_plans), border=True)
    col4.metric("Pending Study Time", f"{pending_minutes // 60}h {pending_minutes % 60}m", border=True)

    st.divider()

    tab_all, tab_interviews, tab_daily = st.tabs(
        ["All Events", "Interviews", "Date-wise Schedule"]
    )

    events = []
    for item in interviews:
        event_date = pd.to_datetime(item["interview_date"]).date()
        events.append(
            {
                "Date": event_date,
                "Type": "Interview",
                "Title": f"{item['company_name']} - {item['job_role']}",
                "Details": f"Status: {item['status']}",
                "Priority": "High",
                "Status": item["status"]
            }
        )

    for plan in study_plans:
        event_date = pd.to_datetime(plan["study_date"]).date()
        details = plan.get("activity") or f"{plan['planned_minutes']} mins"
        events.append(
            {
                "Date": event_date,
                "Type": "Study Plan",
                "Title": f"{plan['subject']} - {plan['topic_name']}",
                "Details": f"{plan['planned_minutes']} mins | {details}",
                "Priority": plan["priority"],
                "Status": plan["status"]
            }
        )

    with tab_all:
        st.subheader("Unified Timeline")

        if not events:
            st.info("No interviews or study plans scheduled yet.")
        else:
            events_df = pd.DataFrame(events).sort_values(by="Date", ascending=True)

            f_col1, f_col2 = st.columns(2)
            with f_col1:
                type_filter = st.multiselect(
                    "Filter by Type",
                    options=["Interview", "Study Plan"],
                    default=["Interview", "Study Plan"]
                )
            with f_col2:
                show_upcoming_only = st.checkbox("Show upcoming events only", value=False)

            filtered_df = events_df[events_df["Type"].isin(type_filter)]
            if show_upcoming_only:
                filtered_df = filtered_df[filtered_df["Date"] >= today]

            if filtered_df.empty:
                st.info("No matching events found.")
            else:
                st.dataframe(filtered_df, use_container_width=True, hide_index=True)

    with tab_interviews:
        st.subheader("Scheduled Interviews")

        if not interviews:
            st.info("No interview dates added in Job Applications yet.")
        else:
            interview_rows = []
            for item in interviews:
                interview_dt = pd.to_datetime(item["interview_date"]).date()
                days_left = (interview_dt - today).days
                interview_rows.append(
                    {
                        "Company": item["company_name"],
                        "Role": item["job_role"],
                        "Interview Date": interview_dt,
                        "Days Left": days_left if days_left >= 0 else "Past",
                        "Status": item["status"]
                    }
                )
            st.dataframe(pd.DataFrame(interview_rows), use_container_width=True, hide_index=True)

    with tab_daily:
        st.subheader("Check Schedule by Date")
        selected_date = st.date_input("Select Date", value=today)

        day_events = [e for e in events if e["Date"] == selected_date]
        if not day_events:
            st.info(f"No events scheduled for {selected_date}.")
        else:
            day_df = pd.DataFrame(day_events)
            st.dataframe(day_df, use_container_width=True, hide_index=True)


show_calendar_page()