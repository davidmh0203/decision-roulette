import pymysql
import os
from dotenv import load_dotenv
from contextlib import contextmanager

load_dotenv()

# 데이터베이스 연결 정보
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", "password"),
    "database": os.getenv("DB_NAME", "decision_roulette"),
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor  # 결과를 딕셔너리로 반환
}


@contextmanager
def get_db():
    """데이터베이스 연결 컨텍스트 매니저"""
    connection = pymysql.connect(**DB_CONFIG)
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def execute_query(query: str, params: tuple = None):
    """쿼리 실행 헬퍼 함수"""
    with get_db() as db:
        with db.cursor() as cursor:
            cursor.execute(query, params)
            if query.strip().upper().startswith('SELECT'):
                return cursor.fetchall()
            return cursor.lastrowid
