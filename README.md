# STAT2030 Grading Dashboard

## 실행

```bash
git clone https://github.com/SUNH4/grading.git
cd grading
uv run streamlit run app.py --server.address 0.0.0.0
```

Windows 브라우저에서 http://localhost:8501 을 엽니다.

## 데이터

`data/scr.csv`를 기본 입력 경로로 안내합니다. 앱 첫 실행 시 `stat2030.db`와 빈 `grades` 테이블이 만들어집니다. CSV/Excel 파일을 화면의 등록 버튼으로 업로드할 수도 있습니다. 필수 컬럼은 `sid,name,dept,mid,fin,absent,hw`입니다. 학번은 문자열로 유지됩니다.

## 등급 기준

총점 동점은 competition rank(공동 1위면 다음 순위는 3위)로 표시합니다. 등급은 출석/과제 0점인 강제 F 학생을 제외한 인원만으로 계산합니다. 각 누적 경계는 `ceil(N × 비율)`명으로 계산하며, 경계 점수가 동점이면 같은 총점의 학생은 모두 더 높은 등급을 받으므로 실제 등급 인원 비율은 경계에서 늘어날 수 있습니다. 계산 인원 중 상위 30%는 A, 다음 누적 70%는 B, 다음 누적 95%는 C, 나머지는 F입니다. 강제 F 학생은 이 계산과 무관하게 F입니다.
