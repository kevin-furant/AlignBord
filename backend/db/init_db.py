from db.database import Base, get_engine, _ensure_database, check_db_health
import models.metadata
import models.user
from core.security import init_admin_user


def init_db():
    """启动时自动建表"""
    print("[init] 检查数据库连接...")

    health = check_db_health()
    if health["status"] == "error":
        print(f"[init] ❌ 数据库不可用: {health['message']}")
        print("[init]    尝试自动创建数据库...")
        ok = _ensure_database()
        if not ok:
            print("[init] ❌ 数据库初始化失败，API 以降级模式运行")
            print("[init]    请修复数据库连接后重启服务")
            return False

    Base.metadata.create_all(bind=get_engine())

    # 初始化默认 admin 账号
    from db.database import get_session_local
    db = get_session_local()()
    try:
        init_admin_user(db)
    finally:
        db.close()

    print("[init] ✅ 所有表已就绪")
    return True
