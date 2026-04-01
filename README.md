# ETF 투자 전략 백테스팅

코스피 ETF 대상 다양한 투자 전략의 누적 수익률을 비교하는 웹앱입니다.

## 지원 전략

| 전략 | 설명 |
|------|------|
| DCA Weekly | 매주 월요일 정액 적립 |
| DCA Monthly | 매월 말일 정액 적립 |
| Lump Sum | 연 1회 일괄 투자 |
| Dip Buying | 하락 시 추가 매수 |
| Momentum | 이동평균 기반 추세 추종 |
| Value Averaging | 목표 가치 기반 적립 |

## 설치 및 실행

```bash
# 의존성 설치
pip install -r requirements.txt

# 실행
streamlit run app.py
```

## 기술 스택

- Python 3.10+
- Streamlit (UI)
- Plotly (인터랙티브 그래프)
- yfinance (가격 데이터)
- pandas (데이터 처리)

## 프로젝트 구조

```
├── app.py                 # 메인 앱
├── config/settings.py     # ETF 목록, 상수
├── data/loader.py         # yfinance 데이터 로딩
├── strategies/            # 투자 전략 (Strategy 패턴)
├── engine/                # 백테스트 엔진
├── ui/                    # Streamlit UI 컴포넌트
└── utils/                 # 거래일 보정, 포맷팅
```
