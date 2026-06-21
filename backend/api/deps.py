import logging
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from jose import JWTError
import redis as redis_lib

from backend.db.database import get_db
from backend.models.user import User
from backend.utils.security import decode_token
from backend.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()
bearer_scheme = HTTPBearer()

_redis_client = None
_redis_available = None  # None=未检测, True=可用, False=不可用


def get_redis():
    global _redis_client, _redis_available
    if _redis_available is False:
        return None  # 已知不可用，直接返回 None
    if _redis_client is None:
        try:
            client = redis_lib.Redis(
                host=settings.redis_host,
                port=settings.redis_port,
                db=settings.redis_db,
                password=settings.redis_password or None,
                decode_responses=True,
                socket_connect_timeout=1,  # 1秒超时，快速失败
            )
            client.ping()  # 测试连接
            _redis_client = client
            _redis_available = True
            logger.info("Redis 连接成功")
        except Exception as e:
            _redis_available = False
            logger.warning(f"Redis 不可用，将跳过 token 黑名单功能: {e}")
            return None
    return _redis_client


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
    redis=Depends(get_redis),
) -> User:
    token = credentials.credentials
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无效的认证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # 检查令牌黑名单（Redis 不可用时跳过）
    if redis is not None:
        try:
            if redis.exists(f"blacklist:{token}"):
                raise credentials_exception
        except Exception:
            pass  # Redis 中途断开时不影响正常请求

    try:
        payload = decode_token(token)
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(User).filter(User.id == int(user_id)).first()
    if user is None:
        raise credentials_exception
    return user
