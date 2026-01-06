from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta

from app.database import get_db
from app.schemas import (
    UserCreate, UserResponse, Token, UserUpdate,
    LoginResponse, LogoutResponse, RegisterResponse,
    DeleteAccountRequest
)
from app.crud import UserCRUD, SessionCRUD
from app.core.security import create_access_token, decode_token
from app.api.dependencies import get_current_user
from app.models import User

router = APIRouter(prefix="/auth", tags=["Аутентификация"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


# Регистрация нового пользователя
@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """
    Регистрация нового пользователя.

    Требования:
    - Email должен быть уникальным
    - Пароль минимум 6 символов
    - Пароли должны совпадать
    """
    try:
        user = UserCRUD.create_user(db, user_data)
        return RegisterResponse(
            message="Пользователь успешно зарегистрирован",
            user_id=user.id
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при регистрации: {str(e)}"
        )


# Вход в систему
@router.post("/login", response_model=Token)
def login(
        form_data: OAuth2PasswordRequestForm = Depends(),
        db: Session = Depends(get_db)
):
    user = UserCRUD.authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        data={"sub": user.email, "user_id": user.id}
    )

    session = SessionCRUD.create_session(db, user.id, access_token)

    user_response = {
        "id": user.id,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "middle_name": user.middle_name,
        "is_active": user.is_active,
        "is_superuser": user.is_superuser,
        "created_at": user.created_at,
    }

    return Token(
        access_token=access_token,
        token_type="bearer",
        user=user_response
    )


# Получение информации о текущем пользователе
@router.get("/me", response_model=UserResponse)
def get_current_user_info(current_user: User = Depends(get_current_user)):
    """
    Получение информации о текущем аутентифицированном пользователе.
    """
    return current_user


# Обновление профиля
@router.put("/me", response_model=UserResponse)
def update_user_info(
        user_update: UserUpdate,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    """
    Обновление информации профиля пользователя.

    При изменении email или пароля требуется текущий пароль.
    """
    try:
        current_password = None
        if user_update.current_password:
            current_password = user_update.current_password

        updated_user = UserCRUD.update_user(
            db, current_user.id, user_update, current_password
        )

        if not updated_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Пользователь не найден"
            )

        return updated_user
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


# Выход из системы
@router.post("/logout", response_model=LogoutResponse)
def logout(
        token: str = Depends(oauth2_scheme),
        db: Session = Depends(get_db)
):
    """
    Выход из системы (деактивация текущей сессии).
    """
    success = SessionCRUD.deactivate_session(db, token)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Сессия не найдена или уже деактивирована"
        )

    return LogoutResponse(message="Успешный выход из системы")


# Мягкое удаление аккаунта
@router.delete("/me", response_model=LogoutResponse)
def delete_account(
        delete_data: DeleteAccountRequest,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    """
    Мягкое удаление аккаунта пользователя.

    Требует подтверждения и проверки пароля.
    После удаления пользователь не может войти в систему.
    """
    # Проверяем подтверждение
    if not delete_data.confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Требуется подтверждение удаления аккаунта"
        )

    # Проверяем пароль
    if not UserCRUD.authenticate_user(db, current_user.email, delete_data.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный пароль"
        )

    # Выполняем мягкое удаление
    deleted_user = UserCRUD.soft_delete_user(db, current_user.id)
    if not deleted_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )

    # Деактивируем все сессии
    SessionCRUD.deactivate_all_user_sessions(db, current_user.id)

    return LogoutResponse(
        message="Аккаунт успешно удален (мягкое удаление). Вы можете восстановить его, обратившись в поддержку."
    )