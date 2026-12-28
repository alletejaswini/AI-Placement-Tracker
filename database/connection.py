import os
from pathlib import Path
import mysql.connector
import streamlit as st
from dotenv import load_dotenv

env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path, override=True)


def get_connection():
    try:
        host = os.getenv("DB_HOST", "localhost")
        port = int(os.getenv("DB_PORT", "3306"))
        user = os.getenv("DB_USER", "root")
        password = os.getenv("DB_PASSWORD", "")
        database = os.getenv("DB_NAME", "placement_tracker")
        use_ssl = os.getenv("DB_SSL", "false").lower() == "true"

        try:
            if "DB_HOST" in st.secrets:
                host = st.secrets["DB_HOST"]
                port = int(st.secrets.get("DB_PORT", "4000"))
                user = st.secrets["DB_USER"]
                password = st.secrets["DB_PASSWORD"]
                database = st.secrets.get("DB_NAME", "placement_tracker")
                use_ssl = str(st.secrets.get("DB_SSL", "true")).lower() == "true"
        except Exception:
            pass

        config = {
            "host": host,
            "port": port,
            "user": user,
            "password": password,
            "database": database
        }

        if use_ssl:
            config["ssl_disabled"] = False
            config["ssl_verify_cert"] = False

        return mysql.connector.connect(**config)

    except Exception as err:
        st.error(f"Database connection error: {err}")
        return None