import mysql.connector
import streamlit as st

from database.connection import get_connection


# ==============================
# REUSABLE FETCH FUNCTION
# ==============================

def fetch_mock_data(query, values):

    connection = get_connection()

    if connection is None:
        return None

    try:

        cursor = connection.cursor(dictionary=True)

        cursor.execute(query, values)

        return cursor.fetchall()

    except mysql.connector.Error:

        st.error("Unable to retrieve interview data.")

        return None

    finally:

        connection.close()


# ==============================
# 1. CREATE MOCK INTERVIEW
# ==============================

def create_mock_interview(
    student_id,
    company_name,
    job_role,
    interview_type,
    difficulty,
    total_questions,
    duration_minutes,
    questions
):

    if (
        total_questions not in (5, 10, 15)
        or len(questions) != total_questions
        or duration_minutes <= 0
        or not job_role.strip()
    ):

        st.warning("Invalid interview configuration.")
        return None

    connection = get_connection()

    if connection is None:
        return None

    try:

        cursor = connection.cursor()

        query = """
            INSERT INTO mock_interviews
            (
                student_id,
                company_name,
                job_role,
                interview_type,
                difficulty,
                total_questions,
                duration_minutes
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """

        values = (
            student_id,
            company_name or None,
            job_role.strip(),
            interview_type,
            difficulty,
            total_questions,
            duration_minutes
        )

        cursor.execute(query, values)

        mock_id = cursor.lastrowid


        # SAVE QUESTIONS

        question_query = """
            INSERT INTO mock_interview_questions
            (
                mock_id,
                question_number,
                question_type,
                topic,
                question_text
            )
            VALUES (%s, %s, %s, %s, %s)
        """

        question_values = []

        for number, question in enumerate(
            questions,
            start=1
        ):

            question_values.append(
                (
                    mock_id,
                    number,
                    question["question_type"],
                    question["topic"],
                    question["question"]
                )
            )

        cursor.executemany(
            question_query,
            question_values
        )

        connection.commit()

        return mock_id

    except mysql.connector.Error:

        connection.rollback()

        st.error("Unable to create mock interview.")

        return None

    finally:

        connection.close()


# ==============================
# 2. GET INTERVIEW DETAILS
# ==============================

def get_mock_interview(mock_id, student_id):

    query = """
        SELECT *,
               GREATEST(
                   0,
                   duration_minutes * 60 -
                   TIMESTAMPDIFF(
                       SECOND,
                       started_at,
                       CURRENT_TIMESTAMP
                   )
               ) AS remaining_seconds

        FROM mock_interviews

        WHERE mock_id = %s
        AND student_id = %s
    """

    result = fetch_mock_data(
        query,
        (mock_id, student_id)
    )

    if result:
        return result[0]

    return None


# ==============================
# 3. GET INTERVIEW QUESTIONS
# ==============================

def get_mock_questions(mock_id, student_id):

    query = """
        SELECT
            mq.mock_question_id,
            mq.question_number,
            mq.question_type,
            mq.topic,
            mq.question_text,
            mq.student_answer,
            mq.score,
            mq.feedback,
            mq.sample_answer,
            mq.improvement_suggestions

        FROM mock_interview_questions AS mq

        JOIN mock_interviews AS mi
        ON mq.mock_id = mi.mock_id

        WHERE mq.mock_id = %s
        AND mi.student_id = %s

        ORDER BY mq.question_number ASC
    """

    return fetch_mock_data(
        query,
        (mock_id, student_id)
    )


# ==============================
# 4. SAVE INDIVIDUAL ANSWER
# ==============================

def save_mock_answer(
    mock_id,
    student_id,
    question_number,
    answer
):

    if len(answer) > 5000:

        st.warning("Answer must be within 5000 characters.")

        return False

    connection = get_connection()

    if connection is None:
        return False

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT mq.mock_question_id
            FROM mock_interview_questions AS mq

            JOIN mock_interviews AS mi
            ON mq.mock_id = mi.mock_id

            WHERE mi.mock_id = %s
            AND mi.student_id = %s
            AND mq.question_number = %s
            AND mi.status = 'In Progress'

            AND CURRENT_TIMESTAMP <
                DATE_ADD(
                    mi.started_at,
                    INTERVAL mi.duration_minutes MINUTE
                )

            FOR UPDATE
            """,
            (mock_id, student_id, question_number)
        )

        record = cursor.fetchone()

        if record is None:

            connection.rollback()

            st.warning(
                "Interview time expired or "
                "the interview is already submitted."
            )

            return False

        cursor.execute(
            """
            UPDATE mock_interview_questions
            SET student_answer = %s
            WHERE mock_question_id = %s
            """,
            (
                answer.strip() or None,
                record[0]
            )
        )

        connection.commit()

        return True

    except mysql.connector.Error:

        connection.rollback()

        st.error("Unable to save answer.")

        return False

    finally:

        connection.close()


# ==============================
# 5. SUBMIT MOCK INTERVIEW
# ==============================

def submit_mock_interview(mock_id, student_id):

    connection = get_connection()

    if connection is None:
        return False

    try:

        cursor = connection.cursor()

        query = """
            UPDATE mock_interviews

            SET status = 'Submitted',
                submitted_at = NOW()

            WHERE mock_id = %s
            AND student_id = %s
            AND status = 'In Progress'
        """

        cursor.execute(
            query,
            (mock_id, student_id)
        )

        updated = cursor.rowcount

        connection.commit()

        return updated == 1

    except mysql.connector.Error:

        connection.rollback()

        st.error("Unable to submit interview.")

        return False

    finally:

        connection.close()


# ==============================
# 6. SAVE FINAL AI EVALUATION
# ==============================

def save_mock_evaluation(
    mock_id,
    student_id,
    result
):

    connection = get_connection()

    if connection is None:
        return False

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT total_questions
            FROM mock_interviews
            WHERE mock_id = %s
            AND student_id = %s
            AND status = 'Submitted'
            FOR UPDATE
            """,
            (mock_id, student_id)
        )

        record = cursor.fetchone()

        if record is None:

            connection.rollback()

            st.warning(
                "Interview is unavailable for evaluation."
            )

            return False

        total_questions = record[0]

        evaluations = result["evaluations"]

        question_numbers = {
            item["question_number"]
            for item in evaluations
        }

        if (
            len(evaluations) != total_questions
            or question_numbers
            != set(range(1, total_questions + 1))
        ):

            connection.rollback()

            st.error("Incomplete evaluation results.")

            return False


        # SAVE INDIVIDUAL FEEDBACK

        question_query = """
            UPDATE mock_interview_questions

            SET score = %s,
                feedback = %s,
                sample_answer = %s,
                improvement_suggestions = %s

            WHERE mock_id = %s
            AND question_number = %s
        """

        for item in evaluations:

            values = (
                item["score"],
                item["feedback"],
                item["sample_answer"],
                item["improvement_suggestions"],
                mock_id,
                item["question_number"]
            )

            cursor.execute(question_query, values)


        # SAVE OVERALL REPORT

        report_query = """
            UPDATE mock_interviews

            SET total_score = %s,
                overall_feedback = %s,
                strengths = %s,
                weaknesses = %s,
                status = 'Evaluated'

            WHERE mock_id = %s
            AND student_id = %s
        """

        report_values = (
            result["total_score"],
            result["overall_feedback"],
            result["strengths"],
            result["weaknesses"],
            mock_id,
            student_id
        )

        cursor.execute(
            report_query,
            report_values
        )

        connection.commit()

        return True

    except (
        mysql.connector.Error,
        KeyError,
        TypeError,
        ValueError
    ):

        connection.rollback()

        st.error("Unable to save evaluation.")

        return False

    finally:

        connection.close()


# ==============================
# 7. GET MOCK INTERVIEW HISTORY
# ==============================

def get_mock_history(student_id):

    query = """
        SELECT
            mock_id,
            company_name,
            job_role,
            interview_type,
            difficulty,
            total_questions,
            duration_minutes,
            total_score,
            overall_feedback,
            strengths,
            weaknesses,
            status,
            started_at,
            submitted_at

        FROM mock_interviews

        WHERE student_id = %s

        ORDER BY mock_id DESC
    """

    return fetch_mock_data(
        query,
        (student_id,)
    )