from sqlalchemy import Table, Column, Integer, ForeignKey
from app.database import Base

# Таблица связи многие-ко-многим для пользователей и ролей
user_roles = Table(
    'user_roles',
    Base.metadata,
    Column('user_id', Integer, ForeignKey('users.id'), primary_key=True),
    Column('role_id', Integer, ForeignKey('roles.id'), primary_key=True)
)