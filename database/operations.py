import mysql.connector
import streamlit as st
from database.connection import get_connection


# 1. READ APPLICATIONS
def get_applications(student_id):

    connection = get_connection()

    if connection is None:
        return None

    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT application_id,
                   company_name,
                   job_role,
                   job_description,
                   application_date,
                   application_deadline,
                   application_link,
                   package_or_stipend,
                   status,
                   interview_date,
                   notes
            FROM job_applications
            WHERE student_id = %s
            ORDER BY application_id DESC
        """

        cursor.execute(query, (student_id,))

        applications = cursor.fetchall()

        return applications

    except mysql.connector.Error:
        st.error("Unable to fetch applications.")
        return None

    finally:
        connection.close()


# 2. ADD APPLICATION
def add_application(
    student_id,
    company_name,
    job_role,
    application_date,
    package_or_stipend,
    status,
    job_description=None,
    application_deadline=None,
    application_link=None,
    interview_date=None,
    notes=None
):

    connection = get_connection()

    if connection is None:
        return False

    try:
        cursor = connection.cursor()

        query = """
            INSERT INTO job_applications
            (
                student_id,
                company_name,
                job_role,
                application_date,
                package_or_stipend,
                status,
                job_description,
                application_deadline,
                application_link,
                interview_date,
                notes
            )
            VALUES (
                %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s
            )
        """

        values = (
            student_id,
            company_name,
            job_role,
            application_date,
            package_or_stipend,
            status,
            job_description,
            application_deadline,
            application_link,
            interview_date,
            notes
        )

        cursor.execute(query, values)
        connection.commit()

        return True

    except mysql.connector.Error:
        connection.rollback()
        st.error("Unable to add application.")
        return False

    finally:
        connection.close()


# 3. UPDATE APPLICATION STATUS
def update_application_status(
    application_id,
    student_id,
    status
):

    connection = get_connection()

    if connection is None:
        return None

    try:
        cursor = connection.cursor()

        query = """
            UPDATE job_applications
            SET status = %s
            WHERE application_id = %s
            AND student_id = %s
        """

        values = (
            status,
            application_id,
            student_id
        )

        cursor.execute(query, values)

        updated = cursor.rowcount

        connection.commit()

        return updated

    except mysql.connector.Error:
        connection.rollback()
        st.error("Unable to update application status.")
        return None

    finally:
        connection.close()


# 4. DELETE APPLICATION
def delete_application(application_id, student_id):

    connection = get_connection()

    if connection is None:
        return None

    try:
        cursor = connection.cursor()

        query = """
            DELETE FROM job_applications
            WHERE application_id = %s
            AND student_id = %s
        """

        cursor.execute(
            query,
            (application_id, student_id)
        )

        deleted = cursor.rowcount

        connection.commit()

        return deleted

    except mysql.connector.Error:
        connection.rollback()
        st.error("Unable to delete application.")
        return None

    finally:
        connection.close()


# 5. EDIT COMPLETE APPLICATION
def edit_application(
    application_id,
    student_id,
    company_name,
    job_role,
    job_description,
    application_date,
    application_deadline,
    application_link,
    package_or_stipend,
    status,
    interview_date,
    notes
):

    connection = get_connection()

    if connection is None:
        return None

    try:
        cursor = connection.cursor()

        query = """
            UPDATE job_applications
            SET company_name = %s,
                job_role = %s,
                job_description = %s,
                application_date = %s,
                application_deadline = %s,
                application_link = %s,
                package_or_stipend = %s,
                status = %s,
                interview_date = %s,
                notes = %s
            WHERE application_id = %s
            AND student_id = %s
        """

        values = (
            company_name,
            job_role,
            job_description,
            application_date,
            application_deadline,
            application_link,
            package_or_stipend,
            status,
            interview_date,
            notes,
            application_id,
            student_id
        )

        cursor.execute(query, values)

        updated = cursor.rowcount

        connection.commit()

        return updated

    except mysql.connector.Error:
        connection.rollback()
        st.error("Unable to edit application.")
        return None

    finally:
        connection.close()
# 6. GET ALL AVAILABLE SKILLS
def get_skills():

    connection = get_connection()

    if connection is None:
        return None

    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT skill_id, skill_name
            FROM skills
            ORDER BY skill_name ASC
        """

        cursor.execute(query)

        return cursor.fetchall()

    except mysql.connector.Error:
        st.error("Unable to fetch skills.")
        return None

    finally:
        connection.close()


# 7. GET REQUIRED SKILLS FOR A JOB
def get_job_skills(application_id, student_id):

    connection = get_connection()

    if connection is None:
        return None

    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT s.skill_id, s.skill_name
            FROM job_skills AS js

            JOIN skills AS s
            ON js.skill_id = s.skill_id

            JOIN job_applications AS j
            ON js.application_id = j.application_id

            WHERE js.application_id = %s
            AND j.student_id = %s

            ORDER BY s.skill_name ASC
        """

        cursor.execute(
            query,
            (application_id, student_id)
        )

        return cursor.fetchall()

    except mysql.connector.Error:
        st.error("Unable to fetch required skills.")
        return None

    finally:
        connection.close()        
# 8. SAVE REQUIRED JOB SKILLS
def save_job_skills(application_id, student_id, skill_ids):

    connection = get_connection()

    if connection is None:
        return False

    try:
        cursor = connection.cursor()

        # Verify application ownership
        cursor.execute(
            """
            SELECT application_id
            FROM job_applications
            WHERE application_id = %s
            AND student_id = %s
            FOR UPDATE
            """,
            (application_id, student_id)
        )

        if cursor.fetchone() is None:
            connection.rollback()
            st.error("Application not found.")
            return False

        # Remove previous skill mappings
        cursor.execute(
            """
            DELETE FROM job_skills
            WHERE application_id = %s
            """,
            (application_id,)
        )

        # Insert selected skills
        if skill_ids:

            query = """
                INSERT INTO job_skills
                (application_id, skill_id)
                VALUES (%s, %s)
            """

            values = [
                (application_id, skill_id)
                for skill_id in set(skill_ids)
            ]

            cursor.executemany(query, values)

        connection.commit()
        return True

    except mysql.connector.Error:
        connection.rollback()
        st.error("Unable to save required skills.")
        return False

    finally:
        connection.close()
# 9. GET STUDENT PROFILE
def get_student_profile(student_id):

    connection = get_connection()

    if connection is None:
        return None

    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT student_id,
                   name,
                   degree,
                   specialization,
                   graduation_year,
                   cgpa
            FROM students
            WHERE student_id = %s
        """

        cursor.execute(query, (student_id,))

        return cursor.fetchone()

    except mysql.connector.Error:
        st.error("Unable to fetch student profile.")
        return None

    finally:
        connection.close()


# 10. GET STUDENT SKILLS
def get_student_skills(student_id):

    connection = get_connection()

    if connection is None:
        return None

    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT s.skill_id, s.skill_name
            FROM student_skills AS ss
            JOIN skills AS s
            ON ss.skill_id = s.skill_id
            WHERE ss.student_id = %s
            ORDER BY s.skill_name ASC
        """

        cursor.execute(query, (student_id,))

        return cursor.fetchall()

    except mysql.connector.Error:
        st.error("Unable to fetch student skills.")
        return None

    finally:
        connection.close()


# 11. GET TARGET JOB ROLES
def get_target_roles(student_id):

    connection = get_connection()

    if connection is None:
        return None

    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT role_id, role_name
            FROM student_target_roles
            WHERE student_id = %s
            ORDER BY role_name ASC
        """

        cursor.execute(query, (student_id,))

        return cursor.fetchall()

    except mysql.connector.Error:
        st.error("Unable to fetch target roles.")
        return None

    finally:
        connection.close()                
# 12. UPDATE STUDENT PROFILE
def update_student_profile(
    student_id,
    name,
    degree,
    specialization,
    graduation_year,
    cgpa
):

    if not name.strip() or not degree.strip() or not specialization.strip():
        st.warning("Please fill all required fields.")
        return False

    if not 0 <= cgpa <= 10:
        st.warning("CGPA must be between 0 and 10.")
        return False

    connection = get_connection()

    if connection is None:
        return False

    try:
        cursor = connection.cursor()

        query = """
            UPDATE students
            SET name = %s,
                degree = %s,
                specialization = %s,
                graduation_year = %s,
                cgpa = %s
            WHERE student_id = %s
        """

        values = (
            name.strip(),
            degree.strip(),
            specialization.strip(),
            graduation_year,
            cgpa,
            student_id
        )

        cursor.execute(query, values)

        connection.commit()

        return True

    except mysql.connector.Error:
        connection.rollback()
        st.error("Unable to update student profile.")
        return False

    finally:
        connection.close()        
# 13. UPDATE STUDENT SKILLS
def update_student_skills(student_id, skill_ids):

    connection = get_connection()

    if connection is None:
        return False

    try:
        cursor = connection.cursor()

        # Remove previous skill mappings
        cursor.execute(
            """
            DELETE FROM student_skills
            WHERE student_id = %s
            """,
            (student_id,)
        )

        # Insert updated skills
        if skill_ids:

            query = """
                INSERT INTO student_skills
                (student_id, skill_id)
                VALUES (%s, %s)
            """

            values = [
                (student_id, skill_id)
                for skill_id in set(skill_ids)
            ]

            cursor.executemany(query, values)

        connection.commit()

        return True

    except mysql.connector.Error:
        connection.rollback()
        st.error("Unable to update student skills.")
        return False

    finally:
        connection.close()


# 14. UPDATE TARGET JOB ROLES
def update_target_roles(student_id, roles):

    # Remove empty and duplicate roles
    cleaned_roles = {}

    for role in roles:

        role = role.strip()

        if role:
            cleaned_roles[role.casefold()] = role

    if any(len(role) > 150 for role in cleaned_roles.values()):
        st.warning("Role name cannot exceed 150 characters.")
        return False

    connection = get_connection()

    if connection is None:
        return False

    try:
        cursor = connection.cursor()

        # Remove previous target roles
        cursor.execute(
            """
            DELETE FROM student_target_roles
            WHERE student_id = %s
            """,
            (student_id,)
        )

        # Insert updated target roles
        if cleaned_roles:

            query = """
                INSERT INTO student_target_roles
                (student_id, role_name)
                VALUES (%s, %s)
            """

            values = [
                (student_id, role)
                for role in cleaned_roles.values()
            ]

            cursor.executemany(query, values)

        connection.commit()

        return True

    except mysql.connector.Error:
        connection.rollback()
        st.error("Unable to update target roles.")
        return False

    finally:
        connection.close()        