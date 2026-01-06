# Система аутентификации и авторизации

## Описание проекта
Собственная система аутентификации и авторизации на FastAPI и SQLite. Проект реализует полную систему управления доступом с ролевой моделью, JWT токенами и возможностью гибкой настройки прав.

## Основные возможности
- Регистрация и аутентификация пользователей
- JWT токены с валидацией сессий в БД
- Мягкое удаление аккаунтов
- Ролевая система доступа
- Гибкие правила доступа к ресурсам
- Админский API для управления правами
- Mock-объекты для демонстрации
- Полная документация API (Swagger/ReDoc)

## Технологии
- **Python 3.8+**
- **FastAPI** - веб-фреймворк
- **SQLite** - база данных 
- **SQLAlchemy** - ORM для работы с БД
- **Pydantic** - валидация данных
- **JWT** - JSON Web Tokens для аутентификации
- **bcrypt** - хеширование паролей

## Установка и запуск

### 1. Настройка
```
# Установка зависимостей
pip install -r requirements.txt
```

### 2. Запуск сервера
```
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Доступ к документации
- **Swagger UI**: http://localhost:8000/docs
- **Главная страница**: http://localhost:8000

## Тестовые данные (создаются автоматически при запуске)

### Пользователи:
#### Администратор
- **Email**: `admin@example.com`
- **Пароль**: `admin123`
- **Роль**: `admin` (суперпользователь)
- **Права**: полный доступ ко всем ресурсам

#### Обычный пользователь
- **Email**: `user@example.com`
- **Пароль**: `user123`
- **Роль**: `user`
- **Права**: базовый доступ (читать продукты, создавать/читать заказы)

### Таблицы записей:
- `users`: 3 записи
- `roles`: 3 записи
- `resources`: 3 записи
- `permissions`: 12 записей
- `access_rules`: ~15 записей (зависит от настроек)
- `user_roles`: 3 записи
- `user_sessions`: создаются при входе пользователей

## API Endpoints

### Аутентификация (`/auth/*`):
- `POST /auth/register` - Регистрация нового пользователя
- `POST /auth/login` - Вход в систему (получение JWT токена)
- `GET /auth/me` - Информация о текущем пользователе
- `PUT /auth/me` - Обновление профиля
- `POST /auth/logout` - Выход из системы
- `DELETE /auth/me` - Мягкое удаление аккаунта

### Админка (`/admin/*`) - только для администраторов:
#### Управление ролями:
- `GET /admin/roles` - Получить список ролей
- `POST /admin/roles` - Создать новую роль
- `GET /admin/roles/{id}` - Получить информацию о роли
- `PUT /admin/roles/{id}` - Обновить роль
- `DELETE /admin/roles/{id}` - Удалить роль

#### Управление разрешениями:
- `GET /admin/permissions` - Получить все разрешения
- `POST /admin/permissions` - Создать новое разрешение

#### Управление правилами доступа:
- `GET /admin/resources` - Получить список всех ресурсов
- `GET /admin/access-rules` - Получить все правила доступа Можно фильтровать по role_id
- `POST /admin/access-rules` - Создать новое правило доступа
- `DELETE /admin/access-rules/{rule_id}` - Удалить правило доступа

#### Управление пользователями:
- `POST /admin/users/assign-role` - Назначить роль пользователю
- `DELETE /admin/users/remove-role` - Удалить роль у пользователя
- `GET /admin/users/{user_id}/roles` - Получить список ролей пользователя
- `GET /admin/users/{user_id}/permissions` - Получить все права пользователя
- `GET /admin/roles/{role_id}/users` - Получить список пользователей с указанной ролью

#### Системная информация:
- `GET /admin/system-info` - Получить общую информацию о системе

### Демо-объекты (`/api/*`):
- `GET /api/products` - Просмотр продуктов (требует аутентификации)
- `POST /api/products` - Создание продукта (требует `create:products`)
- `DELETE /api/products/{product_id}` - Удаление продукта (Доступ: Требуется право delete:products (только у админа))

### Тестовые endpoints:
- `GET /api/test/public` - Публичный endpoint - доступен всем Тест: Должен работать без токена
- `GET /api/test/auth` - Защищенный endpoint - требует аутентификации Тест: Должен возвращать 401 без токена, 200 с токеном
- `GET /api/test/permission/users-read` - Endpoint с проверкой права read:users Тест: Должен возвращать 403 если нет прав
- `GET /api/test/admin` - Endpoint только для администраторов Тест: Должен возвращать 403 для обычных пользователей

### Информационные endpoints:
- `GET /api/me` - Полная информация о текущем пользователе
- `GET /api/check-permission/{resource}/{action}` - Проверка конкретного права у пользователя
- `GET /health` - Health check сервиса
- `GET /test-db` - Проверка состояния БД
- `GET /db-structure` - Возвращает структуру базы данных

## Примеры использования

### 1. Регистрация нового пользователя
```
curl -X POST "http://localhost:8000/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "newuser@example.com",
    "password": "password123",
    "password_confirm": "password123",
    "first_name": "Иван",
    "last_name": "Иванов"
  }'
```

### 2. Вход в систему
```
curl -X POST "http://localhost:8000/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=user@example.com&password=user123"
```

### 3. Получение информации о себе (с токеном)
```
curl -X GET "http://localhost:8000/auth/me" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

### 4. Создание продукта (требуются права)
```
curl -X POST "http://localhost:8000/api/products" \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name": "Новый продукт", "price": 1000, "category": "тест"}'
```

### 5. Проверка права доступа
```
curl -X GET "http://localhost:8000/api/check-permission/products/read" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Ошибки системы

### 401 Unauthorized:
Возвращается когда:
- Нет заголовка Authorization
- Неверный/просроченный JWT токен
- Пользователь не активен (мягкое удаление)
- Сессия не найдена или не активна

### 403 Forbidden:
Возвращается когда:
- У пользователя нет нужных прав для доступа к ресурсу
- Обычный пользователь пытается получить доступ к админскому API

## Особенности реализации

### Мягкое удаление (Soft Delete):
- При удалении аккаунта устанавливается `is_active = False`
- Пользователь не может войти в систему
- Данные сохраняются в базе для возможного восстановления
- Устанавливается `deleted_at` с текущей датой

### Сессии:
- Хранятся в базе данных (таблица `user_sessions`)
- JWT токен + запись в БД для дополнительной безопасности
- Автоматическое удаление просроченных сессий
- Возможность принудительного завершения всех сессий пользователя

### Безопасность:
- Пароли хешируются с использованием bcrypt
- JWT токены с ограниченным временем жизни (30 минут)
- Проверка активности сессий в БД
- Защита от SQL-инъекций через SQLAlchemy
- Валидация входных данных через Pydantic

### Система прав доступа:
- Ролевая модель с гибкими правилами
- Разрешения в формате `действие:ресурс`
- Суперпользователи имеют доступ ко всем операциям
- Возможность настройки прав через админский API

## Структура проекта
```
auth_system/
|-- app/                    # Основной код приложения
|   |__ main.py              # Основное приложение FastAPI
|   |__ database.py          # Настройка БД (SQLite)
|   |__ core/                # Основные утилиты и конфигурация
|   |   |__ security.py       # Безопасность: JWT, хеширование паролей
|   |   |__ permissions.py    # Проверка прав доступа
|   |   |__ init_data.py      # Тестовые данные при запуске
|   |__ models/              # Модели базы данных (SQLAlchemy)
|   |   |__ __init__.py
|   |   |__ user.py           # Модель User
|   |   |__ role.py           # Модель Role
|   |   |__ resource.py       # Модель Resource
|   |   |__ permission.py     # Модель Permission
|   |   |__ access_rule.py    # Модель AccessRule (правила доступа)
|   |   |__ user_session.py   # Модель UserSession
|   |   |__ user_role.py      # Таблица связи user_roles
|   |   |__ base.py           # Базовый класс для всех моделей
|   |__ schemas/             # Схемы Pydantic для валидации
|   |   |__ __init__.py
|   |   |__ user.py           # Схемы User
|   |   |__ auth.py           # Схемы аутентификации
|   |   |__ admin.py          # Схемы админского API
|   |__ api/                 # API endpoints и зависимости
|   |   |__ dependencies.py   # Зависимости (проверка токенов, прав)
|   |   |__ routers/          # Роутеры (группы endpoints)
|   |   |   |__ __init__.py
|   |   |   |__ auth.py        # Роутер аутентификации
|   |   |   |__ admin.py       # Роутер админки
|   |__ crud/                # CRUD операции для работы с БД
|   |   |__ __init__.py
|   |   |__ user.py           # CRUD для пользователей
|   |   |__ admin.py          # CRUD для админских операций
|__ database/               # База данных SQLite
|   |__ auth.db             
|__ tests/                  # Тесты
|   |__ test_admin_api.py    # Тесты админского API
|   |__ test_final_complete.py   # Полное тестирование системы
|__ requirements.txt       # Зависимости Python
|__ SCHEMA.md              # Описание схемы БД
```

## Тестирование

### Тестовые скрипты:
1. **Полное тестирование**: `python test_final_complete.py`
2. **Тестирование админки**: `python test_admin_api.py`

### Ручное тестирование через cURL:
```
curl http://localhost:8000/api/test/public

curl -X POST "http://localhost:8000/auth/login" \
  -d "username=admin@example.com&password=admin123"

curl -H "Authorization: Bearer TOKEN" http://localhost:8000/api/test/admin
```

