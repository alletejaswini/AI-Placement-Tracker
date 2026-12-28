import hashlib
import mysql.connector
import streamlit as st

from database.connection import get_connection


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def register_student(name, email, password, degree, specialization, graduation_year, cgpa):
    connection = get_connection()
    if connection is None:
        return False, "Database connection failed."

    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT student_id FROM students WHERE email = %s",
            (email,)
        )
        if cursor.fetchone():
            return False, "An account with this email already exists."

        password_hash = hash_password(password)
        cursor.execute(
            """
            INSERT INTO students
            (name, email, password_hash, degree, specialization, graduation_year, cgpa)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (name, email, password_hash, degree, specialization, graduation_year, cgpa)
        )
        connection.commit()
        return True, "Account created successfully. Please log in."

    except mysql.connector.Error as err:
        return False, f"Database error: {err}"

    finally:
        connection.close()


def login_student(email, password):
    connection = get_connection()
    if connection is None:
        return None, "Database connection failed."

    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT student_id, name, email, degree, specialization, graduation_year, cgpa, password_hash
            FROM students
            WHERE email = %s
            """,
            (email,)
        )
        student = cursor.fetchone()

        if not student:
            return None, "No account found with this email."

        if student["password_hash"] != hash_password(password):
            return None, "Incorrect password."

        return student, "Login successful."

    except mysql.connector.Error as err:
        return None, f"Database error: {err}"

    finally:
        connection.close()
        