from sqlalchemy.orm import Session
from app.models import User, Role, Resource, Permission, AccessRule
from app.core.security import get_password_hash
from datetime import datetime, timedelta


def init_test_data(db: Session):
    """
    Инициализация тестовых данных для демонстрации
    """
    print("Начальное заполнение базы данных тестовыми данными...")

    # 1. Создаем роли
    roles_data = [
        {"name": "admin", "description": "Администратор системы"},
        {"name": "manager", "description": "Менеджер"},
        {"name": "user", "description": "Обычный пользователь"},
    ]

    roles = {}
    for role_data in roles_data:
        role = db.query(Role).filter(Role.name == role_data["name"]).first()
        if not role:
            role = Role(**role_data)
            db.add(role)
            db.flush()
        roles[role_data["name"]] = role

    # 2. Создаем ресурсы
    resources_data = [
        {"name": "Пользователи", "code": "users", "description": "Управление пользователями"},
        {"name": "Продукты", "code": "products", "description": "Демо: продукты"},
        {"name": "Заказы", "code": "orders", "description": "Демо: заказы"},
    ]

    resources = {}
    for resource_data in resources_data:
        resource = db.query(Resource).filter(Resource.code == resource_data["code"]).first()
        if not resource:
            resource = Resource(**resource_data)
            db.add(resource)
            db.flush()
        resources[resource_data["code"]] = resource

    # 3. Создаем разрешения
    permissions_data = [
        # Для users
        {"name": "Чтение пользователей", "code": "read:users", "description": "Просмотр пользователей"},
        {"name": "Создание пользователей", "code": "create:users", "description": "Создание новых пользователей"},
        {"name": "Обновление пользователей", "code": "update:users", "description": "Изменение данных пользователей"},
        {"name": "Удаление пользователей", "code": "delete:users", "description": "Удаление пользователей"},

        # Для products
        {"name": "Чтение продуктов", "code": "read:products", "description": "Просмотр продуктов"},
        {"name": "Создание продуктов", "code": "create:products", "description": "Создание новых продуктов"},
        {"name": "Обновление продуктов", "code": "update:products", "description": "Изменение продуктов"},
        {"name": "Удаление продуктов", "code": "delete:products", "description": "Удаление продуктов"},

        # Для orders
        {"name": "Чтение заказов", "code": "read:orders", "description": "Просмотр заказов"},
        {"name": "Создание заказов", "code": "create:orders", "description": "Создание новых заказов"},
        {"name": "Обновление заказов", "code": "update:orders", "description": "Изменение заказов"},
        {"name": "Удаление заказов", "code": "delete:orders", "description": "Удаление заказов"},
    ]

    permissions = {}
    for permission_data in permissions_data:
        permission = db.query(Permission).filter(Permission.code == permission_data["code"]).first()
        if not permission:
            permission = Permission(**permission_data)
            db.add(permission)
            db.flush()
        permissions[permission_data["code"]] = permission

    # 4. Создаем правила доступа
    # Админ имеет все права на все ресурсы
    for resource in resources.values():
        for permission in permissions.values():
            # Проверяем, что разрешение соответствует ресурсу
            if permission.code.endswith(f":{resource.code}"):
                # Проверяем, нет ли уже такого правила
                existing_rule = db.query(AccessRule).filter(
                    AccessRule.role_id == roles["admin"].id,
                    AccessRule.resource_id == resource.id,
                    AccessRule.permission_id == permission.id
                ).first()

                if not existing_rule:
                    rule = AccessRule(
                        role_id=roles["admin"].id,
                        resource_id=resource.id,
                        permission_id=permission.id
                    )
                    db.add(rule)

    # Пользователь имеет базовые права
    user_permissions = ["read:products", "read:orders", "create:orders"]
    for perm_code in user_permissions:
        if perm_code in permissions:
            resource_code = perm_code.split(":")[1]
            existing_rule = db.query(AccessRule).filter(
                AccessRule.role_id == roles["user"].id,
                AccessRule.resource_id == resources[resource_code].id,
                AccessRule.permission_id == permissions[perm_code].id
            ).first()

            if not existing_rule:
                rule = AccessRule(
                    role_id=roles["user"].id,
                    resource_id=resources[resource_code].id,
                    permission_id=permissions[perm_code].id
                )
                db.add(rule)

    # Менеджер имеет расширенные права
    manager_permissions = [
        "read:products", "create:products", "update:products",
        "read:orders", "create:orders", "update:orders"
    ]
    for perm_code in manager_permissions:
        if perm_code in permissions:
            resource_code = perm_code.split(":")[1]
            existing_rule = db.query(AccessRule).filter(
                AccessRule.role_id == roles["manager"].id,
                AccessRule.resource_id == resources[resource_code].id,
                AccessRule.permission_id == permissions[perm_code].id
            ).first()

            if not existing_rule:
                rule = AccessRule(
                    role_id=roles["manager"].id,
                    resource_id=resources[resource_code].id,
                    permission_id=permissions[perm_code].id
                )
                db.add(rule)

    # 5. Создаем тестового администратора
    admin_user = db.query(User).filter(User.email == "admin@example.com").first()
    if not admin_user:
        admin_user = User(
            email="admin@example.com",
            first_name="Админ",
            last_name="Системный",
            hashed_password=get_password_hash("admin123"),
            is_superuser=True
        )
        db.add(admin_user)
        db.flush()
        admin_user.roles.append(roles["admin"])

    # 6. Создаем тестового обычного пользователя
    test_user = db.query(User).filter(User.email == "user@example.com").first()
    if not test_user:
        test_user = User(
            email="user@example.com",
            first_name="Иван",
            last_name="Иванов",
            middle_name="Иванович",
            hashed_password=get_password_hash("user123")
        )
        db.add(test_user)
        db.flush()
        test_user.roles.append(roles["user"])

    db.commit()
    print("Тестовые данные созданы успешно!")
    print(f"Админ: admin@example.com / admin123")
    print(f"Пользователь: user@example.com / user123")