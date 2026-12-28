import mysql.connector
import streamlit as st

from database.connection import get_connection


# ==============================
# 1. SAVE INTERVIEW QUESTION
# ==============================

def save_question(
    student_id,
    company_name,
    job_role,
    question_type,
    topic,
    question_text,
    difficulty
):

    connection = get_connection()

    if connection is None:
        return None

    try:
        cursor = connection.cursor()

        query = """
            INSERT INTO interview_questions
            (
                student_id,
                company_name,
                job_role,
                question_type,
                topic,
                question_text,
                difficulty,
                source
            )
            VALUES (
                %s, %s, %s, %s,
                %s, %s, %s, 'AI'
            )
        """

        values = (
            student_id,
            company_name,
            job_role,
            question_type,
            topic,
            question_text,
            difficulty
        )

        cursor.execute(query, values)

        question_id = cursor.lastrowid

        connection.commit()

        return question_id

    except mysql.connector.Error:

        connection.rollback()

        st.error("Unable to save interview question.")

        return None

    finally:
        connection.close()


# ==============================
# 2. SAVE INTERVIEW ATTEMPT
# ==============================

def save_practice(
    student_id,
    question_id,
    student_answer,
    ai_feedback=None,
    sample_answer=None,
    improvement_suggestions=None,
    score=None
):

    if not student_answer.strip():
        st.warning("Please enter your answer.")
        return None

    if score is not None and not 0 <= score <= 10:
        st.warning("Invalid evaluation score.")
        return None

    connection = get_connection()

    if connection is None:
        return None

    try:
        cursor = connection.cursor()

        query = """
            INSERT INTO interview_practice
            (
                question_id,
                student_answer,
                ai_feedback,
                sample_answer,
                improvement_suggestions,
                score
            )

            SELECT question_id, %s, %s, %s, %s, %s

            FROM interview_questions

            WHERE question_id = %s
            AND student_id = %s
        """

        values = (
            student_answer.strip(),
            ai_feedback,
            sample_answer,
            improvement_suggestions,
            score,
            question_id,
            student_id
        )

        cursor.execute(query, values)

        if cursor.rowcount != 1:

            connection.rollback()

            st.warning("Question not found.")

            return None

        practice_id = cursor.lastrowid

        connection.commit()

        return practice_id

    except mysql.connector.Error:

        connection.rollback()

        st.error("Unable to save interview attempt.")

        return None

    finally:
        connection.close()


# ==============================
# 3. FETCH INTERVIEW HISTORY
# ==============================

def get_interview_history(student_id):

    connection = get_connection()

    if connection is None:
        return None

    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT
                ip.practice_id,
                iq.question_id,
                iq.company_name,
                iq.job_role,
                iq.question_type,
                iq.topic,
                iq.difficulty,
                iq.question_text,
                ip.student_answer,
                ip.ai_feedback,
                ip.sample_answer,
                ip.improvement_suggestions,
                ip.score,
                ip.attempted_at

            FROM interview_practice AS ip

            JOIN interview_questions AS iq
            ON ip.question_id = iq.question_id

            WHERE iq.student_id = %s

            ORDER BY ip.attempted_at DESC,
                     ip.practice_id DESC
        """

        cursor.execute(query, (student_id,))

        return cursor.fetchall()

    except mysql.connector.Error:

        st.error("Unable to load interview history.")

        return None

    finally:
        connection.close()


# ==============================
# 4. FETCH SAVED QUESTIONS
# ==============================

def get_interview_questions(student_id):

    connection = get_connection()

    if connection is None:
        return None

    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT
                question_id,
                company_name,
                job_role,
                question_type,
                topic,
                question_text,
                difficulty,
                source,
                created_at

            FROM interview_questions

            WHERE student_id = %s

            ORDER BY question_id DESC
        """

        cursor.execute(query, (student_id,))

        return cursor.fetchall()

    except mysql.connector.Error:

        st.error("Unable to retrieve questions.")

        return None

    finally:
        connection.close()