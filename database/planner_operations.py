import mysql.connector
import streamlit as st

from database.connection import get_connection


def fetch_planner_data(query, values):
    connection = get_connection()

    if connection is None:
        return None

    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, values)
        return cursor.fetchall()

    except mysql.connector.Error:
        st.error("Unable to retrieve study planner data.")
        return None

    finally:
        connection.close()


def get_incomplete_topics(student_id):
    query = """
        SELECT
            topic_id,
            subject,
            topic_name,
            difficulty,
            status,
            study_minutes
        FROM preparation_topics
        WHERE student_id = %s
        AND status IN ('Pending', 'In Progress')
        ORDER BY FIELD(difficulty, 'Hard', 'Medium', 'Easy'), topic_name
    """

    return fetch_planner_data(query, (student_id,))


def get_upcoming_interviews(student_id):
    query = """
        SELECT
            application_id,
            company_name,
            job_role,
            interview_date,
            DATEDIFF(interview_date, CURDATE()) AS days_remaining
        FROM job_applications
        WHERE student_id = %s
        AND status = 'Interview Scheduled'
        AND interview_date >= NOW()
        ORDER BY interview_date ASC
    """

    return fetch_planner_data(query, (student_id,))


def get_weak_topics(student_id):
    query = """
        SELECT
            topic,
            ROUND(AVG(score), 2) AS average_score,
            COUNT(*) AS attempts
        FROM (
            SELECT
                iq.topic,
                ip.score
            FROM interview_practice AS ip
            JOIN interview_questions AS iq
            ON ip.question_id = iq.question_id
            WHERE iq.student_id = %s
            AND ip.score IS NOT NULL

            UNION ALL

            SELECT
                mq.topic,
                mq.score
            FROM mock_interview_questions AS mq
            JOIN mock_interviews AS mi
            ON mq.mock_id = mi.mock_id
            WHERE mi.student_id = %s
            AND mi.status = 'Evaluated'
            AND mq.score IS NOT NULL
        ) AS combined_scores
        WHERE topic IS NOT NULL
        GROUP BY topic
        HAVING AVG(score) < 7
        ORDER BY average_score ASC
    """

    return fetch_planner_data(query, (student_id, student_id))


def get_subject_progress(student_id):
    query = """
        SELECT
            subject,
            COUNT(*) AS total_topics,
            SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS completed_topics,
            ROUND(
                SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
                2
            ) AS progress_percentage
        FROM preparation_topics
        WHERE student_id = %s
        GROUP BY subject
        ORDER BY progress_percentage ASC
    """

    return fetch_planner_data(query, (student_id,))


def get_missing_job_skills(student_id):
    query = """
        SELECT
            s.skill_name,
            COUNT(DISTINCT j.application_id) AS required_by_jobs
        FROM job_applications AS j
        JOIN job_skills AS js
        ON j.application_id = js.application_id
        JOIN skills AS s
        ON js.skill_id = s.skill_id
        LEFT JOIN student_skills AS ss
        ON s.skill_id = ss.skill_id
        AND ss.student_id = j.student_id
        WHERE j.student_id = %s
        AND ss.skill_id IS NULL
        AND j.status NOT IN ('Rejected', 'Selected')
        GROUP BY s.skill_id, s.skill_name
        ORDER BY required_by_jobs DESC
    """

    return fetch_planner_data(query, (student_id,))


def add_study_plan(
    student_id,
    topic_id,
    study_date,
    planned_minutes,
    priority="Medium",
    source="Manual",
    activity=None
):
    conn = get_connection()
    if conn is None:
        return None

    cursor = conn.cursor()

    try:
        query = """
            INSERT INTO study_plans
            (topic_id, study_date, planned_minutes, priority, source, activity)
            SELECT topic_id, %s, %s, %s, %s, %s
            FROM preparation_topics
            WHERE topic_id = %s
            AND student_id = %s
        """

        cursor.execute(query, (
            study_date,
            planned_minutes,
            priority,
            source,
            activity,
            topic_id,
            student_id
        ))

        if cursor.rowcount != 1:
            conn.rollback()
            st.warning("Topic not found.")
            return None

        conn.commit()
        return cursor.lastrowid

    except mysql.connector.Error:
        conn.rollback()
        st.error("Unable to add study plan.")
        return None

    finally:
        cursor.close()
        conn.close()


def update_study_plan(
    plan_id,
    student_id,
    study_date,
    planned_minutes,
    priority,
    status,
    activity=None
):
    conn = get_connection()
    if conn is None:
        return 0

    cursor = conn.cursor()

    try:
        query = """
            UPDATE study_plans AS sp
            JOIN preparation_topics AS pt
            ON sp.topic_id = pt.topic_id
            SET sp.study_date = %s,
                sp.planned_minutes = %s,
                sp.priority = %s,
                sp.status = %s,
                sp.activity = %s
            WHERE sp.plan_id = %s
            AND pt.student_id = %s
        """

        cursor.execute(query, (
            study_date,
            planned_minutes,
            priority,
            status,
            activity,
            plan_id,
            student_id
        ))

        conn.commit()
        return cursor.rowcount

    except mysql.connector.Error:
        conn.rollback()
        st.error("Unable to update study plan.")
        return 0

    finally:
        cursor.close()
        conn.close()


def delete_study_plan(plan_id, student_id):
    conn = get_connection()
    if conn is None:
        return 0

    cursor = conn.cursor()

    try:
        query = """
            DELETE sp
            FROM study_plans AS sp
            JOIN preparation_topics AS pt
            ON sp.topic_id = pt.topic_id
            WHERE sp.plan_id = %s
            AND pt.student_id = %s
        """

        cursor.execute(query, (plan_id, student_id))
        conn.commit()
        return cursor.rowcount

    except mysql.connector.Error:
        conn.rollback()
        st.error("Unable to delete study plan.")
        return 0

    finally:
        cursor.close()
        conn.close()


def get_study_plans(student_id):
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
            sp.activity,
            sp.created_at
        FROM study_plans AS sp
        JOIN preparation_topics AS pt
        ON sp.topic_id = pt.topic_id
        WHERE pt.student_id = %s
        ORDER BY sp.study_date ASC,
                 FIELD(sp.priority, 'High', 'Medium', 'Low')
    """

    return fetch_planner_data(query, (student_id,))


def save_ai_study_plan(tasks):
    conn = get_connection()
    if conn is None:
        return False

    cursor = conn.cursor()

    try:
        query = """
            INSERT INTO study_plans
            (topic_id, study_date, planned_minutes, priority, source, activity)
            VALUES (%s, %s, %s, %s, 'AI', %s)
        """

        values = [
            (
                task["topic_id"],
                task["study_date"],
                task["planned_minutes"],
                task["priority"],
                task["activity"]
            )
            for task in tasks
        ]

        cursor.executemany(query, values)
        conn.commit()
        return True

    except mysql.connector.Error:
        conn.rollback()
        st.error("Unable to save the AI study plan.")
        return False

    finally:
        cursor.close()
        conn.close()