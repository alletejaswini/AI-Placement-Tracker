import mysql.connector
import streamlit as st

from database.connection import get_connection


# FETCH DATA
def fetch_data(query, values):

    connection = get_connection()

    if connection is None:
        return None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute(query, values)

        return cursor.fetchall()

    except mysql.connector.Error:
        st.error("Unable to retrieve preparation data.")
        return None

    finally:
        connection.close()


# EXECUTE INSERT AND UPDATE QUERIES
def execute_query(query, values):

    connection = get_connection()

    if connection is None:
        return False

    try:
        cursor = connection.cursor()

        cursor.execute(query, values)

        connection.commit()

        return True

    except mysql.connector.IntegrityError as error:

        connection.rollback()

        if error.errno == 1062:
            st.warning("This topic already exists.")

        else:
            st.error("Please check the entered details.")

        return False

    except mysql.connector.Error:

        connection.rollback()

        st.error("Unable to save preparation data.")

        return False

    finally:
        connection.close()


# 1. GET ALL PREPARATION TOPICS
def get_topics(student_id):

    query = """
        SELECT topic_id,
               subject,
               topic_name,
               status,
               difficulty,
               study_minutes,
               completion_date,
               notes
        FROM preparation_topics
        WHERE student_id = %s
        ORDER BY subject, topic_name
    """

    return fetch_data(query, (student_id,))


# 2. ADD NEW TOPIC
def add_topic(
    student_id,
    subject,
    topic_name,
    status,
    difficulty,
    study_minutes,
    notes
):

    query = """
        INSERT INTO preparation_topics
        (
            student_id,
            subject,
            topic_name,
            status,
            difficulty,
            study_minutes,
            completion_date,
            notes
        )
        VALUES (
            %s, %s, %s, %s, %s, %s,
            IF(%s = 'Completed', CURDATE(), NULL),
            %s
        )
    """

    values = (
        student_id,
        subject,
        topic_name,
        status,
        difficulty,
        study_minutes,
        status,
        notes
    )

    return execute_query(query, values)


# 3. UPDATE EXISTING TOPIC
def update_topic(
    topic_id,
    student_id,
    subject,
    topic_name,
    status,
    difficulty,
    study_minutes,
    notes
):

    query = """
        UPDATE preparation_topics
        SET subject = %s,
            topic_name = %s,

            completion_date = CASE
                WHEN %s = 'Completed'
                THEN COALESCE(completion_date, CURDATE())
                ELSE NULL
            END,

            status = %s,
            difficulty = %s,
            study_minutes = %s,
            notes = %s

        WHERE topic_id = %s
        AND student_id = %s
    """

    values = (
        subject,
        topic_name,
        status,
        status,
        difficulty,
        study_minutes,
        notes,
        topic_id,
        student_id
    )

    return execute_query(query, values)


# 4. GET DAILY STUDY GOALS
def get_daily_goals(student_id, study_date):

    query = """
        SELECT sp.plan_id,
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
        AND sp.study_date = %s

        ORDER BY FIELD(
            sp.priority, 'High', 'Medium', 'Low'
        )
    """

    return fetch_data(
        query,
        (student_id, study_date)
    )


# 5. ADD DAILY STUDY GOAL
def add_study_goal(
    student_id,
    topic_id,
    study_date,
    planned_minutes,
    priority
):

    connection = get_connection()

    if connection is None:
        return False

    try:
        cursor = connection.cursor()

        query = """
            INSERT INTO study_plans
            (
                topic_id,
                study_date,
                planned_minutes,
                priority,
                source
            )
            SELECT topic_id, %s, %s, %s, 'Manual'
            FROM preparation_topics
            WHERE topic_id = %s
            AND student_id = %s
        """

        values = (
            study_date,
            planned_minutes,
            priority,
            topic_id,
            student_id
        )

        cursor.execute(query, values)

        if cursor.rowcount != 1:
            connection.rollback()
            st.warning("Topic not found.")
            return False

        connection.commit()

        return True

    except mysql.connector.Error:

        connection.rollback()
        st.error("Unable to add study goal.")
        return False

    finally:
        connection.close()


# 6. UPDATE DAILY STUDY GOAL
def update_goal_status(
    plan_id,
    student_id,
    status
):

    query = """
        UPDATE study_plans AS sp

        JOIN preparation_topics AS pt
        ON sp.topic_id = pt.topic_id

        SET sp.status = %s

        WHERE sp.plan_id = %s
        AND pt.student_id = %s
    """

    return execute_query(
        query,
        (status, plan_id, student_id)
    )