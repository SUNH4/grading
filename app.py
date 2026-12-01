"""Streamlit dashboard for student grades."""

import sqlite3

import pandas as pd
import streamlit as st

from grading import DB_PATH, calculate_grades, initialize_database, load_source, save_grades

st.set_page_config(page_title="STAT2030 성적 조회", page_icon="📊", layout="wide")
st.title("STAT2030 성적 대시보드")
st.caption("학번과 이름을 입력해 개인 성적을 확인하세요.")

initialize_database()

DEFAULT_SOURCE = DB_PATH.parent / "data" / "scr.csv"
with sqlite3.connect(DB_PATH) as connection:
    current_count = connection.execute("SELECT COUNT(*) FROM grades").fetchone()[0]
if current_count == 0 and DEFAULT_SOURCE.exists():
    save_grades(calculate_grades(load_source(DEFAULT_SOURCE)))


def load_grades() -> pd.DataFrame:
    with sqlite3.connect(DB_PATH) as connection:
        return pd.read_sql_query("SELECT * FROM grades", connection)


@st.dialog("성적 파일 등록")
def upload_dialog():
    uploaded = st.file_uploader(
        "CSV 또는 Excel 파일 (.csv, .xlsx, .xlsm, .xls)",
        type=["csv", "xlsx", "xlsm", "xls"],
    )
    if uploaded is None:
        st.info("파일을 선택하면 성적을 계산해 데이터베이스에 저장합니다.")
        return
    temporary_path = DB_PATH.parent / f".upload{uploaded.name[uploaded.name.rfind('.'):]}"
    try:
        temporary_path.write_bytes(uploaded.getvalue())
        calculated = calculate_grades(load_source(temporary_path))
        save_grades(calculated)
        st.success(f"{len(calculated)}명의 성적을 저장했습니다.")
        st.rerun()
    except Exception as error:
        st.error(f"파일을 처리하지 못했습니다: {error}")
    finally:
        temporary_path.unlink(missing_ok=True)


grades = load_grades()
if grades.empty:
    st.info("아직 등록된 성적 데이터가 없습니다. 성적 파일을 등록하거나 아래 경로에 데이터를 준비하세요.")
    st.code(str(DB_PATH.parent / "data" / "scr.csv"))
    st.write("필수 컬럼: sid, name, dept, mid, fin, absent, hw")
    if st.button("성적 파일 등록", type="primary"):
        upload_dialog()
else:
    left, right = st.columns(2)
    with left:
        grade_counts = grades["grade"].value_counts().reindex(["A", "B", "C", "F"], fill_value=0)
        st.subheader("등급별 학생 수")
        st.bar_chart(grade_counts)
    with right:
        st.subheader("총점 분포")
        st.bar_chart(
            grades["total"].value_counts(bins=10, sort=False).sort_index().rename_axis("총점 구간").to_frame("학생 수")
        )

    st.subheader("개별 성적 조회")
    with st.form("lookup_form"):
        sid = st.text_input("학번", key="sid_input")
        name = st.text_input("이름", key="name_input")
        submitted = st.form_submit_button("조회")

    if submitted:
        with sqlite3.connect(DB_PATH) as connection:
            match = pd.read_sql_query(
                "SELECT sid, name, mid, fin, att, hw, total, rank, grade FROM grades WHERE sid = ? AND name = ?",
                connection,
                params=(sid.strip(), name.strip()),
            )
        if match.empty:
            st.session_state["lookup_result"] = None
            st.error("학번과 이름이 모두 일치하는 학생을 찾지 못했습니다.")
        else:
            st.session_state["lookup_result"] = match.iloc[0].to_dict()

    result = st.session_state.get("lookup_result")
    if result:
        st.markdown("### 조회 결과")
        st.dataframe(
            pd.DataFrame(
                [{
                    "학번": result["sid"], "이름": result["name"], "중간시험": result["mid"],
                    "기말시험": result["fin"], "출석점수": result["att"], "과제점수": result["hw"],
                    "총점": result["total"], "순위": result["rank"], "등급": result["grade"],
                }]
            ),
            hide_index=True,
            use_container_width=True,
        )
        messages = {
            "A": "훌륭한 성과예요! 꾸준한 노력이 빛났습니다. 지금의 자신감을 이어가며 다음 목표에도 도전해 보세요.",
            "B": "좋은 결과를 만들었어요. 지금처럼 차근차근 노력하면 더 높은 목표에도 충분히 도달할 수 있어요.",
            "C": "한 걸음씩 성장하고 있어요. 이번 경험을 바탕으로 다음에는 더 좋은 결과를 함께 만들어 봐요.",
            "F": "이번 결과가 여러분의 가능성을 정하는 것은 아니에요. 너무 낙담하지 말고, 작은 목표부터 다시 시작해 봐요. 응원합니다!",
        }
        st.info(messages[result["grade"]])
        if st.button("조회 완료"):
            st.session_state["lookup_result"] = None
            st.session_state["sid_input"] = ""
            st.session_state["name_input"] = ""
            st.rerun()

    if st.button("다른 성적 파일 등록"):
        upload_dialog()
