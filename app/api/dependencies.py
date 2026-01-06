from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from jose import JWTError

from app.database import get_db
from app.crud import SessionCRUD, UserCRUD
from app.core.security import decode_token
from app.core.permissions import has_permission
from app.models import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


# ========== АУТЕНТИФИКАЦИЯ ==========

async def get_current_user(
        token: str = Depends(oauth2_scheme),
        db: Session = Depends(get_db)
) -> User:
    """
    Получает текущего пользователя по JWT токену.

    Проверяет:
    1. Валидность JWT токена
    2. Наличие активной сессии в БД
    3. Активность пользователя

    Возвращает 401 если пользователь не аутентифицирован.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Не удалось подтвердить учетные данные",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        # Декодируем JWT токен
        payload = decode_token(token)
        if payload is None:
            raise credentials_exception

        user_id = payload.get("user_id")
        email = payload.get("sub")

        if user_id is None or email is None:
            raise credentials_exception

    except JWTError:
        raise credentials_exception

    # Проверяем наличие активной сессии в БД
    session = SessionCRUD.get_session_by_token(db, token)
    if not session:
        raise credentials_exception

    # Получаем пользователя
    user = UserCRUD.get_user(db, user_id=user_id)
    if user is None:
        raise credentials_exception

    # Проверяем активность пользователя (мягкое удаление)
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь не активен"
        )

    return user


# ========== АВТОРИЗАЦИЯ (ПРОВЕРКА ПРАВ) ==========

def require_permission(resource: str, action: str):
    """
    Dependency для проверки прав доступа к endpoint

    Пример использования:
    @router.get("/products", dependencies=[Depends(require_permission("products", "read"))])
    """

    def dependency(
            current_user: User = Depends(get_current_user),
            db: Session = Depends(get_db)
    ) -> User:
        # Проверяем права
        if not has_permission(db, current_user.id, resource, action):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Недостаточно прав. Требуется: {action}:{resource}"
            )

        return current_user

    return dependency


def require_admin(current_user: User = Depends(get_current_user)):
    """
    Только для администраторов
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Требуются права администратора"
        )
    return current_user