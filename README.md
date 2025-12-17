# 할까말까 결정 룰렛

간단한 결정 도우미 앱입니다. 고민을 입력하면 룰렛이 돌아가며 "할까" 또는 "말까"를 결정해줍니다.

## 기술 스택

- **Backend**: FastAPI, Python 3.11+
- **Database**: MySQL 8.0+
- **ORM**: SQLAlchemy 2.0+
- **Frontend**: HTML, CSS, JavaScript (Chart.js)

## 설치 및 실행

### 1. 의존성 설치

```bash
pip install -r requirements.txt
```

### 2. MySQL 데이터베이스 설정

```bash
# MySQL 접속
mysql -u root -p

# 스키마 실행
mysql -u root -p < schema.sql
```

또는 MySQL 클라이언트에서 직접 실행:

```sql
source schema.sql
```

### 3. 환경 변수 설정

`.env` 파일이 이미 생성되어 있습니다. MySQL 비밀번호를 실제 값으로 수정하세요:

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password  # 여기를 실제 MySQL 비밀번호로 변경
DB_NAME=decision_roulette
```

또는 `.env` 파일을 직접 열어서 `DB_PASSWORD` 값을 수정하세요.

### 4. 서버 실행

```bash
python main.py
```

또는

```bash
uvicorn main:app --reload --port 8000
```

### 5. 브라우저에서 접속

- 메인 페이지: http://localhost:8000
- API 문서: http://localhost:8000/docs

## 데이터베이스 구조

### Users 테이블

- `id`: 기본키 (AUTO_INCREMENT)
- `email`: 이메일 (UNIQUE)
- `password_hash`: 비밀번호 해시
- `role`: 역할 (user/admin)

### Decisions 테이블

- `id`: 기본키 (AUTO_INCREMENT)
- `user_id`: 외래키 (users.id 참조)
- `title`: 고민 제목
- `context`: 고민 상황/메모
- `result`: 룰렛 결과 (do/dont)
- `quote`: 격려 문장
- `regret_level`: 후회 정도 (0-10)
- `mood_before`: 기분 전 (-5 ~ +5)
- `mood_after`: 기분 후 (-5 ~ +5)
- `spin_count`: 룰렛 돌린 횟수

## API 엔드포인트

- `POST /spin` - 룰렛 돌리기
- `POST /confirm` - 결정 확정 및 저장
- `GET /stats` - 통계 보기
- `GET /stats/graph` - 그래프 데이터
- `GET /decisions` - 모든 결정 이력

## 보안 기능

- SQL Injection 방지: 입력값 검증
- 비밀번호 해시: bcrypt (로그인 구현 시)
- JWT 토큰: 인증 (로그인 구현 시)

## 프로젝트 구조

```
decision-roulette/
├── main.py              # FastAPI 앱
├── models.py            # SQLAlchemy 모델
├── database.py          # DB 연결 설정
├── schema.sql           # MySQL 스키마
├── requirements.txt     # Python 패키지
├── .env.example         # 환경 변수 예시
└── static/
    ├── index.html       # 메인 페이지
    └── confirm.html     # 결정 확인 페이지
```
