from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.exc import OperationalError, ProgrammingError

from core.config import settings


def _ensure_database():
    """确保 vardetect 数据库存在（启动时调用）"""
    try:
        url = (
            f"postgresql+psycopg2://{settings.DB_USER}:{settings.DB_PASSWORD}"
            f"@{settings.DB_HOST}:{settings.DB_PORT}/postgres"
        )
        engine = create_engine(url, isolation_level="AUTOCOMMIT")
        with engine.connect() as conn:
            result = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :dbname"),
                {"dbname": settings.DB_NAME},
            )
            if not result.fetchone():
                conn.execute(text(f'CREATE DATABASE "{settings.DB_NAME}"'))
                print(f"[db] 数据库 \"{settings.DB_NAME}\" 已创建")
            else:
                print(f"[db] 数据库 \"{settings.DB_NAME}\" 已存在")
        engine.dispose()
        return True
    except OperationalError as e:
        print(f"[db] ⚠️ 无法连接 PostgreSQL: {e}")
        print(f"[db]    请确认 PostgreSQL 已启动，且连接信息正确")
        print(f"[db]    当前配置: host={settings.DB_HOST} port={settings.DB_PORT} user={settings.DB_USER}")
        return False
    except Exception as e:
        print(f"[db] ⚠️ 数据库初始化异常: {e}")
        return False


def _create_engine():
    """创建主引擎"""
    url = (
        f"postgresql+psycopg2://{settings.DB_USER}:{settings.DB_PASSWORD}"
        f"@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
    )
    return create_engine(url, pool_pre_ping=True)


# ---- 惰性初始化：首次使用时才连接 ----
_engine = None
_SessionLocal = None
Base = declarative_base()


def get_engine():
    global _engine
    if _engine is None:
        _engine = _create_engine()
    return _engine


def get_session_local():
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=get_engine())
    return _SessionLocal


def check_db_health() -> dict:
    """健康检查：返回数据库连接状态"""
    try:
        sess = get_session_local()()
        sess.execute(text("SELECT 1"))
        sess.close()
        return {"status": "ok", "message": "数据库连接正常"}
    except OperationalError as e:
        return {"status": "error", "message": f"数据库连接失败: {e}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def get_db():
    """FastAPI 依赖：获取数据库会话"""
    db = get_session_local()()
    try:
        yield db
    finally:
        db.close()
