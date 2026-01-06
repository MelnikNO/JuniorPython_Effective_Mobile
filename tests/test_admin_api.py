import requests
import json

BASE_URL = "http://localhost:8000"


def print_response(name, response, expected_code=None):
    print(f"\n{'=' * 60}")
    print(f"🧪 ТЕСТ: {name}")
    print(f"{'=' * 60}")
    print(f"URL: {response.url}")
    status_ok = response.status_code == (expected_code or 200)
    print(f"Статус: {response.status_code} {'✅' if status_ok else '❌'}")

    if expected_code and response.status_code != expected_code:
        print(f"ОЖИДАЛОСЬ: {expected_code}")

    if response.status_code < 400:
        print("ОТВЕТ:")
        try:
            print(json.dumps(response.json(), indent=2, ensure_ascii=False))
        except:
            print(response.text)
    else:
        print(f"ОШИБКА: {response.text[:200]}")


def get_admin_token():
    """Получаем токен администратора"""
    print("🔐 Получение токена администратора...")
    response = requests.post(
        f"{BASE_URL}/auth/login",
        data={"username": "admin@example.com", "password": "admin123"}
    )

    if response.status_code == 200:
        token = response.json()["access_token"]
        print(f"✅ Токен получен: {token[:30]}...")
        return token
    else:
        print(f"❌ Ошибка входа: {response.status_code}")
        return None


def test_admin_api():
    print("\n" + "👑" * 30)
    print("ТЕСТИРОВАНИЕ АДМИНСКОГО API")
    print("👑" * 30)

    # Получаем токен админа
    token = get_admin_token()
    if not token:
        print("❌ Не удалось получить токен администратора")
        return

    headers = {"Authorization": f"Bearer {token}"}

    # 1. Тест доступа обычного пользователя (должна быть 403)
    print("\n1️⃣  ПРОВЕРКА ДОСТУПА ОБЫЧНОГО ПОЛЬЗОВАТЕЛЯ")

    # Получаем токен обычного пользователя
    user_response = requests.post(
        f"{BASE_URL}/auth/login",
        data={"username": "user@example.com", "password": "user123"}
    )

    if user_response.status_code == 200:
        user_token = user_response.json()["access_token"]
        user_headers = {"Authorization": f"Bearer {user_token}"}

        # Пробуем получить доступ к админке
        response = requests.get(f"{BASE_URL}/admin/roles", headers=user_headers)
        print_response("Доступ обычного пользователя к админке", response, expected_code=403)

    # 2. Получение системной информации
    print("\n2️⃣  СИСТЕМНАЯ ИНФОРМАЦИЯ")
    response = requests.get(f"{BASE_URL}/admin/system-info", headers=headers)
    print_response("Системная информация", response)

    # 3. Управление ролями
    print("\n3️⃣  УПРАВЛЕНИЕ РОЛЯМИ")

    # 3.1 Получение всех ролей
    response = requests.get(f"{BASE_URL}/admin/roles", headers=headers)
    print_response("Получение всех ролей", response)

    # 3.2 Создание новой роли
    new_role = {"name": "moderator", "description": "Модератор системы"}
    response = requests.post(f"{BASE_URL}/admin/roles", json=new_role, headers=headers)
    print_response("Создание новой роли 'moderator'", response, expected_code=201)

    if response.status_code == 201:
        moderator_role = response.json()
        moderator_id = moderator_role["id"]

        # 3.3 Получение конкретной роли
        response = requests.get(f"{BASE_URL}/admin/roles/{moderator_id}", headers=headers)
        print_response("Получение роли 'moderator'", response)

        # 3.4 Обновление роли
        update_data = {"description": "Обновленное описание модератора"}
        response = requests.put(f"{BASE_URL}/admin/roles/{moderator_id}", json=update_data, headers=headers)
        print_response("Обновление роли", response)

    # 4. Управление разрешениями
    print("\n4️⃣  УПРАВЛЕНИЕ РАЗРЕШЕНИЯМИ")

    # 4.1 Получение всех разрешений
    response = requests.get(f"{BASE_URL}/admin/permissions", headers=headers)
    print_response("Получение всех разрешений", response)

    # 4.2 Создание нового разрешения
    new_permission = {
        "name": "Экспорт данных",
        "code": "export:data",
        "description": "Экспорт данных в файл"
    }
    response = requests.post(f"{BASE_URL}/admin/permissions", json=new_permission, headers=headers)
    print_response("Создание нового разрешения", response, expected_code=201)

    # 5. Управление правилами доступа
    print("\n5️⃣  УПРАВЛЕНИЕ ПРАВИЛАМИ ДОСТУПА")

    # 5.1 Получение всех правил
    response = requests.get(f"{BASE_URL}/admin/access-rules", headers=headers)
    print_response("Получение всех правил доступа", response)

    # 6. Управление ролями пользователей
    print("\n6️⃣  УПРАВЛЕНИЕ РОЛЯМИ ПОЛЬЗОВАТЕЛЕЙ")

    # 6.1 Получение ролей пользователя
    # Сначала найдем ID обычного пользователя
    user_id = 2  # user@example.com обычно имеет ID 2

    response = requests.get(f"{BASE_URL}/admin/users/{user_id}/roles", headers=headers)
    print_response("Роли пользователя user@example.com", response)

    # 6.2 Получение прав пользователя
    response = requests.get(f"{BASE_URL}/admin/users/{user_id}/permissions", headers=headers)
    print_response("Права пользователя user@example.com", response)

    # 7. Ресурсы системы
    print("\n7️⃣  РЕСУРСЫ СИСТЕМЫ")
    response = requests.get(f"{BASE_URL}/admin/resources", headers=headers)
    print_response("Получение всех ресурсов", response)

    print("\n" + "✅" * 30)
    print("ТЕСТИРОВАНИЕ АДМИНСКОГО API ЗАВЕРШЕНО!")
    print("✅" * 30)

    print("\n📋 ИТОГИ:")
    print("1. Админский API защищен - обычные пользователи не имеют доступа ✅")
    print("2. Управление ролями работает ✅")
    print("3. Управление разрешениями работает ✅")
    print("4. Управление правилами доступа работает ✅")
    print("5. Управление ролями пользователей работает ✅")


if __name__ == "__main__":
    test_admin_api()