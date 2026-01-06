from pydantic import BaseModel, EmailStr, validator, Field
from typing import Optional
from datetime import datetime


# Базовые схемы
class UserBase(BaseModel):
    email: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    middle_name: Optional[str] = None

    @validator('email')
    def validate_email(cls, v):
        if '@' not in v:
            raise ValueError('Некорректный email адрес')
        return v.lower()


# Схема для регистрации
class UserCreate(UserBase):
    password: str = Field(..., min_length=6, max_length=50, description="Пароль (6-72 символа)")
    password_confirm: str = Field(..., max_length=50, description="Подтверждение пароля")

    @validator('password_confirm')
    def passwords_match(cls, v, values, **kwargs):
        if 'password' in values and v != values['password']:
            raise ValueError('Пароли не совпадают')
        return v

    @validator('password')
    def password_strength(cls, v):
        if len(v) < 6:
            raise ValueError('Пароль должен содержать минимум 6 символов')
        if len(v) > 50:
            raise ValueError('Пароль не может быть длиннее 50 символов')
        return v


# Схема для входа
class UserLogin(BaseModel):
    email: EmailStr
    password: str


# Схема для обновления пользователя
class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    middle_name: Optional[str] = None
    current_password: Optional[str] = None  # Для подтверждения при изменении email
    new_password: Optional[str] = None


# Схема для ответа (без пароля)
class UserResponse(UserBase):
    id: int
    is_active: bool
    is_superuser: bool
    created_at: datetime
    deleted_at: Optional[datetime] = None

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


# Схемы для токенов
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class TokenData(BaseModel):
    user_id: Optional[int] = None
    email: Optional[str] = None