# Контрольная работа №3

| | |
|---|---|
| **Дисциплина** | Технологии разработки серверных приложений |
| **Студент** | Брюханова Софья |
| **Семестр** | 4 семестр, 2025/2026 уч. год |

---

## Структура репозитория

```
kr3/
├── task_6_1/          # Задание 6.1 — Basic Auth, GET /login
│   ├── main.py
│   └── requirements.txt
├── task_6_2/          # Задание 6.2 — Basic Auth + bcrypt + /register
│   ├── main.py
│   └── requirements.txt
├── task_6_3/          # Задание 6.3 — Управление документацией DEV/PROD
│   ├── main.py
│   ├── requirements.txt
│   ├── .env.example
│   └── .env           ← (в .gitignore)
├── task_6_4/          # Задание 6.4 — JWT-аутентификация
│   ├── main.py
│   └── requirements.txt
├── task_6_5/          # Задание 6.5 — JWT + register + Rate Limiter
│   ├── main.py
│   └── requirements.txt
├── task_7_1/          # Задание 7.1 — RBAC (роли: admin / user / guest)
│   ├── main.py
│   └── requirements.txt
├── task_8_1/          # Задание 8.1 — SQLite, регистрация пользователей
│   ├── main.py
│   ├── database.py
│   └── requirements.txt
├── task_8_2/          # Задание 8.2 — SQLite, CRUD для Todo
│   ├── main.py
│   ├── database.py
│   └── requirements.txt
├── .gitignore
└── README.md
```

---

## Общий порядок установки и запуска

Для **каждого** задания шаги одинаковые:

```bash
cd task_X_Y

# Создать виртуальное окружение
python -m venv venv

# Активировать (Windows)
venv\Scripts\activate
# Активировать (Linux / macOS)
source venv/bin/activate

# Установить зависимости
pip install -r requirements.txt

# Запустить приложение
uvicorn main:app --reload --port 80XX
```

Порты по умолчанию:

| Задание | Порт | Swagger UI |
|---------|------|------------|
| 6.1 | 8061 | http://localhost:8061/docs |
| 6.2 | 8062 | http://localhost:8062/docs |
| 6.3 DEV | 8063 | http://localhost:8063/docs *(требует Basic Auth)* |
| 6.4 | 8064 | http://localhost:8064/docs |
| 6.5 | 8065 | http://localhost:8065/docs |
| 7.1 | 8071 | http://localhost:8071/docs |
| 8.1 | 8081 | http://localhost:8081/docs |
| 8.2 | 8082 | http://localhost:8082/docs |

---

## Задание 6.1 — Basic Auth, защищённый GET /login

**Что реализовано:** эндпоинт `GET /login` защищён HTTP Basic Authentication.
Учётные данные захардкожены в `main.py`: `admin` / `secret`.

### Запуск

```bash
cd task_6_1
uvicorn main:app --reload --port 8061
```

### Тестирование

**Через Swagger (`http://localhost:8061/docs`):**
1. Нажмите `GET /login` → **Try it out** → **Execute**
2. Браузер покажет диалог ввода — введите `admin` / `secret`
3. Ответ: `{"message": "You got my secret, welcome"}`

**Через curl:**
```bash
# Успешный вход
curl -u admin:secret http://localhost:8061/login

# Неверный пароль → 401
curl -u admin:wrong http://localhost:8061/login

# Без авторизации → 401
curl http://localhost:8061/login
```

---

## Задание 6.2 — Basic Auth + bcrypt + /register

**Что реализовано:**
- Pydantic-модели `UserBase`, `User`, `UserInDB` (без открытого пароля в БД)
- Хеширование паролей через `passlib` + `bcrypt`
- Защита от тайминг-атак через `secrets.compare_digest`
- `POST /register` — регистрация пользователя
- `GET /login` — аутентификация, зависимость `auth_user`
- Заголовок `WWW-Authenticate: Basic` для повторного ввода credentials в браузере

### Запуск

```bash
cd task_6_2
uvicorn main:app --reload --port 8062
```

### Тестирование

**Через Swagger (`http://localhost:8062/docs`):**

1. `POST /register` → Try it out:
   ```json
   { "username": "alice", "password": "correctpass" }
   ```
   Ответ: `{"message": "User 'alice' registered successfully"}`

2. `GET /login` → Try it out → Execute
   В диалоге Basic Auth введите `alice` / `correctpass`
   Ответ: `{"message": "You got my secret, welcome"}`

3. Введите неверный пароль → ответ 401, браузер снова покажет диалог

**Через curl:**
```bash
# Регистрация
curl -X POST http://localhost:8062/register \
  -H "Content-Type: application/json" \
  -d '{"username":"user1","password":"correctpass"}'

# Успешный логин
curl -u user1:correctpass http://localhost:8062/login

# Неверный пароль → 401
curl -u user1:wrongpass http://localhost:8062/login
```

---

## Задание 6.3 — Управление документацией (DEV / PROD)

**Что реализовано:**
- Режим из переменной окружения `MODE` (`DEV` или `PROD`)
- **DEV:** `/docs` и `/openapi.json` защищены Basic Auth (credentials из `.env`). `/redoc` скрыт
- **PROD:** `/docs`, `/openapi.json`, `/redoc` возвращают **404 Not Found**
- Переиспользованы `/register` и `/login` из задания 6.2 (принцип DRY)

### Настройка окружения

```bash
cd task_6_3
cp .env.example .env
```

Содержимое `.env`:
```
MODE=DEV
DOCS_USER=admin
DOCS_PASSWORD=secret
```

### Запуск

```bash
uvicorn main:app --reload --port 8063
```

### Тестирование

**DEV-режим:**
```bash
# Открыть /docs в браузере — появится диалог Basic Auth
# Введите: admin / secret
# http://localhost:8063/docs

# Через curl
curl -u admin:secret http://localhost:8063/docs

# /redoc → 404
curl http://localhost:8063/redoc

# Зарегистрировать пользователя и войти
curl -X POST http://localhost:8063/register \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"pass123"}'

curl -u alice:pass123 http://localhost:8063/login
```

**PROD-режим** (смените `MODE=PROD` в `.env`, перезапустите):
```bash
curl http://localhost:8063/docs         # → 404
curl http://localhost:8063/openapi.json # → 404
curl http://localhost:8063/redoc        # → 404
```

---

## Задание 6.4 — JWT-аутентификация

**Что реализовано:**
- `POST /login` — принимает JSON `{username, password}`, возвращает JWT-токен (срок 30 мин)
- `GET /protected_resource` — требует заголовок `Authorization: Bearer <token>`
- Проверка токена: подпись, срок действия, формат
- `authenticate_user` — заглушка на `random.choice` (по условию задания)

### Запуск

```bash
cd task_6_4
uvicorn main:app --reload --port 8064
```

### Тестирование

**Через Swagger (`http://localhost:8064/docs`):**

1. `POST /login` → Try it out:
   ```json
   { "username": "john", "password": "anypassword" }
   ```
   > Поскольку `authenticate_user` случайная — при 401 просто нажмите Execute ещё раз

2. Скопируйте `access_token` из ответа

3. `GET /protected_resource` → Try it out
   В поле `authorization` введите: `Bearer <вставьте_токен>`
   Ответ: `{"message": "Access granted", "user": "john"}`

**Через curl:**
```bash
# Получить токен
TOKEN=$(curl -s -X POST http://localhost:8064/login \
  -H "Content-Type: application/json" \
  -d '{"username":"john","password":"secret"}' \
  | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('access_token',''))")

echo "Token: $TOKEN"

# Защищённый ресурс
curl http://localhost:8064/protected_resource \
  -H "Authorization: Bearer $TOKEN"

# Без токена → 401
curl http://localhost:8064/protected_resource
```

---

## Задание 6.5 — JWT + Регистрация + Rate Limiter

**Что реализовано:**
- `POST /register` — регистрация, хеш bcrypt. Лимит: **1 запрос/мин**
- `POST /login` — аутентификация + JWT. Лимит: **5 запросов/мин**
- `GET /protected_resource` — доступ по JWT
- `secrets.compare_digest` для сравнения username (защита от тайминг-атак)
- Rate limiting через `slowapi` (429 при превышении)

### Запуск

```bash
cd task_6_5
uvicorn main:app --reload --port 8065
```

### Тестирование

**Через Swagger (`http://localhost:8065/docs`):**

1. `POST /register`:
   ```json
   { "username": "alice", "password": "qwerty123" }
   ```
   Ответ (201): `{"message": "New user created"}`

2. `POST /register` с тем же именем:
   Ответ (409): `{"detail": "User already exists"}`

3. `POST /login`:
   ```json
   { "username": "alice", "password": "qwerty123" }
   ```
   Ответ (200): `{"access_token": "eyJ...", "token_type": "bearer"}`

4. `GET /protected_resource` с заголовком `Bearer <токен>`
   Ответ (200): `{"message": "Access granted", "user": "alice"}`

**Через curl:**
```bash
# Регистрация
curl -X POST http://localhost:8065/register \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"qwerty123"}'

# Логин
curl -X POST http://localhost:8065/login \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"qwerty123"}'

# Неверный пароль → 401
curl -X POST http://localhost:8065/login \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"wrongpass"}'

# Несуществующий пользователь → 404
curl -X POST http://localhost:8065/login \
  -H "Content-Type: application/json" \
  -d '{"username":"ghost","password":"any"}'

# Повторная регистрация → 409
curl -X POST http://localhost:8065/register \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"other"}'
```

---

## Задание 7.1 — RBAC (управление доступом на основе ролей)

**Что реализовано:**

| Роль | create | read | update | delete |
|------|:------:|:----:|:------:|:------:|
| `admin` | ✅ | ✅ | ✅ | ✅ |
| `user`  | ❌ | ✅ | ✅ | ❌ |
| `guest` | ❌ | ✅ | ❌ | ❌ |

Эндпоинты:

| Метод | Путь | Минимальная роль |
|-------|------|-----------------|
| POST | `/register` | — |
| POST | `/login` | — |
| GET | `/roles/permissions` | — (публичный) |
| GET | `/protected_resource` | guest |
| GET | `/guest/resource` | guest |
| GET | `/user/resource/{id}` | user |
| PUT | `/user/resource/{id}` | user |
| POST | `/admin/resource` | admin |
| DELETE | `/admin/resource/{id}` | admin |

### Запуск

```bash
cd task_7_1
uvicorn main:app --reload --port 8071
```

### Тестирование

**Через Swagger (`http://localhost:8071/docs`):**

1. `GET /roles/permissions` — справочник ролей (без авторизации)

2. Зарегистрировать трёх пользователей:
   ```json
   POST /register  →  { "username": "superadmin", "password": "admin123", "role": "admin" }
   POST /register  →  { "username": "regular",    "password": "user123",  "role": "user"  }
   POST /register  →  { "username": "visitor",    "password": "guest123", "role": "guest" }
   ```

3. `POST /login` для каждого → получить три токена

4. Проверить ограничения:
   - `POST /admin/resource` с токеном admin → **200**
   - `POST /admin/resource` с токеном guest → **403**
   - `PUT /user/resource/1` с токеном user → **200**
   - `PUT /user/resource/1` с токеном guest → **403**
   - `DELETE /admin/resource/1` с токеном user → **403**

**Через curl:**
```bash
# Регистрация admin
curl -X POST http://localhost:8071/register \
  -H "Content-Type: application/json" \
  -d '{"username":"superadmin","password":"admin123","role":"admin"}'

# Логин admin, сохранить токен
ADMIN_TOKEN=$(curl -s -X POST http://localhost:8071/login \
  -H "Content-Type: application/json" \
  -d '{"username":"superadmin","password":"admin123"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# Регистрация guest
curl -X POST http://localhost:8071/register \
  -H "Content-Type: application/json" \
  -d '{"username":"visitor","password":"guest123","role":"guest"}'

GUEST_TOKEN=$(curl -s -X POST http://localhost:8071/login \
  -H "Content-Type: application/json" \
  -d '{"username":"visitor","password":"guest123"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# Admin создаёт ресурс → 200
curl -X POST http://localhost:8071/admin/resource \
  -H "Authorization: Bearer $ADMIN_TOKEN"

# Guest пытается создать → 403
curl -X POST http://localhost:8071/admin/resource \
  -H "Authorization: Bearer $GUEST_TOKEN"
```

---

## Задание 8.1 — SQLite, регистрация пользователей

**Что реализовано:**
- `database.py` — подключение к SQLite, создание таблицы `users` (id, username, password)
- `main.py` — Pydantic-модель `User`, эндпоинт `POST /register`
- Таблица создаётся автоматически при старте приложения
- Пароль хранится в открытом виде (по условию задания)

### Запуск

```bash
cd task_8_1
uvicorn main:app --reload --port 8081
```

### Тестирование

**Через Swagger (`http://localhost:8081/docs`):**

1. `POST /register` → Try it out:
   ```json
   { "username": "test_user", "password": "12345" }
   ```
   Ответ: `{"message": "User registered successfully!"}`

**Через curl:**
```bash
curl -X POST http://localhost:8081/register \
  -H "Content-Type: application/json" \
  -d '{"username":"test_user","password":"12345"}'
```

**Проверка данных в БД:**
```bash
# Через терминал
sqlite3 users.db "SELECT * FROM users;"

# Или откройте users.db в DB Browser for SQLite (https://sqlitebrowser.org/)
```

---

## Задание 8.2 — SQLite, CRUD для Todo

**Что реализовано:**

| Метод | Путь | Описание | Код |
|-------|------|----------|-----|
| POST | `/todos` | Создать задачу | 201 |
| GET | `/todos/{id}` | Получить по ID | 200 / 404 |
| GET | `/todos` | Список всех задач | 200 |
| PUT | `/todos/{id}` | Обновить задачу | 200 / 404 |
| DELETE | `/todos/{id}` | Удалить задачу | 200 / 404 |

### Запуск

```bash
cd task_8_2
uvicorn main:app --reload --port 8082
```

### Тестирование

**Через Swagger (`http://localhost:8082/docs`) — рекомендуемый порядок:**

1. **Создать** — `POST /todos`:
   ```json
   { "title": "Buy groceries", "description": "Milk, eggs, bread" }
   ```
   Ответ (201):
   ```json
   { "id": 1, "title": "Buy groceries", "description": "Milk, eggs, bread", "completed": false }
   ```

2. **Получить** — `GET /todos/1`

3. **Список** — `GET /todos`

4. **Обновить** — `PUT /todos/1`:
   ```json
   { "title": "Buy groceries", "description": "Milk, eggs, bread", "completed": true }
   ```

5. **Удалить** — `DELETE /todos/1`

6. **Получить после удаления** — `GET /todos/1` → **404 Not Found**

**Через curl:**
```bash
# Создать
curl -X POST http://localhost:8082/todos \
  -H "Content-Type: application/json" \
  -d '{"title":"Buy groceries","description":"Milk, eggs, bread"}'

# Получить по ID
curl http://localhost:8082/todos/1

# Все задачи
curl http://localhost:8082/todos

# Обновить
curl -X PUT http://localhost:8082/todos/1 \
  -H "Content-Type: application/json" \
  -d '{"title":"Buy groceries","description":"Milk, eggs, bread","completed":true}'

# Удалить
curl -X DELETE http://localhost:8082/todos/1

# После удаления → 404
curl http://localhost:8082/todos/1
```

---

## Переменные окружения

Только задание 6.3 использует `.env`. Остальные задания переменных окружения не требуют.

**task_6_3/.env.example:**
```
MODE=DEV
DOCS_USER=admin
DOCS_PASSWORD=secret
```

Скопируйте в `.env` и при необходимости измените значения.
Файл `.env` находится в `.gitignore` и **не публикуется** в репозитории.

---

## .gitignore

```gitignore
# Environment variables with secrets
.env
*.env.local
*.env.production

# Database files
*.db
*.sqlite3

# Python
__pycache__/
*.pyc
venv/
```