from fastapi import FastAPI, HTTPException, Depends, status, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, field_validator, EmailStr
from typing import Optional
import random
import datetime
from datetime import date, timedelta
from pathlib import Path
from database import get_db
from security import verify_password, get_password_hash, create_access_token
from deps import get_current_user, get_current_admin_user

app = FastAPI(title="할까말까 결정 룰렛")

# 게스트 사용자 ID
GUEST_USER_ID = 1

def ensure_guest_user():
    """게스트 사용자가 없으면 생성"""
    try:
        with get_db() as db:
            with db.cursor() as cursor:
                cursor.execute("SELECT id FROM users WHERE id = %s", (GUEST_USER_ID,))
                user = cursor.fetchone()
                if not user:
                    cursor.execute(
                        "INSERT INTO users (id, email, password_hash, role) VALUES (%s, %s, %s, %s)",
                        (GUEST_USER_ID, "guest@example.com", "guest_hash", "user")
                    )
                    db.commit()
                    print(f"게스트 사용자 (ID: {GUEST_USER_ID}) 생성 완료")
    except Exception as e:
        print(f"게스트 사용자 생성 중 오류: {e}")

# 앱 시작 시 게스트 사용자 확인
ensure_guest_user()

# CORS 설정 (프론트엔드에서 접근 가능하도록)
# credentials=True일 때는 특정 origin을 지정해야 함
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://0.0.0.0:8000", "http://127.0.0.1:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 정적 파일 (간단 UI)
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
STATIC_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# 임시 사용자 ID 제거 (로그인 기능 사용)

# 메모리 저장소 제거 (DB 사용)
# DECISIONS = []  # 더 이상 사용하지 않음

# 카테고리별 문구 템플릿
QUOTE_TEMPLATES = {
    "do": {
        "일반": [
            "지금이 가장 빠른 때예요!",
            "작은 시작이 큰 변화를 만듭니다",
            "도전은 성장의 시작입니다",
            "후회보다는 시도가 낫습니다",
            "지금 시작하면 내일 후회하지 않을 거예요",
            "용기를 내면 좋은 결과가 있을 거예요",
            "한 걸음씩 나아가면 됩니다",
        ],
        "과제/공부": [
            "지금 시작하면 마감 전에 여유롭게 끝낼 수 있어요",
            "조금씩이라도 시작하면 나중에 후회하지 않을 거예요",
            "지금 하면 내일은 더 편해질 거예요",
            "미루면 더 쌓여서 힘들어질 수 있어요",
            "작은 진전도 진전이에요",
        ],
        "운동/건강": [
            "몸이 원하는 걸 해주는 게 좋아요",
            "지금 움직이면 기분도 좋아질 거예요",
            "작은 운동도 쌓이면 큰 변화가 됩니다",
            "건강은 투자예요",
        ],
        "인간관계": [
            "용기를 내면 좋은 결과가 있을 거예요",
            "지금 말하지 않으면 나중에 후회할 수 있어요",
            "진심을 전하는 게 중요해요",
            "소통은 관계의 시작이에요",
        ],
        "쇼핑/구매": [
            "신중하게 생각해본 후 결정하세요",
            "정말 필요한지 다시 한번 생각해보세요",
            "하루만 더 고민해보는 것도 좋아요",
        ],
        "시간/약속": [
            "지금 바로 하면 스트레스가 줄어들어요",
            "미루면 더 힘들어질 수 있어요",
            "시간을 내는 게 중요해요",
        ],
    },
    "dont": {
        "일반": [
            "안전도 중요한 선택입니다",
            "신중한 결정이 때로는 최선입니다",
            "무리하지 않는 것도 지혜입니다",
            "준비가 더 필요할 수 있습니다",
            "다른 방법을 고려해볼 시간이 필요합니다",
            "지금은 쉬는 게 나을 수도 있어요",
            "시간을 두고 생각해보는 것도 좋아요",
        ],
        "과제/공부": [
            "지금 피곤하다면 내일 아침에 하는 게 나을 수 있어요",
            "충분히 쉬고 나서 하는 게 더 효율적일 거예요",
            "무리해서 하면 질이 떨어질 수 있어요",
        ],
        "운동/건강": [
            "몸이 피곤하면 무리하지 않는 게 좋아요",
            "휴식도 건강의 일부예요",
            "내일 다시 도전해도 늦지 않아요",
        ],
        "인간관계": [
            "감정이 격해진 상태에서는 신중하게 결정하세요",
            "시간을 두고 생각해보는 것도 좋아요",
            "차분해진 후에 다시 생각해보세요",
        ],
        "쇼핑/구매": [
            "하루만 더 생각해보고 결정하세요",
            "정말 필요한지 다시 한번 확인해보세요",
            "충동구매는 나중에 후회할 수 있어요",
        ],
    }
}


def extract_keywords(title: str, context: str = None) -> list[str]:
    """제목과 맥락에서 매칭되는 모든 카테고리 찾기"""
    text = (title + " " + (context or "")).lower()
    
    matched_categories = []
    
    # 각 카테고리별 키워드 (확장된 버전)
    category_keywords = {
        "과제/공부": [
            "과제", "공부", "숙제", "시험", "레포트", "프로젝트", 
            "학습", "공부할", "공부하", "과제할", "과제하",
            "마감", "제출", "작성", "준비", "복습", "예습"
        ],
        "운동/건강": [
            "운동", "헬스", "요가", "달리기", "건강", "다이어트",
            "헬스장", "체육관", "조깅", "수영", "등산", "걷기"
        ],
        "인간관계": [
            "만나", "연락", "사과", "고백", "친구", "사람",
            "대화", "이야기", "만날", "보고", "전화", "메시지",
            "관계", "인간", "소통"
        ],
        "쇼핑/구매": [
            "사", "구매", "주문", "쇼핑", "살까", "살지",
            "물건", "상품", "결제", "장바구니", "구매할"
        ],
        "시간/약속": [
            "약속", "시간", "늦", "일찍", "만나", "미팅",
            "일정", "스케줄", "약속할", "약속하"
        ],
    }
    
    # 매칭되는 카테고리 찾기
    for category, keywords in category_keywords.items():
        if any(kw in text for kw in keywords):
            matched_categories.append(category)
    
    return matched_categories if matched_categories else ["일반"]


def select_quote(result: str, categories: list[str]) -> str:
    """카테고리 리스트에서 문구 선택 (여러 카테고리면 섞어서)"""
    all_quotes = []
    
    # 매칭된 카테고리들의 문구를 모두 수집
    for category in categories:
        quotes = QUOTE_TEMPLATES[result].get(category, [])
        all_quotes.extend(quotes)
    
    # 매칭된 카테고리가 없거나 문구가 없으면 "일반" 사용
    if not all_quotes:
        all_quotes = QUOTE_TEMPLATES[result]["일반"]
    
    return random.choice(all_quotes)


def check_sql_injection(text: str) -> None:
    """SQL Injection 시도 차단"""
    if not text:
        return
    
    # SQL 키워드 및 특수문자 체크
    dangerous = ["'", '"', ';', '--', '/*', '*/', 'DROP', 'DELETE', 'INSERT', 'UPDATE', 'SELECT', 'UNION']
    text_upper = text.upper()
    
    for keyword in dangerous:
        if keyword in text_upper or keyword in text:
            raise HTTPException(status_code=400, detail="허용되지 않은 문자가 포함되어 있습니다")


class SpinRequest(BaseModel):
    title: str
    context: Optional[str] = None
    
    @field_validator('title', 'context')
    @classmethod
    def validate_input(cls, v):
        if v:
            check_sql_injection(v)
        return v


class ConfirmRequest(BaseModel):
    title: str
    result: str  # "do" or "dont"
    quote: str
    context: Optional[str] = None
    regret_level: Optional[int] = None  # 0-10
    mood_before: Optional[int] = None  # -5 to 5
    mood_after: Optional[int] = None  # -5 to 5
    spin_count: Optional[int] = 1  # 룰렛 돌린 횟수
    
    @field_validator('title', 'context', 'quote')
    @classmethod
    def validate_input(cls, v):
        if v:
            check_sql_injection(v)
        return v


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        if len(v) < 6:
            raise ValueError("비밀번호는 최소 6자 이상이어야 합니다")
        check_sql_injection(v)
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


@app.get("/")
def root():
    """루트에서 간단 UI 제공."""
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {
        "message": "할까말까 결정 룰렛 API",
        "endpoints": {
            "POST /spin": "결정 룰렛 돌리기",
            "POST /confirm": "결정 확정 및 저장",
            "GET /stats": "통계 보기",
            "GET /decisions": "모든 결정 이력 보기"
        }
    }


@app.get("/login-page")
def login_page():
    """로그인 페이지."""
    login_path = STATIC_DIR / "login.html"
    if login_path.exists():
        return FileResponse(login_path)
    return {"message": "Login page not found"}


@app.get("/confirm-page")
def confirm_page():
    """결정 확인 페이지."""
    confirm_path = STATIC_DIR / "confirm.html"
    if confirm_path.exists():
        return FileResponse(confirm_path)
    return {"message": "Confirm page not found"}


@app.post("/register")
def register(request: RegisterRequest, response: Response):
    """회원가입"""
    with get_db() as db:
        with db.cursor() as cursor:
            # 이메일 중복 확인
            cursor.execute("SELECT id FROM users WHERE email = %s", (request.email,))
            existing_user = cursor.fetchone()
            
            if existing_user:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="이미 등록된 이메일입니다"
                )
            
            # 비밀번호 해싱
            password_hash = get_password_hash(request.password)
            
            # 사용자 생성
            cursor.execute(
                "INSERT INTO users (email, password_hash, role) VALUES (%s, %s, %s)",
                (request.email, password_hash, "user")
            )
            user_id = cursor.lastrowid
            db.commit()
            
            # JWT 토큰 생성
            access_token = create_access_token(data={"sub": user_id})
            
            # 쿠키에 토큰 설정
            response.set_cookie(
                key="access_token",
                value=access_token,
                max_age=30 * 60,  # 30분
                httponly=True,  # XSS 공격 방지
                samesite="lax",  # CSRF 공격 방지
                secure=False  # 개발 환경에서는 False, 프로덕션에서는 True (HTTPS 필요)
            )
            
            return {
                "success": True,
                "message": "회원가입이 완료되었습니다",
                "user_id": user_id
            }


@app.post("/login")
def login(request: LoginRequest, response: Response):
    """로그인"""
    with get_db() as db:
        with db.cursor() as cursor:
            # 사용자 조회
            cursor.execute(
                "SELECT id, email, password_hash, role FROM users WHERE email = %s",
                (request.email,)
            )
            user = cursor.fetchone()
            
            if not user or not verify_password(request.password, user["password_hash"]):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="이메일 또는 비밀번호가 올바르지 않습니다",
                    headers={"WWW-Authenticate": "Bearer"},
                )
            
            # JWT 토큰 생성
            access_token = create_access_token(data={"sub": user["id"]})
            
            # 쿠키에 토큰 설정
            response.set_cookie(
                key="access_token",
                value=access_token,
                max_age=30 * 60,  # 30분
                httponly=True,  # XSS 공격 방지
                samesite="lax",  # CSRF 공격 방지
                secure=False  # 개발 환경에서는 False, 프로덕션에서는 True (HTTPS 필요)
            )
            
            return {
                "success": True,
                "message": "로그인 성공",
                "user": {
                    "id": user["id"],
                    "email": user["email"],
                    "role": user["role"]
                }
            }


@app.get("/me")
def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """현재 로그인한 사용자 정보"""
    return current_user


@app.post("/logout")
def logout(response: Response):
    """로그아웃 - 쿠키 삭제"""
    response.delete_cookie(key="access_token")
    return {"success": True, "message": "로그아웃되었습니다"}


@app.get("/admin/users")
def get_all_users(admin_user: dict = Depends(get_current_admin_user)):
    """관리자: 모든 사용자 정보 조회"""
    with get_db() as db:
        with db.cursor() as cursor:
            cursor.execute("SELECT id, email, role, created_at FROM users ORDER BY created_at DESC")
            users = cursor.fetchall()
            
            users_list = [{
                "id": u["id"],
                "email": u["email"],
                "role": u["role"],
                "created_at": u["created_at"].isoformat() if u["created_at"] else None
            } for u in users]
    
    return {
        "total": len(users_list),
        "users": users_list
    }


@app.post("/spin")
def spin_decision(request: SpinRequest):
    """
    룰렛을 돌려서 할지 말지 결정합니다.
    슬롯머신처럼 3개 아이콘이 돌아가는 효과는 프론트엔드에서 구현합니다.
    """
    # 랜덤 결정
    result = random.choice(["do", "dont"])
    
    # 키워드 기반 카테고리 찾기 (여러 개 가능)
    categories = extract_keywords(request.title, request.context)
    
    # 문구 선택
    quote = select_quote(result, categories)
    
    return {
        "result": result,
        "quote": quote,
        "title": request.title,
        "context": request.context
    }


@app.post("/confirm")
def confirm_decision(request: ConfirmRequest):
    """
    결정을 확정하고 DB에 저장합니다. (인증 불필요)
    """
    try:
        # 게스트 사용자 ID 사용
        user_id = GUEST_USER_ID
        
        with get_db() as db:
            with db.cursor() as cursor:
                # 게스트 사용자가 없으면 생성
                cursor.execute("SELECT id FROM users WHERE id = %s", (user_id,))
                user_exists = cursor.fetchone()
                if not user_exists:
                    cursor.execute(
                        "INSERT INTO users (id, email, password_hash, role) VALUES (%s, %s, %s, %s)",
                        (user_id, "guest@example.com", "guest_hash", "user")
                    )
                    db.commit()
                
                # SQL Injection 방지: 파라미터 바인딩 사용 (%s)
                query = """
                    INSERT INTO decisions 
                    (user_id, title, context, result, quote, regret_level, mood_before, mood_after, spin_count)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                cursor.execute(query, (
                    user_id,
                    request.title,
                    request.context,
                    request.result,
                    request.quote,
                    request.regret_level,
                    request.mood_before,
                    request.mood_after,
                    request.spin_count or 1
                ))
                decision_id = cursor.lastrowid
                db.commit()
                
                # 총 결정 수 조회
                cursor.execute(
                    "SELECT COUNT(*) as total FROM decisions WHERE user_id = %s",
                    (user_id,)
                )
                total = cursor.fetchone()["total"]
        
        return {
            "success": True,
            "decision_id": decision_id,
            "message": "결정이 저장되었습니다",
            "total_decisions": total
        }
    except Exception as e:
        import traceback
        error_detail = str(e)
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"결정 저장 중 오류가 발생했습니다: {error_detail}"
        )


@app.get("/stats")
def get_stats():
    """
    결정 통계를 보여줍니다. (인증 불필요)
    """
    user_id = GUEST_USER_ID
    with get_db() as db:
        with db.cursor() as cursor:
            # 전체 결정 조회
            cursor.execute(
                "SELECT * FROM decisions WHERE user_id = %s ORDER BY decided_at DESC",
                (user_id,)
            )
            decisions = cursor.fetchall()
            
            if not decisions:
                return {
                    "total": 0,
                    "do_count": 0,
                    "dont_count": 0,
                    "do_percentage": 0,
                    "dont_percentage": 0,
                    "message": "아직 결정이 없습니다"
                }
            
            # 통계 계산
            do_count = sum(1 for d in decisions if d["result"] == "do")
            dont_count = sum(1 for d in decisions if d["result"] == "dont")
            total = len(decisions)
            
            # 후회 레벨 평균
            regret_levels = [d["regret_level"] for d in decisions if d["regret_level"] is not None]
            avg_regret = sum(regret_levels) / len(regret_levels) if regret_levels else None
            
            # 기분 변화 평균
            mood_changes = []
            for d in decisions:
                if d["mood_before"] is not None and d["mood_after"] is not None:
                    mood_changes.append(d["mood_after"] - d["mood_before"])
            avg_mood_change = sum(mood_changes) / len(mood_changes) if mood_changes else None
            
            # 최근 5개 결정
            recent_decisions = decisions[:5]
            recent_list = [{
                "id": d["id"],
                "title": d["title"],
                "context": d["context"],
                "result": d["result"],
                "quote": d["quote"],
                "regret_level": d["regret_level"],
                "mood_before": d["mood_before"],
                "mood_after": d["mood_after"],
                "decided_at": d["decided_at"].isoformat() if d["decided_at"] else None
            } for d in recent_decisions]
    
    return {
        "total": total,
        "do_count": do_count,
        "dont_count": dont_count,
        "do_percentage": round(do_count / total * 100, 1),
        "dont_percentage": round(dont_count / total * 100, 1),
        "average_regret_level": round(avg_regret, 1) if avg_regret else None,
        "average_mood_change": round(avg_mood_change, 1) if avg_mood_change else None,
        "recent_decisions": recent_list
    }


@app.get("/decisions")
def get_all_decisions():
    """
    모든 결정 이력을 반환합니다. (인증 불필요)
    """
    user_id = GUEST_USER_ID
    with get_db() as db:
        with db.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM decisions WHERE user_id = %s ORDER BY decided_at DESC",
                (user_id,)
            )
            decisions = cursor.fetchall()
            
            decisions_list = [{
                "id": d["id"],
                "title": d["title"],
                "context": d["context"],
                "result": d["result"],
                "quote": d["quote"],
                "regret_level": d["regret_level"],
                "mood_before": d["mood_before"],
                "mood_after": d["mood_after"],
                "spin_count": d["spin_count"],
                "decided_at": d["decided_at"].isoformat() if d["decided_at"] else None,
                "created_at": d["created_at"].isoformat() if d["created_at"] else None
            } for d in decisions]
    
    return {
        "total": len(decisions_list),
        "decisions": decisions_list
    }


@app.get("/stats/graph")
def get_graph_data():
    """
    그래프용 데이터를 제공합니다. (인증 불필요)
    """
    user_id = GUEST_USER_ID
    with get_db() as db:
        with db.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM decisions WHERE user_id = %s ORDER BY decided_at DESC",
                (user_id,)
            )
            decisions = cursor.fetchall()
            
            if not decisions:
                return {
                    "message": "아직 결정이 없습니다",
                    "dates": [],
                    "do_counts": [],
                    "dont_counts": [],
                    "total_do": 0,
                    "total_dont": 0,
                    "regret_levels": [],
                    "regret_dates": []
                }
            
            from collections import defaultdict
            
            # 시간별 결정 수 (최근 7일)
            daily_decisions = defaultdict(lambda: {"do": 0, "dont": 0})
            
            # 후회 정도 데이터
            regret_data = []
            regret_dates = []
            
            for d in decisions:
                date_str = d["decided_at"].strftime("%Y-%m-%d") if d["decided_at"] else datetime.datetime.now().strftime("%Y-%m-%d")
                daily_decisions[date_str][d["result"]] += 1
                
                # 후회 정도가 있는 경우
                if d["regret_level"] is not None:
                    regret_data.append(d["regret_level"])
                    regret_dates.append(date_str)
            
            # 최근 7일 데이터 (날짜순 정렬)
            all_dates = sorted(daily_decisions.keys())
            dates = all_dates[-7:] if len(all_dates) > 7 else all_dates
            
            do_counts = [daily_decisions[d]["do"] for d in dates]
            dont_counts = [daily_decisions[d]["dont"] for d in dates]
            
            # 전체 통계
            total_do = sum(1 for d in decisions if d["result"] == "do")
            total_dont = sum(1 for d in decisions if d["result"] == "dont")
            
            # 평균 후회 정도
            regret_levels = [d["regret_level"] for d in decisions if d["regret_level"] is not None]
            avg_regret = sum(regret_levels) / len(regret_levels) if regret_levels else None
            
            # decisions 리스트도 반환 (프론트엔드에서 사용)
            decisions_list = []
            for d in decisions:
                decisions_list.append({
                    "id": d["id"],
                    "title": d["title"],
                    "context": d["context"],
                    "result": d["result"],
                    "quote": d["quote"],
                    "regret_level": d["regret_level"],
                    "mood_before": d["mood_before"],
                    "mood_after": d["mood_after"],
                    "spin_count": d["spin_count"],
                    "decided_at": d["decided_at"].isoformat() if d["decided_at"] else None,
                    "created_at": d["created_at"].isoformat() if d["created_at"] else None
                })
            
            return {
                "dates": dates,
                "do_counts": do_counts,
                "dont_counts": dont_counts,
                "total_do": total_do,
                "total_dont": total_dont,
                "regret_levels": regret_data[-7:] if len(regret_data) > 7 else regret_data,
                "regret_dates": regret_dates[-7:] if len(regret_dates) > 7 else regret_dates,
                "avg_regret": round(avg_regret, 1) if avg_regret else None,
                "decisions": decisions_list
            }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

