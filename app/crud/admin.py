from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional

from app.models import (
    User, Role, Resource, Permission,
    AccessRule, user_roles
)
from app.schemas.admin import (
    RoleCreate, RoleUpdate,
    PermissionCreate,
    AccessRuleCreate
)


# ========== CRUD ДЛЯ РОЛЕЙ ==========

class RoleCRUD:
    @staticmethod
    def get_role(db: Session, role_id: int) -> Optional[Role]:
        return db.query(Role).filter(Role.id == role_id).first()

    @staticmethod
    def get_role_by_name(db: Session, name: str) -> Optional[Role]:
        return db.query(Role).filter(Role.name == name).first()

    @staticmethod
    def get_roles(db: Session, skip: int = 0, limit: int = 100) -> List[Role]:
        return db.query(Role).offset(skip).limit(limit).all()

    @staticmethod
    def create_role(db: Session, role_data: RoleCreate) -> Role:
        existing = RoleCRUD.get_role_by_name(db, role_data.name)
        if existing:
            raise ValueError(f"Роль с именем '{role_data.name}' уже существует")

        db_role = Role(**role_data.model_dump())
        db.add(db_role)
        db.commit()
        db.refresh(db_role)
        return db_role

    @staticmethod
    def update_role(db: Session, role_id: int, role_update: RoleUpdate) -> Optional[Role]:
        db_role = RoleCRUD.get_role(db, role_id)
        if not db_role:
            return None

        update_data = role_update.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            setattr(db_role, field, value)

        db.commit()
        db.refresh(db_role)
        return db_role

    @staticmethod
    def delete_role(db: Session, role_id: int) -> bool:
        db_role = RoleCRUD.get_role(db, role_id)
        if not db_role:
            return False

        user_count = db.query(func.count(user_roles.c.user_id)).filter(
            user_roles.c.role_id == role_id
        ).scalar()

        if user_count > 0:
            raise ValueError(f"Нельзя удалить роль, так как {user_count} пользователей ее используют")

        db.query(AccessRule).filter(AccessRule.role_id == role_id).delete()

        db.delete(db_role)
        db.commit()
        return True


# ========== CRUD ДЛЯ РАЗРЕШЕНИЙ ==========

class PermissionCRUD:
    @staticmethod
    def get_permission(db: Session, permission_id: int) -> Optional[Permission]:
        return db.query(Permission).filter(Permission.id == permission_id).first()

    @staticmethod
    def get_permission_by_code(db: Session, code: str) -> Optional[Permission]:
        return db.query(Permission).filter(Permission.code == code).first()

    @staticmethod
    def get_permissions(db: Session, skip: int = 0, limit: int = 100) -> List[Permission]:
        return db.query(Permission).offset(skip).limit(limit).all()

    @staticmethod
    def create_permission(db: Session, permission_data: PermissionCreate) -> Permission:
        existing = PermissionCRUD.get_permission_by_code(db, permission_data.code)
        if existing:
            raise ValueError(f"Разрешение с кодом '{permission_data.code}' уже существует")

        db_permission = Permission(**permission_data.model_dump())
        db.add(db_permission)
        db.commit()
        db.refresh(db_permission)
        return db_permission


# ========== CRUD ДЛЯ РЕСУРСОВ ==========

class ResourceCRUD:
    @staticmethod
    def get_resource(db: Session, resource_id: int) -> Optional[Resource]:
        return db.query(Resource).filter(Resource.id == resource_id).first()

    @staticmethod
    def get_resource_by_code(db: Session, code: str) -> Optional[Resource]:
        return db.query(Resource).filter(Resource.code == code).first()

    @staticmethod
    def get_resources(db: Session, skip: int = 0, limit: int = 100) -> List[Resource]:
        return db.query(Resource).offset(skip).limit(limit).all()


# ========== CRUD ДЛЯ ПРАВИЛ ДОСТУПА ==========

class AccessRuleCRUD:
    @staticmethod
    def get_access_rule(db: Session, rule_id: int) -> Optional[AccessRule]:
        return db.query(AccessRule).filter(AccessRule.id == rule_id).first()

    @staticmethod
    def get_access_rules(db: Session, skip: int = 0, limit: int = 100) -> List[AccessRule]:
        return db.query(AccessRule).offset(skip).limit(limit).all()

    @staticmethod
    def create_access_rule(db: Session, rule_data: AccessRuleCreate) -> AccessRule:
        role = db.query(Role).filter(Role.id == rule_data.role_id).first()
        if not role:
            raise ValueError(f"Роль с ID {rule_data.role_id} не найдена")

        resource = db.query(Resource).filter(Resource.id == rule_data.resource_id).first()
        if not resource:
            raise ValueError(f"Ресурс с ID {rule_data.resource_id} не найден")

        permission = db.query(Permission).filter(Permission.id == rule_data.permission_id).first()
        if not permission:
            raise ValueError(f"Разрешение с ID {rule_data.permission_id} не найдено")

        existing = db.query(AccessRule).filter(
            AccessRule.role_id == rule_data.role_id,
            AccessRule.resource_id == rule_data.resource_id,
            AccessRule.permission_id == rule_data.permission_id
        ).first()

        if existing:
            raise ValueError("Такое правило доступа уже существует")

        db_rule = AccessRule(**rule_data.model_dump())
        db.add(db_rule)
        db.commit()
        db.refresh(db_rule)
        return db_rule

    @staticmethod
    def delete_access_rule(db: Session, rule_id: int) -> bool:
        db_rule = AccessRuleCRUD.get_access_rule(db, rule_id)
        if not db_rule:
            return False

        db.delete(db_rule)
        db.commit()
        return True


# ========== УПРАВЛЕНИЕ РОЛЯМИ ПОЛЬЗОВАТЕЛЕЙ ==========

class UserRoleCRUD:
    @staticmethod
    def assign_role_to_user(db: Session, user_id: int, role_id: int) -> bool:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ValueError(f"Пользователь с ID {user_id} не найден")

        role = db.query(Role).filter(Role.id == role_id).first()
        if not role:
            raise ValueError(f"Роль с ID {role_id} не найдена")

        existing = db.query(user_roles).filter(
            user_roles.c.user_id == user_id,
            user_roles.c.role_id == role_id
        ).first()

        if existing:
            raise ValueError(f"У пользователя уже есть роль '{role.name}'")

        user.roles.append(role)
        db.commit()
        return True

    @staticmethod
    def remove_role_from_user(db: Session, user_id: int, role_id: int) -> bool:
        existing = db.query(user_roles).filter(
            user_roles.c.user_id == user_id,
            user_roles.c.role_id == role_id
        ).first()

        if not existing:
            return False

        db.execute(
            user_roles.delete().where(
                (user_roles.c.user_id == user_id) &
                (user_roles.c.role_id == role_id)
            )
        )
        db.commit()
        return True

    @staticmethod
    def get_user_roles(db: Session, user_id: int) -> List[Role]:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return []
        return user.roles

    @staticmethod
    def get_users_with_role(db: Session, role_id: int) -> List[User]:
        return db.query(User).join(user_roles).filter(user_roles.c.role_id == role_id).all()