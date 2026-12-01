"""Grade calculation and source-file handling."""

from pathlib import Path
import sqlite3

import pandas as pd

REQUIRED_COLUMNS = ["sid", "name", "dept", "mid", "fin", "absent", "hw"]
DB_PATH = Path(__file__).with_name("stat2030.db")


def attendance_points(absent: int | float) -> int:
    """Return the attendance score for an absence count."""
    if absent <= 1:
        return 10
    if absent <= 3:
        return 8
    if absent <= 5:
        return 6
    return 0


def load_source(path: str | Path) -> pd.DataFrame:
    """Load a CSV or Excel file, preserving student IDs as strings."""
    source = Path(path)
    suffix = source.suffix.lower()
    if suffix == ".csv":
        data = pd.read_csv(source, dtype={"sid": "string"})
    elif suffix in {".xlsx", ".xlsm"}:
        data = pd.read_excel(source, dtype={"sid": "string"}, engine="openpyxl")
    elif suffix == ".xls":
        data = pd.read_excel(source, dtype={"sid": "string"}, engine="xlrd")
    else:
        raise ValueError("지원 파일 형식은 .csv, .xlsx, .xlsm, .xls 입니다.")

    data.columns = data.columns.astype(str).str.strip().str.lower()
    missing = sorted(set(REQUIRED_COLUMNS) - set(data.columns))
    if missing:
        raise ValueError(f"필수 컬럼이 없습니다: {', '.join(missing)}")
    data = data[REQUIRED_COLUMNS].copy()
    data["sid"] = data["sid"].astype("string").str.strip()
    data["name"] = data["name"].astype("string").str.strip()
    for column in ["mid", "fin", "absent", "hw"]:
        data[column] = pd.to_numeric(data[column], errors="raise")
    if data[REQUIRED_COLUMNS].isna().any().any():
        raise ValueError("필수 데이터에 빈 값이 있습니다.")
    if data["sid"].duplicated().any():
        raise ValueError("중복된 학번이 있습니다.")
    if (data["mid"].lt(0) | data["mid"].gt(40)).any():
        raise ValueError("mid 점수는 0~40 범위여야 합니다.")
    if (data["fin"].lt(0) | data["fin"].gt(40)).any():
        raise ValueError("fin 점수는 0~40 범위여야 합니다.")
    if (data["hw"].lt(0) | data["hw"].gt(10)).any():
        raise ValueError("hw 점수는 0~10 범위여야 합니다.")
    if (data["absent"].lt(0) | (data["absent"] % 1 != 0)).any():
        raise ValueError("absent는 0 이상의 정수여야 합니다.")
    return data


def calculate_grades(data: pd.DataFrame) -> pd.DataFrame:
    """Add attendance, totals, competition ranks, and percentile grades.

    Forced F students (attendance or homework score zero) are excluded from
    the curve population. Percentile cutoffs use ceil(N * percentage), and
    ties at a cutoff receive the better grade.
    """
    result = data.copy()
    result["att"] = result["absent"].map(attendance_points)
    result["total"] = result["mid"] + result["fin"] + result["att"] + result["hw"]
    result["rank"] = result["total"].rank(method="min", ascending=False).astype(int)
    forced_f = result["att"].eq(0) | result["hw"].eq(0)
    eligible = result.loc[~forced_f].sort_values(
        ["total", "sid"], ascending=[False, True], kind="stable"
    )
    n = len(eligible)
    result["grade"] = "F"
    if not n:
        return result

    a_limit = max(1, (3 * n + 9) // 10)
    b_limit = max(a_limit, (7 * n + 9) // 10)
    c_limit = max(b_limit, (95 * n + 99) // 100)
    boundaries = [(a_limit, "A"), (b_limit, "B"), (c_limit, "C")]
    for position, (index, _) in enumerate(eligible.iterrows(), start=1):
        if position <= a_limit:
            grade = "A"
        elif position <= b_limit:
            grade = "B"
        elif position <= c_limit:
            grade = "C"
        else:
            grade = "F"
        result.at[index, "grade"] = grade

    # Assign each score group based on its first rank, keeping ties together.
    for boundary, grade in reversed(boundaries):
        cutoff = eligible.iloc[boundary - 1]["total"]
        result.loc[eligible.index[eligible["total"].eq(cutoff)], "grade"] = grade
    return result


def initialize_database(db_path: str | Path = DB_PATH) -> None:
    """Create the database and an empty grades table if necessary."""
    with sqlite3.connect(db_path) as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS grades (
                sid TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                dept TEXT NOT NULL,
                mid REAL NOT NULL,
                fin REAL NOT NULL,
                absent INTEGER NOT NULL,
                hw REAL NOT NULL,
                att INTEGER NOT NULL,
                total REAL NOT NULL,
                rank INTEGER NOT NULL,
                grade TEXT NOT NULL CHECK (grade IN ('A', 'B', 'C', 'F'))
            )"""
        )


def save_grades(data: pd.DataFrame, db_path: str | Path = DB_PATH) -> None:
    """Replace the database contents with a validated grade dataset."""
    initialize_database(db_path)
    columns = [*REQUIRED_COLUMNS, "att", "total", "rank", "grade"]
    with sqlite3.connect(db_path) as connection:
        connection.execute("DELETE FROM grades")
        data[columns].to_sql("grades", connection, if_exists="append", index=False)
