# Лабораторная работа №4. Регистрация пользователя и дискреционная модель доступа

**Дисциплина:** Программно-аппаратные средства защиты информации (ПАСЗИ)  
**Вариант 2:** дискреционная модель разграничения доступа (DAC)  
**Авторы:** Трушкина Анна Владимировна, Гадирова Халида Рамизовна

## 1. Описание проекта

Веб-приложение реализует регистрацию и аутентификацию пользователей, хранение паролей в виде хэшей и управление доступом к ресурсам. Владелец каждого ресурса самостоятельно определяет права других пользователей на чтение, изменение и удаление.

| Компонент | Технологии |
|---|---|
| Frontend | React 18, TypeScript, Vite, nginx |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, Alembic |
| База данных | PostgreSQL 16 |
| Хэширование | Argon2id (argon2-cffi), опционально bcrypt |
| Аутентификация | JWT, HS256 |
| Тестирование | pytest, httpx |
| Контейнеризация | Docker, Docker Compose |

## 2. Запуск приложения

Необходимо установить Docker с поддержкой Docker Compose. Команды ниже предназначены для PowerShell на Windows и выполняются из корневого каталога проекта.

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Копирование `.env.example` необходимо только при первоначальной настройке, если требуется изменить параметры по умолчанию. Не перезаписывайте уже настроенный `.env`.

При запуске PostgreSQL проходит проверку готовности, после чего backend автоматически применяет миграции Alembic и запускает Uvicorn. Frontend обслуживается nginx.

| Сервис | Адрес |
|---|---|
| Веб-интерфейс | http://localhost:3000 |
| Регистрация | http://localhost:3000/register |
| Вход | http://localhost:3000/login |
| Swagger UI | http://localhost:8000/docs |
| Проверка работоспособности | http://localhost:8000/api/health |

В отдельном окне PowerShell можно проверить состояние контейнеров:

```powershell
docker compose ps
```

Остановка приложения:

```powershell
docker compose down
```

## 3. Структура проекта

```text
.
├── docker-compose.yml
├── .env.example
├── .gitignore
├── README.md
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── alembic/versions/0001_initial.py
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── security.py
│   │   ├── logging_config.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── access.py
│   │   ├── deps.py
│   │   └── routers/
│   │       ├── auth.py
│   │       └── resources.py
│   └── tests/
└── frontend/
    ├── Dockerfile
    ├── nginx.conf.template
    └── src/pages/  # Register, Login, Resources, Scenario
```

## 4. Регистрация и аутентификация

Форма `/register` отправляет запрос `POST /api/register`. Backend проверяет данные, вычисляет хэш пароля и сохраняет запись в PostgreSQL.

| Поле | Требования |
|---|---|
| login | 3–32 символа: латинские буквы, цифры, точка, нижнее подчёркивание и дефис; уникальность |
| password | 8–128 символов, заглавная и строчная буквы, цифра и специальный символ |

| Код HTTP | Значение |
|---|---|
| 201 | Пользователь создан |
| 422 | Ошибка валидации |
| 409 | Логин уже занят |
| 401 | Ошибка аутентификации |
| 403 | Недостаточно прав |

После успешного входа через `POST /api/login` сервер возвращает JWT-токен (`access_token`). Защищённые запросы содержат заголовок `Authorization: Bearer <token>`.

### Проверка регистрации через curl в PowerShell

Пример использует отдельный демонстрационный логин и условный тестовый пароль. При повторном запуске выберите новый свободный логин.

```powershell
$API = "http://localhost:8000/api"

# Успешная регистрация: 201
'{"login":"demo_readme","password":"Demo!Pass123"}' | curl.exe -i -s -X POST "$API/register" -H "Content-Type: application/json" --data-binary '@-'

# Слабый пароль: 422
'{"login":"demo_weak","password":"weak"}' | curl.exe -i -s -X POST "$API/register" -H "Content-Type: application/json" --data-binary '@-'

# Повторная регистрация: 409
'{"login":"demo_readme","password":"Demo!Pass123"}' | curl.exe -i -s -X POST "$API/register" -H "Content-Type: application/json" --data-binary '@-'
```

## 5. База данных

| Таблица | Поля |
|---|---|
| users | id, login, password_hash, created_at |
| resources | id, title, content, owner_id, created_at, updated_at |
| resource_permissions | user_id, resource_id, can_read, can_update, can_delete |
| alembic_version | version_num |

Уникальный индекс `ix_users_login` предотвращает дублирование логинов. Таблица `resource_permissions` имеет составной первичный ключ `(user_id, resource_id)`.

Проверка структуры и хранения паролей:

```powershell
docker compose exec db psql -U app -d app -c '\dt'
docker compose exec db psql -U app -d app -c '\d users'
docker compose exec db psql -U app -d app -c "SELECT id, login, password_hash, created_at FROM users;"
```

Пароли хранятся в виде хэшей Argon2id. Не публикуйте выгрузки реальной базы данных.

## 6. Дискреционная модель доступа (DAC)

Правила принятия решения реализованы на backend в `backend/app/access.py`:

- Владелец ресурса может читать, изменять и удалять ресурс, выдавать и отзывать права.
- Остальным пользователям доступны только явно предоставленные операции.
- При отсутствии разрешения действует принцип default deny: сервер возвращает HTTP 403.
- Права чтения, изменения и удаления независимы.
- Проверка выполняется сервером независимо от состояния элементов интерфейса.

### 6.1. Демонстрация через веб-интерфейс

В ходе ручной проверки использовался ресурс **«VALORANT: обновление 13.10»** (ID 6 в демонстрационной базе).

| Пользователь | Роль | Чтение | Изменение | Удаление |
|---|---|---|---|---|
| Dotka_anya2 | Владелец | Да | Да | Да |
| Nikitosik67 | Пользователь с правом чтения | Да | Нет | Нет |
| Ya_lublyu_mamochek | Пользователь без разрешённых операций | Нет | Нет | Нет |

Для воспроизведения необходимо зарегистрировать пользователей, войти под владельцем, создать ресурс и выдать второму пользователю только право чтения. Третьему пользователю не предоставлять разрешённых операций. Пароли демонстрационных аккаунтов не публикуются.

Во вкладке «Сценарий» также предусмотрена автоматическая проверка модели доступа. Для запуска нажмите «Запустить сценарий».

### 6.2. Проверка модели через curl

Команды рассчитаны на уже созданных пользователей и ресурс. Для получения токенов введите пароли своих тестовых аккаунтов по запросу PowerShell.

```powershell
$API = "http://localhost:8000/api"

function Get-LabToken($login) {
    $secure = Read-Host "Password for $login" -AsSecureString
    $credential = New-Object System.Management.Automation.PSCredential($login, $secure)
    $body = @{login=$login; password=$credential.GetNetworkCredential().Password} | ConvertTo-Json -Compress
    (Invoke-RestMethod -Method Post -Uri "$API/login" -ContentType "application/json" -Body $body).access_token
}

$A = Get-LabToken 'Dotka_anya2'
$B = Get-LabToken 'Nikitosik67'
$C = Get-LabToken 'Ya_lublyu_mamochek'

# Определение ID ресурса владельца
curl.exe -s "$API/resources" -H "Authorization: Bearer $A"

# Указать фактический ID (6 использовался в отчёте)
$RID = 6

# Разрешённое чтение: 200
curl.exe -s -i "$API/resources/$RID" -H "Authorization: Bearer $B"

# Запрещённое чтение: 403
curl.exe -s -i "$API/resources/$RID" -H "Authorization: Bearer $C"

# Запрещённое изменение: 403
'{"content":"Test"}' | curl.exe -s -i -X PUT "$API/resources/$RID" -H "Authorization: Bearer $B" -H "Content-Type: application/json" --data-binary '@-'

# Попытка выдачи прав не владельцем: 403
'{"login":"Ya_lublyu_mamochek","can_read":true,"can_update":false,"can_delete":false}' | curl.exe -s -i -X POST "$API/resources/$RID/permissions" -H "Authorization: Bearer $B" -H "Content-Type: application/json" --data-binary '@-'
```

| Проверка | Ожидаемый результат |
|---|---|
| Чтение пользователем с разрешением | 200 OK |
| Чтение пользователем без разрешения | 403 Forbidden |
| Изменение пользователем с правом только на чтение | 403 Forbidden |
| Выдача прав пользователем, не являющимся владельцем | 403 Forbidden |

### 6.3. Проверка сохранённых прав в PostgreSQL

```powershell
docker compose exec db psql -U app -d app -c "SELECT u.login, p.resource_id, p.can_read, p.can_update, p.can_delete FROM resource_permissions p JOIN users u ON u.id = p.user_id;"
```

В ходе демонстрации для ресурса ID 6 получены следующие значения:

| login | resource_id | can_read | can_update | can_delete |
|---|---:|---|---|---|
| Nikitosik67 | 6 | t | f | f |
| Ya_lublyu_mamochek | 6 | f | f | f |

## 7. REST API

| Метод | Путь | Назначение |
|---|---|---|
| POST | `/api/register` | Регистрация |
| POST | `/api/login` | Вход и получение токена |
| GET | `/api/me` | Текущий пользователь |
| GET | `/api/resources` | Список доступных ресурсов |
| POST | `/api/resources` | Создание ресурса |
| GET | `/api/resources/{id}` | Чтение |
| PUT | `/api/resources/{id}` | Изменение |
| DELETE | `/api/resources/{id}` | Удаление |
| POST | `/api/resources/{id}/permissions` | Выдача или обновление прав владельцем |
| GET | `/api/resources/{id}/permissions` | Просмотр выданных прав владельцем |
| DELETE | `/api/resources/{id}/permissions/{login}` | Отзыв прав владельцем |
| GET | `/api/health` | Проверка работоспособности |

Интерактивная документация доступна по адресу http://localhost:8000/docs.

## 8. Механизмы безопасности

- **Хэширование паролей:** Argon2id с индивидуальной случайной солью. Параметры `ARGON2_TIME_COST`, `ARGON2_MEMORY_COST` и `ARGON2_PARALLELISM` задаются через окружение. Дополнительно предусмотрена схема bcrypt.
- **Уникальность логина:** обеспечивается индексом PostgreSQL; конфликт регистрации обрабатывается с кодом 409.
- **Аутентификация:** JWT с алгоритмом HS256, ключом `SECRET_KEY` и ограниченным сроком действия `TOKEN_TTL_MINUTES`.
- **Контроль доступа:** сервер проверяет права перед каждой защищённой операцией.
- **Защита от SQL-инъекций:** использование параметризованных запросов SQLAlchemy ORM.
- **Обработка ошибок входа:** единое сообщение при неверном логине или пароле; предусмотрена фиктивная проверка хэша для несуществующего логина.
- **Логирование:** пароли не должны включаться в ответы API и журналы приложения.
- **Конфигурация:** реальные секреты хранятся вне репозитория в `.env`; публикуется только `.env.example`. В production запрещён секретный ключ по умолчанию.

Проект предназначен для локальной учебной демонстрации. Для публичного развёртывания необходимы дополнительные меры защиты, включая HTTPS и безопасную конфигурацию секретов.

## 9. Логирование

Backend записывает структурированные JSON-логи в stdout.

| Событие | Назначение |
|---|---|
| user_registered | Успешная регистрация |
| register_duplicate_login | Повторная регистрация занятого логина |
| validation_failed | Ошибка валидации |
| permission_granted | Выдача прав |
| access_granted | Разрешение операции |
| access_denied | Отказ в доступе |

Уровень INFO используется для регистрации штатных событий и решений о доступе; ERROR — для ошибок регистрации, валидации, входа и необработанных исключений согласно описанию реализации.

Просмотр журнала:

```powershell
docker compose logs --tail=40 backend
```

Фильтрация последних двух записей каждого типа, если они присутствуют в журнале:

```powershell
$logs = docker compose logs --no-log-prefix backend 2>&1
foreach ($event in @("user_registered","register_duplicate_login","validation_failed","permission_granted","access_granted","access_denied")) {
    $logs | Select-String ('"event"\s*:\s*"' + $event + '"') | Select-Object -Last 2
}
```

## 10. Автоматическое тестирование

Запуск тестов:

```powershell
docker compose run --rm --no-deps backend pytest -v
```

Тесты используют SQLite в памяти и не требуют отдельного запущенного PostgreSQL.

| Файл | Проверяемые сценарии |
|---|---|
| `test_registration.py` | Регистрация, хэширование, уникальность логина, валидация, разные соли, отсутствие паролей в логах |
| `test_access_dac.py` | Разрешённый и запрещённый доступ, проверка владельца, независимость прав, отзыв прав, список ресурсов, запрос без токена |

## 11. Миграции

Миграции применяются автоматически при запуске backend. При необходимости их можно применить вручную:

```powershell
docker compose exec backend alembic upgrade head
```

## 12. Репозиторий

Репозиторий содержит исходный код frontend и backend, конфигурацию Docker Compose, миграции и автоматические тесты. Файлы с реальными секретами, паролями и данными пользователей не должны публиковаться.
