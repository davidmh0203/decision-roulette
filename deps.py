"""
의존성 주입: 현재 사용자 인증
"""
from fastapi import Depends, HTTPException, status, Request
from typing import Optional
from database import get_db
from security import decode_access_token

# 기본 게스트 사용자 ID
GUEST_USER_ID = 1


def get_current_user(request: Request) -> dict:
    """현재 로그인한 사용자 정보 가져오기 - 쿠키에서 토큰 읽기, 없으면 게스트 사용자"""
    # 쿠키에서 토큰 가져오기
    token = request.cookies.get("access_token")
    
    if not token:
        # 로그인하지 않은 경우 게스트 사용자 반환
        with get_db() as db:
            with db.cursor() as cursor:
                cursor.execute("SELECT id, email, role FROM users WHERE id = %s", (GUEST_USER_ID,))
                user = cursor.fetchone()
                
                if user is None:
                    # 게스트 사용자가 없으면 생성
                    cursor.execute(
                        "INSERT INTO users (id, email, password_hash, role) VALUES (%s, %s, %s, %s)",
                        (GUEST_USER_ID, "guest@example.com", "guest_hash", "user")
                    )
                    db.commit()
                    return {
                        "id": GUEST_USER_ID,
                        "email": "guest@example.com",
                        "role": "user"
                    }
                
                return {
                    "id": user["id"],
                    "email": user["email"],
                    "role": user["role"]
                }
    
    # 토큰 검증
    payload = decode_access_token(token)
    
    if payload is None:
        # 토큰이 유효하지 않으면 게스트 사용자 반환
        with get_db() as db:
            with db.cursor() as cursor:
                cursor.execute("SELECT id, email, role FROM users WHERE id = %s", (GUEST_USER_ID,))
                user = cursor.fetchone()
                if user:
                    return {
                        "id": user["id"],
                        "email": user["email"],
                        "role": user["role"]
                    }
                return {
                    "id": GUEST_USER_ID,
                    "email": "guest@example.com",
                    "role": "user"
                }
    
    user_id: int = payload.get("sub")
    if user_id is None:
        # 토큰에 사용자 정보가 없으면 게스트 사용자 반환
        with get_db() as db:
            with db.cursor() as cursor:
                cursor.execute("SELECT id, email, role FROM users WHERE id = %s", (GUEST_USER_ID,))
                user = cursor.fetchone()
                if user:
                    return {
                        "id": user["id"],
                        "email": user["email"],
                        "role": user["role"]
                    }
                return {
                    "id": GUEST_USER_ID,
                    "email": "guest@example.com",
                    "role": "user"
                }
    
    # DB에서 사용자 확인
    with get_db() as db:
        with db.cursor() as cursor:
            cursor.execute("SELECT id, email, role FROM users WHERE id = %s", (user_id,))
            user = cursor.fetchone()
            
            if user is None:
                # 사용자를 찾을 수 없으면 게스트 사용자 반환
                cursor.execute("SELECT id, email, role FROM users WHERE id = %s", (GUEST_USER_ID,))
                guest_user = cursor.fetchone()
                if guest_user:
                    return {
                        "id": guest_user["id"],
                        "email": guest_user["email"],
                        "role": guest_user["role"]
                    }
                return {
                    "id": GUEST_USER_ID,
                    "email": "guest@example.com",
                    "role": "user"
                }
            
            return {
                "id": user["id"],
                "email": user["email"],
                "role": user["role"]
            }


def get_current_admin_user(current_user: dict = Depends(get_current_user)):
    """관리자 권한 확인"""
    if current_user["role"] != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="관리자 권한이 필요합니다"
        )
    return current_user
