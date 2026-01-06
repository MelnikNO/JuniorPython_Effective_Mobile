from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional

from app.database import get_db
from app.api.dependencies import get_current_user, require_admin
from app.models import User, Role, Permission, Resource, AccessRule
from app.models.user_role import user_roles  # Импортируем таблицу связи
from app.crud.admin import (
    RoleCRUD, PermissionCRUD, ResourceCRUD,
    AccessRuleCRUD, UserRoleCRUD
)
from app.schemas.admin import (
    RoleCreate, RoleUpdate, RoleResponse,
    PermissionCreate, PermissionResponse,
    ResourceResponse,
    AccessRuleCreate, AccessRuleResponse,
    UserRoleAssignment, UserRoleResponse,
    UserPermissionsResponse
)

router = APIRouter(prefix="/admin", tags=["Админка"])


# ========== РОЛИ ==========

@router.get("/roles", response_model=List[RoleResponse])
def get_roles(
        skip: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=200),
        db: Session = Depends(get_db),
        current_user: User = Depends(require_admin)
):
    """
    Получить список всех ролей (только для админов)
    """
    roles = RoleCRUD.get_roles(db, skip=skip, limit=limit)

    # Добавляем количество пользователей для каждой роли
    result = []
    for role in roles:
        role_dict = RoleResponse.from_orm(role).model_dump()
        user_count = db.query(user_roles).filter(user_roles.c.role_id == role.id).count()
        role_dict["user_count"] = user_count
        result.append(role_dict)

    return result


@router.get("/roles/{role_id}", response_model=RoleResponse)
def get_role(
        role_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(require_admin)
):
    """
    Получить информацию о конкретной роли
    """
    role = RoleCRUD.get_role(db, role_id)
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Роль не найдена"
        )

    return RoleResponse.from_orm(role)


@router.post("/roles", response_model=RoleResponse, status_code=status.HTTP_201_CREATED)
def create_role(
        role_data: RoleCreate,
        db: Session = Depends(get_db),
        current_user: User = Depends(require_admin)
):
    """
    Создать новую роль
    """
    try:
        role = RoleCRUD.create_role(db, role_data)
        return RoleResponse.from_orm(role)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.put("/roles/{role_id}", response_model=RoleResponse)
def update_role(
        role_id: int,
        role_update: RoleUpdate,
        db: Session = Depends(get_db),
        current_user: User = Depends(require_admin)
):
    """
    Обновить информацию о роли
    """
    role = RoleCRUD.update_role(db, role_id, role_update)
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Роль не найдена"
        )

    return RoleResponse.from_orm(role)


@router.delete("/roles/{role_id}")
def delete_role(
        role_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(require_admin)
):
    """
    Удалить роль (только если нет пользователей с этой ролью)
    """
    try:
        success = RoleCRUD.delete_role(db, role_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Роль не найдена"
            )

        return {"message": "Роль успешно удалена"}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


# ========== РАЗРЕШЕНИЯ ==========

@router.get("/permissions", response_model=List[PermissionResponse])
def get_permissions(
        skip: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=200),
        db: Session = Depends(get_db),
        current_user: User = Depends(require_admin)
):
    """
    Получить список всех разрешений
    """
    permissions = PermissionCRUD.get_permissions(db, skip=skip, limit=limit)
    return [PermissionResponse.from_orm(p) for p in permissions]


@router.post("/permissions", response_model=PermissionResponse, status_code=status.HTTP_201_CREATED)
def create_permission(
        permission_data: PermissionCreate,
        db: Session = Depends(get_db),
        current_user: User = Depends(require_admin)
):
    """
    Создать новое разрешение
    """
    try:
        permission = PermissionCRUD.create_permission(db, permission_data)
        return PermissionResponse.from_orm(permission)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


# ========== РЕСУРСЫ ==========

@router.get("/resources", response_model=List[ResourceResponse])
def get_resources(
        skip: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=200),
        db: Session = Depends(get_db),
        current_user: User = Depends(require_admin)
):
    """
    Получить список всех ресурсов
    """
    resources = ResourceCRUD.get_resources(db, skip=skip, limit=limit)
    return [ResourceResponse.from_orm(r) for r in resources]


# ========== ПРАВИЛА ДОСТУПА ==========

@router.get("/access-rules", response_model=List[AccessRuleResponse])
def get_access_rules(
        skip: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=200),
        role_id: Optional[int] = Query(None, ge=1),
        db: Session = Depends(get_db),
        current_user: User = Depends(require_admin)
):
    """
    Получить список всех правил доступа
    Можно фильтровать по role_id
    """
    query = db.query(AccessRule)

    if role_id:
        query = query.filter(AccessRule.role_id == role_id)

    rules = query.offset(skip).limit(limit).all()

    # Добавляем информацию о ролях, ресурсах и разрешениях
    result = []
    for rule in rules:
        rule_dict = AccessRuleResponse.from_orm(rule).model_dump()
        rule_dict["role_name"] = rule.role.name
        rule_dict["resource_name"] = rule.resource.name
        rule_dict["permission_name"] = rule.permission.name
        result.append(rule_dict)

    return result


@router.post("/access-rules", response_model=AccessRuleResponse, status_code=status.HTTP_201_CREATED)
def create_access_rule(
        rule_data: AccessRuleCreate,
        db: Session = Depends(get_db),
        current_user: User = Depends(require_admin)
):
    """
    Создать новое правило доступа
    """
    try:
        rule = AccessRuleCRUD.create_access_rule(db, rule_data)

        # Добавляем дополнительные поля для ответа
        response = AccessRuleResponse.from_orm(rule).model_dump()
        response["role_name"] = rule.role.name
        response["resource_name"] = rule.resource.name
        response["permission_name"] = rule.permission.name

        return response
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/access-rules/{rule_id}")
def delete_access_rule(
        rule_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(require_admin)
):
    """
    Удалить правило доступа
    """
    success = AccessRuleCRUD.delete_access_rule(db, rule_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Правило доступа не найдено"
        )

    return {"message": "Правило доступа успешно удалено"}


# ========== УПРАВЛЕНИЕ РОЛЯМИ ПОЛЬЗОВАТЕЛЕЙ ==========

@router.post("/users/assign-role")
def assign_role_to_user(
        assignment: UserRoleAssignment,
        db: Session = Depends(get_db),
        current_user: User = Depends(require_admin)
):
    """
    Назначить роль пользователю
    """
    try:
        success = UserRoleCRUD.assign_role_to_user(
            db, assignment.user_id, assignment.role_id
        )

        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Не удалось назначить роль"
            )

        return {"message": "Роль успешно назначена пользователю"}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/users/remove-role")
def remove_role_from_user(
        user_id: int = Query(..., ge=1),
        role_id: int = Query(..., ge=1),
        db: Session = Depends(get_db),
        current_user: User = Depends(require_admin)
):
    """
    Удалить роль у пользователя
    """
    success = UserRoleCRUD.remove_role_from_user(db, user_id, role_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Связь пользователь-роль не найдена"
        )

    return {"message": "Роль успешно удалена у пользователя"}


@router.get("/users/{user_id}/roles")
def get_user_roles(
        user_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(require_admin)
):
    """
    Получить список ролей пользователя
    """
    from app.crud import UserCRUD

    user = UserCRUD.get_user(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )

    roles = UserRoleCRUD.get_user_roles(db, user_id)

    return {
        "user_id": user.id,
        "user_email": user.email,
        "roles": [{"id": r.id, "name": r.name} for r in roles]
    }


@router.get("/users/{user_id}/permissions")
def get_user_permissions(
        user_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(require_admin)
):
    """
    Получить все права пользователя
    """
    from app.crud import UserCRUD
    from app.core.permissions import get_user_permissions as get_perms

    user = UserCRUD.get_user(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )

    permissions = get_perms(db, user_id)
    roles = [role.name for role in user.roles]

    return UserPermissionsResponse(
        user_id=user.id,
        email=user.email,
        roles=roles,
        permissions=permissions,
        is_superuser=user.is_superuser
    )


@router.get("/roles/{role_id}/users")
def get_users_with_role(
        role_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(require_admin)
):
    """
    Получить список пользователей с указанной ролью
    """
    role = RoleCRUD.get_role(db, role_id)
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Роль не найдена"
        )

    users = UserRoleCRUD.get_users_with_role(db, role_id)

    return {
        "role_id": role.id,
        "role_name": role.name,
        "users": [
            {
                "id": u.id,
                "email": u.email,
                "first_name": u.first_name,
                "last_name": u.last_name
            }
            for u in users
        ]
    }


# ========== ИНФОРМАЦИЯ О СИСТЕМЕ ==========

@router.get("/system-info")
def get_system_info(
        db: Session = Depends(get_db),
        current_user: User = Depends(require_admin)
):
    """
    Получить общую информацию о системе
    """
    from sqlalchemy import func

    # Статистика
    user_count = db.query(func.count(User.id)).scalar()
    role_count = db.query(func.count(Role.id)).scalar()
    permission_count = db.query(func.count(Permission.id)).scalar()
    resource_count = db.query(func.count(Resource.id)).scalar()
    access_rule_count = db.query(func.count(AccessRule.id)).scalar()

    return {
        "statistics": {
            "users": user_count,
            "roles": role_count,
            "permissions": permission_count,
            "resources": resource_count,
            "access_rules": access_rule_count
        },
        "default_roles": ["admin", "manager", "user"],
        "default_resources": ["users", "products", "orders"],
        "available_permissions": [
            "create", "read", "update", "delete"
        ]
    }