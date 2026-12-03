# 서울 PM 사고 대시보드

**[서울 PM 사고 대시보드 바로 열기](https://seoul-pm-accidents.streamlit.app/)**

서울의 2019년과 2020년 개인형 이동수단(PM) 관련 사고를 시간대, 사고 유형, 충돌 상대, 특수사고별로 비교합니다. 충돌 상대 화면에서는 사고 기록상 PM의 가해 측·피해 측을 선택할 수 있습니다.

## 배포

1. 이 폴더의 파일 네 개를 GitHub 저장소에 올립니다.
2. [Streamlit Community Cloud](https://share.streamlit.io/)에 로그인해 **Create app**을 선택합니다.
3. GitHub 저장소와 브랜치를 선택하고, **Main file path**에 `app.py`를 입력한 뒤 **Deploy**를 선택합니다.

공개 범위는 배포 전에 저장소와 앱 설정에서 확인할 수 있습니다. `stats.json`에는 화면에 표시하는 데 필요한 사고 건수와 인명피해 집계가 있습니다.

## 로컬 실행

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
