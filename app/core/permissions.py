from sqlalchemy.orm import Session


def has_permission(db: Session, user_id: int, resource: str, action: str) -> bool:
    """
    Проверяет, имеет ли пользователь право на действие с ресурсом

    Пример: has_permission(db, 1, "products", "read")
    """
    from app.models import User, AccessRule, Resource, Permission

    # 1. Получаем пользователя
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return False

    # 2. Суперпользователь имеет все права
    if user.is_superuser:
        return True

    # 3. Формируем код разрешения
    permission_code = f"{action}:{resource}"

    # 4. Проверяем права через роли пользователя
    for role in user.roles:
        rule = db.query(AccessRule).join(
            Resource, AccessRule.resource_id == Resource.id
        ).join(
            Permission, AccessRule.permission_id == Permission.id
        ).filter(
            AccessRule.role_id == role.id,
            Resource.code == resource,
            Permission.code == permission_code
        ).first()

        if rule:
            return True

    return False


def get_user_permissions(db: Session, user_id: int) -> list:
    """
    Возвращает список всех разрешений пользователя
    """
    from app.models import User

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return []

    permissions = []

    if user.is_superuser:
        from app.models import Permission
        all_perms = db.query(Permission).all()
        return [perm.code for perm in all_perms]

    for role in user.roles:
        for rule in role.access_rules:
            perm_code = rule.permission.code
            if perm_code not in permissions:
                permissions.append(perm_code)

    return permissions