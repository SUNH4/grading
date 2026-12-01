import pandas as pd

from grading import attendance_points, calculate_grades, load_source


def test_attendance_points_follow_absence_bands():
    assert [attendance_points(n) for n in [0, 1, 2, 3, 4, 5, 6, 20]] == [10, 10, 8, 8, 6, 6, 0, 0]


def test_calculate_grades_excludes_mandatory_f_students_from_curve_and_keeps_ties():
    data = pd.DataFrame(
        {
            "sid": [f"00{i}" for i in range(1, 11)],
            "name": [f"Student {i}" for i in range(10)],
            "dept": ["CS"] * 10,
            "mid": [40, 40, 39, 39, 37, 36, 35, 34, 33, 32],
            "fin": [40, 40, 39, 39, 37, 36, 35, 34, 33, 32],
            "absent": [0] * 9 + [6],
            "hw": [10] * 9 + [10],
        }
    )
    result = calculate_grades(data)
    assert result.loc[0, "sid"] == "001"
    assert result.loc[0, "rank"] == result.loc[1, "rank"] == 1
    assert result.loc[0, "grade"] == result.loc[1, "grade"] == "A"
    assert result.loc[4, "grade"] == "B"
    assert result.loc[8, "grade"] == "C"
    assert result.loc[9, "grade"] == "F"


def test_load_source_preserves_leading_zero_student_ids(tmp_path):
    source = tmp_path / "students.csv"
    source.write_text(
        "sid,name,dept,mid,fin,absent,hw\n00123,Kim,Math,30,35,1,9\n",
        encoding="utf-8",
    )
    data = load_source(source)
    assert data.loc[0, "sid"] == "00123"
    assert data.loc[0, "name"] == "Kim"
