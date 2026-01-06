from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.database import engine, Base, get_db
from app.models import User, Role, Resource, Permission, AccessRule, UserSession
from app.core.init_data import init_test_data
from app.database import SessionLocal
from app.api.dependencies import get_current_user, require_permission, require_admin
from app.api.routers import auth, admin
from app.core.permissions import has_permission


app = FastAPI(
    title="Тестовое Задание",
    description="backend-приложение - собственная система аутентификации и авторизации",
    version="1.0.0",
    docs_url="/docs"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event():
    """
    Создаем таблицы при запуске приложения
    """
    print("Создание таблиц в базе данных...")
    Base.metadata.create_all(bind=engine)
    print("Таблицы созданы успешно!")

    from app.database import SessionLocal
    from app.core.init_data import init_test_data

    db = SessionLocal()
    try:
        init_test_data(db)
    except Exception as e:
        print(f"Ошибка при создании тестовых данных: {e}")
    finally:
        db.close()

    print("База данных готова к использованию")

app.include_router(auth.router)

@app.get("/")
def read_root():
    return {
        "message": "Система аутентификации и авторизации",
        "docs": "http://localhost:8000/docs",
        "database": "database/auth.db создана",
        "status": "API доступно"
    }

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "auth-system"}

@app.get("/test-db")
def test_database():
    import os
    from sqlalchemy import inspect
    from app.database import engine

    db_path = "database/auth.db"
    exists = os.path.exists(db_path)

    inspector = inspect(engine)
    tables = inspector.get_table_names()

    return {
        "database_exists": exists,
        "database_path": db_path,
        "database_size": os.path.getsize(db_path) if exists else 0,
        "tables_created": tables,
        "table_count": len(tables)
    }


@app.get("/db-structure")
def get_db_structure():
    """
    Возвращает структуру базы данных
    """
    from sqlalchemy import inspect
    from app.database import engine

    inspector = inspect(engine)
    structure = {}

    for table_name in inspector.get_table_names():
        columns = []
        for column in inspector.get_columns(table_name):
            columns.append({
                "name": column["name"],
                "type": str(column["type"]),
                "nullable": column.get("nullable", True)
            })

        structure[table_name] = {
            "columns": columns,
            "primary_key": inspector.get_pk_constraint(table_name)["constrained_columns"],
            "foreign_keys": [
                {
                    "column": fk["constrained_columns"][0],
                    "referenced_table": fk["referred_table"],
                    "referenced_column": fk["referred_columns"][0]
                }
                for fk in inspector.get_foreign_keys(table_name)
            ]
        }

    return {
        "database": "auth.db",
        "tables": list(structure.keys()),
        "structure": structure
    }


@app.get("/api/test/public")
def test_public():
    """
    Публичный endpoint - доступен всем
    Тест: Должен работать без токена
    """
    return {
        "status": "success",
        "message": "Это публичный endpoint, доступен всем",
        "test": "Часть 4: Авторизация"
    }


@app.get("/api/test/auth")
def test_auth(current_user: User = Depends(get_current_user)):
    """
    Защищенный endpoint - требует аутентификации
    Тест: Должен возвращать 401 без токена, 200 с токеном
    """
    return {
        "status": "success",
        "message": "Аутентификация успешна!",
        "user": {
            "id": current_user.id,
            "email": current_user.email,
            "is_active": current_user.is_active
        }
    }


@app.get("/api/test/permission/users-read")
def test_permission_users_read(current_user: User = Depends(require_permission("users", "read"))):
    """
    Endpoint с проверкой права read:users
    Тест: Должен возвращать 403 если нет прав
    """
    return {
        "status": "success",
        "message": "У вас есть право read:users!",
        "permission": "read:users",
        "user": current_user.email
    }


@app.get("/api/test/admin")
def test_admin(current_user: User = Depends(require_admin)):
    """
    Endpoint только для администраторов
    Тест: Должен возвращать 403 для обычных пользователей
    """
    return {
        "status": "success",
        "message": "Вы администратор!",
        "user": current_user.email,
        "is_superuser": current_user.is_superuser
    }

app.include_router(auth.router)
app.include_router(admin.router)

# ========== ДЕМОНСТРАЦИЯ MOCK-ОБЪЕКТОВ ==========

# Mock данные
MOCK_PRODUCTS = [
    {"id": 1, "name": "Ноутбук", "price": 50000, "category": "электроника"},
    {"id": 2, "name": "Смартфон", "price": 30000, "category": "электроника"},
    {"id": 3, "name": "Книга", "price": 500, "category": "книги"},
]


@app.get("/api/products")
def get_products(current_user: User = Depends(get_current_user)):
    """
    Получить список продуктов
    Доступ: Все аутентифицированные пользователи
    """
    return {
        "status": "success",
        "message": "Список продуктов",
        "products": MOCK_PRODUCTS,
        "user": current_user.email,
        "access_level": "Все аутентифицированные пользователи"
    }


@app.post("/api/products")
def create_product(
        product_data: dict,
        current_user: User = Depends(require_permission("products", "create"))
):
    """
    Создать новый продукт
    Доступ: Требуется право create:products
    """
    new_id = max(p["id"] for p in MOCK_PRODUCTS) + 1 if MOCK_PRODUCTS else 1
    new_product = {
        "id": new_id,
        "name": product_data.get("name", "Новый продукт"),
        "price": product_data.get("price", 0),
        "category": product_data.get("category", "разное")
    }
    MOCK_PRODUCTS.append(new_product)

    return {
        "status": "success",
        "message": "Продукт создан",
        "product": new_product,
        "user": current_user.email,
        "required_permission": "create:products"
    }


@app.delete("/api/products/{product_id}")
def delete_product(
        product_id: int,
        current_user: User = Depends(require_permission("products", "delete"))
):
    """
    Удалить продукт
    Доступ: Требуется право delete:products (только у админа)
    """
    for i, product in enumerate(MOCK_PRODUCTS):
        if product["id"] == product_id:
            deleted_product = MOCK_PRODUCTS.pop(i)
            return {
                "status": "success",
                "message": f"Продукт {product_id} удален",
                "deleted_product": deleted_product,
                "user": current_user.email,
                "required_permission": "delete:products"
            }

    raise HTTPException(
        status_code=404,
        detail="Продукт не найден"
    )


# ========== ИНФОРМАЦИОННЫЕ ENDPOINTS ==========

@app.get("/api/me")
def get_my_info(current_user: User = Depends(get_current_user)):
    """
    Полная информация о текущем пользователе
    """
    from app.database import SessionLocal

    db = SessionLocal()
    try:
        # Получаем роли пользователя
        roles = [role.name for role in current_user.roles]

        # Получаем все права пользователя
        permissions = []
        for role in current_user.roles:
            for rule in role.access_rules:
                permission_code = rule.permission.code
                if permission_code not in permissions:
                    permissions.append(permission_code)

        return {
            "status": "success",
            "user": {
                "id": current_user.id,
                "email": current_user.email,
                "first_name": current_user.first_name,
                "last_name": current_user.last_name,
                "is_active": current_user.is_active,
                "is_superuser": current_user.is_superuser,
                "created_at": str(current_user.created_at)
            },
            "roles": roles,
            "permissions": permissions,
            "permissions_count": len(permissions)
        }
    finally:
        db.close()


@app.get("/api/check-permission/{resource}/{action}")
def check_permission(
        resource: str,
        action: str,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    """
    Проверка конкретного права у пользователя
    """
    has_perm = has_permission(db, current_user.id, resource, action)

    return {
        "status": "success",
        "check": {
            "user": current_user.email,
            "permission": f"{action}:{resource}",
            "has_permission": has_perm,
            "is_superuser": current_user.is_superuser
        }
    }



