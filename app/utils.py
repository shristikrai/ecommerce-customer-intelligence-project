# ==========================================================
# Import Required Libraries
# ==========================================================

from pathlib import Path


# ==========================================================
# Project Folder Paths
# ==========================================================

# utils.py is located inside the app folder.
# parents[1] points to the main project folder.

PROJECT_ROOT = Path(__file__).resolve().parents[1]

SQL_FOLDER = PROJECT_ROOT / "sql"

SQL_ANALYSIS_FOLDER = SQL_FOLDER / "analysis"

SQL_DASHBOARD_FOLDER = SQL_FOLDER / "dashboard"


# ==========================================================
# Read SQL File
# ==========================================================

def read_sql_file(file_name):
    """
    Read a SQL file from the sql/analysis folder
    and return its contents as a string.

    Parameters
    ----------
    file_name : str
        Name of the SQL file, including the .sql extension.

    Returns
    -------
    str
        SQL query stored inside the file.
    """

    sql_file_path = SQL_ANALYSIS_FOLDER / file_name

    if not sql_file_path.exists():
        raise FileNotFoundError(
            f"SQL file could not be found: {sql_file_path}"
        )

    return sql_file_path.read_text(
        encoding="utf-8"
    ).strip()


# ==========================================================
# Read Dashboard SQL File
# ==========================================================

def read_dashboard_sql(file_name):
    """
    Read a SQL file from the sql/dashboard folder.

    Dashboard SQL files should contain
    one executable SQL query only.
    """

    sql_file_path = SQL_DASHBOARD_FOLDER / file_name

    if not sql_file_path.exists():
        raise FileNotFoundError(
            f"Dashboard SQL file not found: {sql_file_path}"
        )

    return sql_file_path.read_text(
        encoding="utf-8"
    ).strip()