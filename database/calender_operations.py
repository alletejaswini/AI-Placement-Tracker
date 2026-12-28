import mysql.connector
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

    except mysql.connector.Error:
        st.error("Unable to retrieve calendar data.")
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
            interview_date,
            applied_date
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