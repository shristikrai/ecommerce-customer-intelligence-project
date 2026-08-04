# ==========================================================
# Import Required Libraries
# ==========================================================

import os
from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
import streamlit as st

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError


# ==========================================================
# Load Environment Variables
# ==========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(dotenv_path=ENV_FILE)


# ==========================================================
# Create MySQL Database Engine
# ==========================================================

@st.cache_resource
def get_database_engine():
    """
    Create and return a reusable SQLAlchemy engine.
    """

    database_user = os.getenv("MYSQL_USER")
    database_password = os.getenv("MYSQL_PASSWORD")
    database_host = os.getenv("MYSQL_HOST")
    database_port = os.getenv("MYSQL_PORT")
    database_name = os.getenv("MYSQL_DATABASE")

    # Validate credentials
    missing_variables = [
        variable_name
        for variable_name, variable_value in {
            "MYSQL_USER": database_user,
            "MYSQL_PASSWORD": database_password,
            "MYSQL_HOST": database_host,
            "MYSQL_PORT": database_port,
            "MYSQL_DATABASE": database_name,
        }.items()
        if not variable_value
    ]

    if missing_variables:
        raise ValueError(
            "Missing database variables: "
            + ", ".join(missing_variables)
        )

    # Encode password (handles special characters)
    encoded_password = quote_plus(database_password)

    connection_url = (
        f"mysql+pymysql://{database_user}:"
        f"{encoded_password}@"
        f"{database_host}:"
        f"{database_port}/"
        f"{database_name}"
    )

    return create_engine(
        connection_url,
        pool_pre_ping=True,
    )


# ==========================================================
# Execute SQL Query
# ==========================================================

@st.cache_data(ttl=600)
def load_query(query):
    """
    Execute a SQL query and return the results
    as a pandas DataFrame.
    """

    try:

        engine = get_database_engine()

        dataframe = pd.read_sql(
            query,
            con=engine
        )

        return dataframe

    except SQLAlchemyError as error:

        st.error("Unable to connect to the MySQL database.")
        st.exception(error)

        return pd.DataFrame()


# ==========================================================
# Execute Dashboard SQL File
# ==========================================================

@st.cache_data(ttl=600)
def load_dashboard_query(sql_query):
    """
    Execute dashboard SQL and return DataFrame.
    """

    return load_query(sql_query)