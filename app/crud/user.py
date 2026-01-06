from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import Optional, List
from datetime import datetime, timedelta
import secrets

from app.models import User, UserSession, Role
from app.schemas.user import UserCreate, UserUpdate
from app.core.security import verify_password, get_password_hash, create_access_token


# CRUD операции для пользователей
class UserCRUD:
    @staticmethod
    def get_user(db: Session, user_id: int) -> Optional[User]:
        return db.query(User).filter(User.id == user_id).first()

    @staticmethod
    def get_user_by_email(db: Session, email: str) -> Optional[User]:
        return db.query(User).filter(User.email == email).first()

    @staticmethod
    def get_users(db: Session, skip: int = 0, limit: int = 100) -> List[User]:
        return db.query(User).offset(skip).limit(limit).all()

    @staticmethod
    def create_user(db: Session, user_data: UserCreate) -> User:
        # Проверяем, не существует ли уже пользователь с таким email
        existing_user = UserCRUD.get_user_by_email(db, user_data.email)
        if existing_user:
            raise ValueError("Пользователь с таким email уже существует")

        # Создаем пользователя
        db_user = User(
            email=user_data.email,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            middle_name=user_data.middle_name,
            hashed_password=get_password_hash(user_data.password)
        )

        db.add(db_user)
        db.commit()
        db.refresh(db_user)

        # Назначаем роль "user" по умолчанию
        user_role = db.query(Role).filter(Role.name == "user").first()
        if user_role:
            db_user.roles.append(user_role)
            db.commit()

        return db_user

    @staticmethod
    def update_user(db: Session, user_id: int, user_update: UserUpdate, current_password: Optional[str] = None) -> \
    Optional[User]:
        db_user = UserCRUD.get_user(db, user_id)
        if not db_user:
            return None

        update_data = user_update.model_dump(exclude_unset=True, exclude_none=True)

        # Если меняем email, проверяем текущий пароль
        if 'email' in update_data and update_data['email'] != db_user.email:
            if not current_password:
                raise ValueError("Для изменения email требуется текущий пароль")
            if not verify_password(current_password, db_user.hashed_password):
                raise ValueError("Неверный текущий пароль")

        # Если меняем пароль
        if 'new_password' in update_data and update_data['new_password']:
            if not current_password:
                raise ValueError("Для изменения пароля требуется текущий пароль")
            if not verify_password(current_password, db_user.hashed_password):
                raise ValueError("Неверный текущий пароль")
            db_user.hashed_password = get_password_hash(update_data['new_password'])
            del update_data['new_password']

        # Удаляем поля, которые обработали отдельно
        if 'current_password' in update_data:
            del update_data['current_password']

        # Обновляем остальные поля
        for field, value in update_data.items():
            setattr(db_user, field, value)

        db.commit()
        db.refresh(db_user)
        return db_user

    @staticmethod
    def soft_delete_user(db: Session, user_id: int) -> Optional[User]:
        db_user = UserCRUD.get_user(db, user_id)
        if not db_user:
            return None

        # Мягкое удаление
        db_user.is_active = False
        db_user.deleted_at = datetime.utcnow()

        # Деактивируем все сессии пользователя
        for session in db_user.sessions:
            session.is_active = False

        db.commit()
        return db_user

    @staticmethod
    def authenticate_user(db: Session, email: str, password: str) -> Optional[User]:
        user = UserCRUD.get_user_by_email(db, email)
        if not user:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        if not user.is_active:
            return None
        return user


# CRUD операции для сессий
class SessionCRUD:
    @staticmethod
    def create_session(db: Session, user_id: int, token: Optional[str] = None) -> UserSession:
        if not token:
            token = secrets.token_hex(32)

        expires_at = datetime.utcnow() + timedelta(minutes=30)

        db_session = UserSession(
            user_id=user_id,
            token=token,
            expires_at=expires_at,
            is_active=True
        )

        db.add(db_session)
        db.commit()
        db.refresh(db_session)
        return db_session

    @staticmethod
    def get_session_by_token(db: Session, token: str) -> Optional[UserSession]:
        return db.query(UserSession).filter(
            UserSession.token == token,
            UserSession.is_active == True,
            UserSession.expires_at > datetime.utcnow()
        ).first()

    @staticmethod
    def deactivate_session(db: Session, token: str) -> bool:
        session = SessionCRUD.get_session_by_token(db, token)
        if not session:
            return False

        session.is_active = False
        db.commit()
        return True

    @staticmethod
    def deactivate_all_user_sessions(db: Session, user_id: int) -> int:
        sessions = db.query(UserSession).filter(
            UserSession.user_id == user_id,
            UserSession.is_active == True
        ).all()

        count = 0
        for session in sessions:
            session.is_active = False
            count += 1

        if count > 0:
            db.commit()

        return count