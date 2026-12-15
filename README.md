# 할까말까 — 결정 룰렛과 회고 기록

**고민을 입력해 결정을 뽑고, 결과·기분·후회 정도를 기록하는 웹 앱입니다.**

## 해결하려는 문제와 접근

| 문제 | 구현 방식 |
| --- | --- |
| 작은 고민을 반복해서 미루는 상황 | 할까/말까 룰렛과 주제별 문구 제공 |
| 결정 결과를 돌아보기 어려움 | 결정 확정 시 맥락·기분·후회 정도를 DB에 저장하고 통계 조회 |

## 기술 스택

Python · FastAPI · Pydantic · MySQL · PyMySQL · python-jose · passlib/bcrypt · HTML/CSS/JavaScript · Chart.js

## 주요 기능과 코드

- `main.py`: 룰렛·확정·통계·가입·로그인 API
- `database.py`: PyMySQL 연결과 트랜잭션 관리
- `security.py`, `deps.py`: 비밀번호 해시·JWT·인증 의존성
- `schema.sql`: 사용자 및 결정 테이블
- `static/`: 룰렛·확정·로그인 화면

현재 DB 접근은 PyMySQL SQL 실행 방식입니다. `models.py`가 있어도 실제 요청 흐름을 SQLAlchemy ORM 기반으로 설명하지 않습니다.

## 실행 방법

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install email-validator
mysql -u root -p < schema.sql
uvicorn main:app --reload --port 8000
```

로컬 `.env`를 만들고 `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `SECRET_KEY`를 설정합니다. 화면은 `http://localhost:8000`, API 문서는 `/docs`입니다.

## 현재 구현 범위

가입·로그인 코드는 구현되어 있습니다. 다만 결정 저장·통계의 사용자별 접근 제어와 게스트 처리, 입력 범위 검증은 별도 보완이 필요합니다. 문자열 차단만으로 SQL Injection 방지가 보장되지는 않으며 매개변수화된 SQL 사용과 함께 검토해야 합니다. email-validator는 현재 requirements에 빠져 있습니다.
