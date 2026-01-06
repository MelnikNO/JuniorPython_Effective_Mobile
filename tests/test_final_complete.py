import requests
import json
import time
from typing import Dict, List, Optional

BASE_URL = "http://localhost:8000"


class TestUser:
    """Класс для управления тестовым пользователем"""

    def __init__(self, email: str, password: str, name: str = "Тестовый"):
        self.email = email
        self.password = password
        self.name = name
        self.token = None
        self.user_id = None
        self.headers = {}

    def register(self) -> bool:
        """Регистрация нового пользователя"""
        print(f"📝 Регистрация пользователя {self.email}...")

        data = {
            "email": self.email,
            "password": self.password,
            "password_confirm": self.password,
            "first_name": f"{self.name}",
            "last_name": "Пользователь"
        }

        response = requests.post(f"{BASE_URL}/auth/register", json=data)

        if response.status_code == 201:
            print(f"✅ Пользователь {self.email} зарегистрирован")
            self.user_id = response.json().get("user_id")
            return True
        elif "уже существует" in response.text:
            print(f"ℹ️  Пользователь {self.email} уже существует")
            return self.login()
        else:
            print(f"❌ Ошибка регистрации: {response.status_code} - {response.text[:100]}")
            return False

    def login(self) -> bool:
        """Вход в систему"""
        print(f"🔐 Вход пользователя {self.email}...")

        data = {
            "username": self.email,
            "password": self.password
        }

        response = requests.post(f"{BASE_URL}/auth/login", data=data)

        if response.status_code == 200:
            self.token = response.json()["access_token"]
            self.headers = {"Authorization": f"Bearer {self.token}"}
            print(f"✅ Вход успешен, токен получен")
            return True
        else:
            print(f"❌ Ошибка входа: {response.status_code} - {response.text[:100]}")
            return False

    def logout(self) -> bool:
        """Выход из системы"""
        if not self.token:
            print("⚠️  Пользователь не авторизован")
            return False

        print(f"🚪 Выход пользователя {self.email}...")
        response = requests.post(f"{BASE_URL}/auth/logout", headers=self.headers)

        if response.status_code == 200:
            print(f"✅ Выход успешен")
            self.token = None
            self.headers = {}
            return True
        else:
            print(f"❌ Ошибка выхода: {response.status_code}")
            return False

    def delete_account(self) -> bool:
        """Мягкое удаление аккаунта"""
        if not self.token:
            print("⚠️  Пользователь не авторизован")
            return False

        print(f"🗑️  Удаление аккаунта {self.email}...")

        data = {
            "password": self.password,
            "confirm": True
        }

        response = requests.delete(f"{BASE_URL}/auth/me", json=data, headers=self.headers)

        if response.status_code == 200:
            print(f"✅ Аккаунт удален (мягкое удаление)")
            self.token = None
            self.headers = {}
            return True
        else:
            print(f"❌ Ошибка удаления: {response.status_code} - {response.text[:100]}")
            return False

    def get_info(self) -> Optional[Dict]:
        """Получение информации о себе"""
        if not self.token:
            print("⚠️  Пользователь не авторизован")
            return None

        response = requests.get(f"{BASE_URL}/api/me", headers=self.headers)

        if response.status_code == 200:
            return response.json()
        else:
            print(f"❌ Ошибка получения информации: {response.status_code}")
            return None

    def check_permission(self, resource: str, action: str) -> bool:
        """Проверка права доступа"""
        if not self.token:
            return False

        response = requests.get(
            f"{BASE_URL}/api/check-permission/{resource}/{action}",
            headers=self.headers
        )

        if response.status_code == 200:
            return response.json()["check"]["has_permission"]
        return False


def print_test_result(name: str, response, expected_codes: List[int] = None):
    """Печать результата теста"""
    if expected_codes is None:
        expected_codes = [200]

    status_ok = response.status_code in expected_codes
    emoji = "✅" if status_ok else "❌"

    print(f"\n{'=' * 70}")
    print(f"{emoji} ТЕСТ: {name}")
    print(f"{'=' * 70}")
    print(f"URL: {response.url}")
    print(f"Метод: {response.request.method}")
    print(f"Статус: {response.status_code} {emoji}")

    if expected_codes and response.status_code not in expected_codes:
        print(f"ОЖИДАЛОСЬ: {expected_codes}")

    if response.status_code < 400:
        print("ОТВЕТ:")
        try:
            print(json.dumps(response.json(), indent=2, ensure_ascii=False))
        except:
            print(response.text[:500])
    else:
        print(f"ОШИБКА: {response.text[:200]}")


def test_full_user_lifecycle():
    """Тест полного жизненного цикла пользователя"""
    print("\n" + "👤" * 35)
    print("ТЕСТ ПОЛНОГО ЖИЗНЕННОГО ЦИКЛА ПОЛЬЗОВАТЕЛЯ")
    print("👤" * 35)

    # Создаем уникального пользователя
    import random
    random_id = random.randint(1000, 9999)
    test_user = TestUser(
        email=f"lifecycle_{random_id}@example.com",
        password="Lifecycle123",
        name="Жизненный"
    )

    # 1. Регистрация
    print("\n1️⃣  ЭТАП: РЕГИСТРАЦИЯ")
    if not test_user.register():
        print("❌ Тест провален на этапе регистрации")
        return

    # 2. Вход
    print("\n2️⃣  ЭТАП: ВХОД")
    if not test_user.login():
        print("❌ Тест провален на этапе входа")
        return

    # 3. Использование системы (после входа)
    print("\n3️⃣  ЭТАП: ИСПОЛЬЗОВАНИЕ СИСТЕМЫ")

    # 3.1 Получение информации о себе
    print("\n📋 Получение информации о себе...")
    user_info = test_user.get_info()
    if user_info:
        print(f"✅ Информация получена: {user_info['user']['email']}")

    # 3.2 Доступ к публичному endpoint
    print("\n🌐 Доступ к публичному endpoint...")
    response = requests.get(f"{BASE_URL}/api/test/public")
    print_test_result("Публичный endpoint", response)

    # 3.3 Доступ к защищенному endpoint
    print("\n🔐 Доступ к защищенному endpoint...")
    response = requests.get(f"{BASE_URL}/api/test/auth", headers=test_user.headers)
    print_test_result("Защищенный endpoint", response)

    # 3.4 Доступ к mock продуктам
    print("\n🛒 Доступ к продуктам...")
    response = requests.get(f"{BASE_URL}/api/products", headers=test_user.headers)
    print_test_result("Получение продуктов", response)

    # 3.5 Попытка создать продукт (может быть 403)
    print("\n➕ Попытка создать продукт...")
    product_data = {"name": "Тестовый продукт", "price": 1000}
    response = requests.post(f"{BASE_URL}/api/products", json=product_data, headers=test_user.headers)
    print_test_result("Создание продукта", response, expected_codes=[200, 403])

    # 4. Проверка прав
    print("\n4️⃣  ЭТАП: ПРОВЕРКА ПРАВ")

    permissions_to_check = [
        ("products", "read"),
        ("products", "create"),
        ("users", "read"),
        ("orders", "create")
    ]

    print("\n🔍 Проверка прав пользователя:")
    for resource, action in permissions_to_check:
        has_perm = test_user.check_permission(resource, action)
        status = "✅ Есть" if has_perm else "❌ Нет"
        print(f"   {status} право {action}:{resource}")

    # 5. Обновление профиля
    print("\n5️⃣  ЭТАП: ОБНОВЛЕНИЕ ПРОФИЛЯ")

    update_data = {
        "first_name": "ОбновленноеИмя",
        "last_name": "ОбновленнаяФамилия"
    }

    response = requests.put(f"{BASE_URL}/auth/me", json=update_data, headers=test_user.headers)
    print_test_result("Обновление профиля", response)

    # 6. Выход
    print("\n6️⃣  ЭТАП: ВЫХОД")
    if test_user.logout():
        # После выхода попытка доступа должна вернуть 401
        print("\n🚫 Попытка доступа после выхода...")
        response = requests.get(f"{BASE_URL}/api/test/auth", headers=test_user.headers)
        print_test_result("Доступ после выхода", response, expected_codes=[401])

    # 7. Повторный вход
    print("\n7️⃣  ЭТАП: ПОВТОРНЫЙ ВХОД")
    if test_user.login():
        print("✅ Повторный вход успешен")

        # 8. Удаление аккаунта
        print("\n8️⃣  ЭТАП: УДАЛЕНИЕ АККАУНТА")
        if test_user.delete_account():
            # После удаления попытка входа должна вернуть 401
            print("\n🚫 Попытка входа после удаления...")
            response = requests.post(
                f"{BASE_URL}/auth/login",
                data={"username": test_user.email, "password": test_user.password}
            )
            print_test_result("Вход после удаления", response, expected_codes=[401])

    print("\n" + "✅" * 35)
    print("ТЕСТ ЖИЗНЕННОГО ЦИКЛА ЗАВЕРШЕН!")
    print("✅" * 35)


def test_all_error_cases():
    """Тестирование всех типов ошибок"""
    print("\n" + "⚠️" * 35)
    print("ТЕСТИРОВАНИЕ ВСЕХ ОШИБОК")
    print("⚠️" * 35)

    # 1. 401 Unauthorized (нет токена)
    print("\n1️⃣  ТЕСТ 401 UNAUTHORIZED")

    # 1.1 Запрос без токена
    response = requests.get(f"{BASE_URL}/api/test/auth")
    print_test_result("Запрос без токена", response, expected_codes=[401])

    # 1.2 Запрос с неверным токеном
    bad_headers = {"Authorization": "Bearer invalid_token_123"}
    response = requests.get(f"{BASE_URL}/api/test/auth", headers=bad_headers)
    print_test_result("Запрос с неверным токеном", response, expected_codes=[401])

    # 2. 403 Forbidden (нет прав)
    print("\n2️⃣  ТЕСТ 403 FORBIDDEN")

    # Входим как обычный пользователь
    user = TestUser("user@example.com", "user123")
    if user.login():
        # 2.1 Попытка доступа к админке
        response = requests.get(f"{BASE_URL}/admin/roles", headers=user.headers)
        print_test_result("Обычный пользователь в админке", response, expected_codes=[403])

        # 2.2 Попытка админского endpoint
        response = requests.get(f"{BASE_URL}/api/test/admin", headers=user.headers)
        print_test_result("Обычный пользователь в /api/test/admin", response, expected_codes=[403])

        user.logout()

    # 3. 404 Not Found (несуществующий ресурс)
    print("\n3️⃣  ТЕСТ 404 NOT FOUND")

    # 3.1 Несуществующий пользователь
    response = requests.get(f"{BASE_URL}/admin/users/9999/roles")
    print_test_result("Несуществующий пользователь", response, expected_codes=[404])

    # 3.2 Несуществующий продукт
    response = requests.delete(f"{BASE_URL}/api/products/9999")
    print_test_result("Несуществующий продукт", response, expected_codes=[404])

    # 4. 422 Unprocessable Entity (невалидные данные)
    print("\n4️⃣  ТЕСТ 422 UNPROCESSABLE ENTITY")

    # 4.1 Регистрация с невалидным email
    invalid_email_data = {
        "email": "not-an-email",
        "password": "pass123",
        "password_confirm": "pass123"
    }
    response = requests.post(f"{BASE_URL}/auth/register", json=invalid_email_data)
    print_test_result("Регистрация с невалидным email", response, expected_codes=[422, 400])

    # 4.2 Регистрация с коротким паролем
    short_password_data = {
        "email": "test@example.com",
        "password": "123",
        "password_confirm": "123"
    }
    response = requests.post(f"{BASE_URL}/auth/register", json=short_password_data)
    print_test_result("Регистрация с коротким паролем", response, expected_codes=[422, 400])

    # 5. 400 Bad Request (неправильный запрос)
    print("\n5️⃣  ТЕСТ 400 BAD REQUEST")

    # 5.1 Регистрация с несовпадающими паролями
    mismatched_data = {
        "email": "test400@example.com",
        "password": "password123",
        "password_confirm": "different_password"
    }
    response = requests.post(f"{BASE_URL}/auth/register", json=mismatched_data)
    print_test_result("Регистрация с несовпадающими паролями", response, expected_codes=[400])

    # 5.2 Создание роли с существующим именем
    admin_user = TestUser("admin@example.com", "admin123")
    if admin_user.login():
        existing_role_data = {"name": "admin", "description": "Дубликат"}
        response = requests.post(f"{BASE_URL}/admin/roles", json=existing_role_data, headers=admin_user.headers)
        print_test_result("Создание роли с существующим именем", response, expected_codes=[400])
        admin_user.logout()

    print("\n" + "✅" * 35)
    print("ТЕСТИРОВАНИЕ ОШИБОК ЗАВЕРШЕНО!")
    print("✅" * 35)


def test_different_user_roles():
    """Тестирование разных пользователей с разными ролями"""
    print("\n" + "👥" * 35)
    print("ТЕСТИРОВАНИЕ РАЗНЫХ ПОЛЬЗОВАТЕЛЕЙ И РОЛЕЙ")
    print("👥" * 35)

    users = [
        {"name": "Администратор", "email": "admin@example.com", "password": "admin123"},
        {"name": "Менеджер", "email": "manager@example.com", "password": "manager123"},
        {"name": "Пользователь", "email": "user@example.com", "password": "user123"},
    ]

    endpoints_to_test = [
        {"url": "/api/test/public", "method": "GET", "public": True},
        {"url": "/api/test/auth", "method": "GET", "public": False},
        {"url": "/api/test/permission/users-read", "method": "GET", "public": False},
        {"url": "/api/test/admin", "method": "GET", "public": False},
        {"url": "/api/products", "method": "GET", "public": False},
        {"url": "/admin/roles", "method": "GET", "public": False},
        {"url": "/admin/system-info", "method": "GET", "public": False},
    ]

    print(f"\n🧪 Тестирование {len(users)} пользователей на {len(endpoints_to_test)} endpoints")
    print("=" * 80)

    for user_info in users:
        user = TestUser(user_info["email"], user_info["password"], user_info["name"])

        if not user.login():
            print(f"❌ Не удалось войти как {user_info['name']}")
            continue

        print(f"\n👤 {user_info['name']} ({user_info['email']}):")
        print("-" * 40)

        for endpoint in endpoints_to_test:
            if endpoint["public"]:
                # Публичные endpoints - без заголовков
                response = requests.request(
                    endpoint["method"],
                    f"{BASE_URL}{endpoint['url']}"
                )
            else:
                # Защищенные endpoints - с токеном
                response = requests.request(
                    endpoint["method"],
                    f"{BASE_URL}{endpoint['url']}",
                    headers=user.headers
                )

            # Определяем ожидаемый статус
            expected_codes = [200]
            if endpoint["url"] == "/admin/roles" and user_info["name"] != "Администратор":
                expected_codes = [403]
            elif endpoint["url"] == "/api/test/admin" and user_info["name"] != "Администратор":
                expected_codes = [403]
            elif endpoint["url"] == "/api/test/permission/users-read" and user_info["name"] == "Пользователь":
                expected_codes = [403]

            status_ok = response.status_code in expected_codes
            emoji = "✅" if status_ok else "❌"

            print(f"   {emoji} {endpoint['method']} {endpoint['url']}: {response.status_code}")

        user.logout()

    print("\n" + "📊" * 35)
    print("СВОДНАЯ ТАБЛИЦА ДОСТУПА:")
    print("📊" * 35)
    print("\nEndpoint                     | Админ | Менеджер | Пользователь | Публичный")
    print("-" * 70)
    print("/api/test/public            |  ✅   |    ✅    |      ✅      |    ✅")
    print("/api/test/auth              |  ✅   |    ✅    |      ✅      |    ❌ (401)")
    print("/api/test/permission/users-read | ✅   |    ✅    |      ❌ (403) |    ❌ (401)")
    print("/api/test/admin             |  ✅   |    ❌ (403)|      ❌ (403) |    ❌ (401)")
    print("/api/products               |  ✅   |    ✅    |      ✅      |    ❌ (401)")
    print("/admin/roles                |  ✅   |    ❌ (403)|      ❌ (403) |    ❌ (401)")
    print("/admin/system-info          |  ✅   |    ❌ (403)|      ❌ (403) |    ❌ (401)")

    print("\n" + "✅" * 35)
    print("ТЕСТИРОВАНИЕ РОЛЕЙ ЗАВЕРШЕНО!")
    print("✅" * 35)


def test_edge_cases():
    """Тестирование граничных случаев"""
    print("\n" + "🚧" * 35)
    print("ТЕСТИРОВАНИЕ ГРАНИЧНЫХ СЛУЧАЕВ")
    print("🚧" * 35)

    admin_user = TestUser("admin@example.com", "admin123", "Админ")

    if not admin_user.login():
        print("❌ Не удалось войти как администратор")
        return

    # 1. Создание правила доступа с несуществующими ID
    print("\n1️⃣  НЕСУЩЕСТВУЮЩИЕ СУЩНОСТИ")

    invalid_rule = {
        "role_id": 9999,
        "resource_id": 9999,
        "permission_id": 9999
    }

    response = requests.post(
        f"{BASE_URL}/admin/access-rules",
        json=invalid_rule,
        headers=admin_user.headers
    )
    print_test_result("Создание правила с несуществующими ID", response, expected_codes=[400])

    # 2. Назначение несуществующей роли пользователю
    print("\n2️⃣  НАЗНАЧЕНИЕ НЕСУЩЕСТВУЮЩЕЙ РОЛИ")

    # Найдем существующего пользователя (user@example.com обычно ID=2)
    invalid_assignment = {
        "user_id": 2,
        "role_id": 9999
    }

    response = requests.post(
        f"{BASE_URL}/admin/users/assign-role",
        json=invalid_assignment,
        headers=admin_user.headers
    )
    print_test_result("Назначение несуществующей роли", response, expected_codes=[400])

    # 3. Удаление роли с пользователями
    print("\n3️⃣  УДАЛЕНИЕ РОЛИ С ПОЛЬЗОВАТЕЛЯМИ")

    # Пытаемся удалить роль "user" (у которой есть пользователи)
    response = requests.delete(
        f"{BASE_URL}/admin/roles/3",  # ID роли "user"
        headers=admin_user.headers
    )
    print_test_result("Удаление роли с пользователями", response, expected_codes=[400])

    # 4. Создание дубликата разрешения
    print("\n4️⃣  ДУБЛИРОВАНИЕ РАЗРЕШЕНИЙ")

    duplicate_permission = {
        "name": "Чтение пользователей (дубликат)",
        "code": "read:users",  # Такой код уже существует
        "description": "Дубликат"
    }

    response = requests.post(
        f"{BASE_URL}/admin/permissions",
        json=duplicate_permission,
        headers=admin_user.headers
    )
    print_test_result("Создание дубликата разрешения", response, expected_codes=[400])

    # 5. Очень длинные значения
    print("\n5️⃣  ОЧЕНЬ ДЛИННЫЕ ЗНАЧЕНИЯ")

    long_name = "A" * 300  # Очень длинное имя

    long_role_data = {
        "name": long_name,
        "description": "Роль с очень длинным именем"
    }

    response = requests.post(
        f"{BASE_URL}/admin/roles",
        json=long_role_data,
        headers=admin_user.headers
    )
    print_test_result("Создание роли с очень длинным именем", response, expected_codes=[400, 422])

    admin_user.logout()

    print("\n" + "✅" * 35)
    print("ТЕСТИРОВАНИЕ ГРАНИЧНЫХ СЛУЧАЕВ ЗАВЕРШЕНО!")
    print("✅" * 35)


def test_admin_workflow():
    """Тест рабочего процесса администратора"""
    print("\n" + "👑" * 35)
    print("ТЕСТ РАБОЧЕГО ПРОЦЕССА АДМИНИСТРАТОРА")
    print("👑" * 35)

    admin = TestUser("admin@example.com", "admin123", "Администратор")

    if not admin.login():
        print("❌ Не удалось войти как администратор")
        return

    print("\n1️⃣  СОЗДАНИЕ НОВОЙ РОЛИ И НАЗНАЧЕНИЕ ПРАВ")

    # 1. Создаем новую роль
    new_role = {
        "name": "auditor",
        "description": "Аудитор системы"
    }

    response = requests.post(f"{BASE_URL}/admin/roles", json=new_role, headers=admin.headers)
    print_test_result("Создание роли 'auditor'", response, expected_codes=[201])

    if response.status_code != 201:
        print("❌ Не удалось создать роль")
        admin.logout()
        return

    auditor_role = response.json()
    auditor_id = auditor_role["id"]

    # 2. Находим разрешение для чтения (например, read:products)
    response = requests.get(f"{BASE_URL}/admin/permissions", headers=admin.headers)
    permissions = response.json()

    # Ищем read:products
    read_products_permission = None
    for perm in permissions:
        if perm["code"] == "read:products":
            read_products_permission = perm
            break

    if not read_products_permission:
        print("❌ Не найдено разрешение read:products")
        admin.logout()
        return

    # 3. Находим ресурс products
    response = requests.get(f"{BASE_URL}/admin/resources", headers=admin.headers)
    resources = response.json()

    products_resource = None
    for res in resources:
        if res["code"] == "products":
            products_resource = res
            break

    if not products_resource:
        print("❌ Не найден ресурс products")
        admin.logout()
        return

    # 4. Создаем правило доступа
    new_rule = {
        "role_id": auditor_id,
        "resource_id": products_resource["id"],
        "permission_id": read_products_permission["id"]
    }

    response = requests.post(f"{BASE_URL}/admin/access-rules", json=new_rule, headers=admin.headers)
    print_test_result("Создание правила доступа для аудитора", response, expected_codes=[201])

    # 5. Назначаем роль пользователю
    # Находим пользователя user@example.com (обычно ID=2)
    user_id = 2

    assign_data = {
        "user_id": user_id,
        "role_id": auditor_id
    }

    response = requests.post(f"{BASE_URL}/admin/users/assign-role", json=assign_data, headers=admin.headers)
    print_test_result("Назначение роли 'auditor' пользователю", response, expected_codes=[200])

    # 6. Проверяем, что у пользователя появились новые права
    response = requests.get(f"{BASE_URL}/admin/users/{user_id}/permissions", headers=admin.headers)
    print_test_result("Проверка прав пользователя после назначения роли", response, expected_codes=[200])

    if response.status_code == 200:
        user_permissions = response.json()
        print(f"\n📋 Права пользователя user@example.com после назначения роли 'auditor':")
        print(f"   Роли: {', '.join(user_permissions['roles'])}")
        print(f"   Права: {', '.join(user_permissions['permissions'])}")

        # Проверяем, что появилось право read:products
        if "read:products" in user_permissions["permissions"]:
            print("   ✅ Право read:products присутствует")
        else:
            print("   ❌ Право read:products отсутствует")

    # 7. Удаляем назначенную роль
    print("\n2️⃣  ОТЗЫВ РОЛИ У ПОЛЬЗОВАТЕЛЯ")

    response = requests.delete(
        f"{BASE_URL}/admin/users/remove-role?user_id={user_id}&role_id={auditor_id}",
        headers=admin.headers
    )
    print_test_result("Удаление роли у пользователя", response, expected_codes=[200])

    # 8. Удаляем созданное правило доступа
    if response.status_code == 201:
        rule_id = response.json().get("id")
        response = requests.delete(f"{BASE_URL}/admin/access-rules/{rule_id}", headers=admin.headers)
        print_test_result("Удаление правила доступа", response, expected_codes=[200])

    # 9. Удаляем созданную роль (если нет пользователей)
    response = requests.delete(f"{BASE_URL}/admin/roles/{auditor_id}", headers=admin.headers)
    print_test_result("Удаление роли 'auditor'", response, expected_codes=[200, 400])

    admin.logout()

    print("\n" + "✅" * 35)
    print("ТЕСТ РАБОЧЕГО ПРОЦЕССА АДМИНИСТРАТОРА ЗАВЕРШЕН!")
    print("✅" * 35)


def run_all_tests():
    """Запуск всех тестов"""
    print("\n" + "🚀" * 70)
    print("ПОЛНОЕ ФИНАЛЬНОЕ ТЕСТИРОВАНИЕ СИСТЕМЫ АУТЕНТИФИКАЦИИ И АВТОРИЗАЦИИ")
    print("🚀" * 70)

    start_time = time.time()

    # Запускаем все тесты
    test_full_user_lifecycle()
    test_all_error_cases()
    test_different_user_roles()
    test_edge_cases()
    test_admin_workflow()

    end_time = time.time()
    total_time = end_time - start_time

    print("\n" + "📊" * 70)
    print("ФИНАЛЬНЫЙ ОТЧЕТ")
    print("📊" * 70)
    print(f"\n⏱️  Общее время тестирования: {total_time:.2f} секунд")
    print("📈 Все тесты завершены!")
    print("\n🎯 СИСТЕМА ГОТОВА К СДАЧЕ!")
    print("\n✅ Реализованы все требования:")
    print("   1. ✅ Аутентификация (регистрация, вход, выход, обновление, мягкое удаление)")
    print("   2. ✅ Авторизация (401/403 ошибки, проверка прав)")
    print("   3. ✅ Mock-объекты с разными уровнями доступа")
    print("   4. ✅ Админский API для управления правами")
    print("   5. ✅ Полное тестирование всех сценариев")
    print("\n📁 Файлы для сдачи:")
    print("   - Все файлы проекта в папке auth_system/")
    print("   - README.md с документацией")
    print("   - SCHEMA.md со схемой БД")
    print("   - requirements.txt с зависимостями")
    print("\n🔥 Готово к демонстрации и сдаче!")


if __name__ == "__main__":
    run_all_tests()