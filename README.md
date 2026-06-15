# EF Test Task

Своя система аутентификации и авторизации на Django + DRF + Postgres.
Без коробочных механизмов доступа: свои токены, свой permission-слой, своя схема прав.

## Запуск в Docker

Это основной способ. Postgres и приложение поднимаются вместе, всё настраивается само.

    cp .env-example .env      # заполнить SECRET_KEY, JWT_SECRET_KEY, DB_PASSWORD
    docker compose up -d --build

Контейнер web при старте сам прогоняет migrate и seed_data, сервер слушает на
http://localhost:8000. Тестовые данные (роли, правило, пользователи) создаются
автоматически, руками ничего делать не нужно.

Если поменял .env, пересоздай контейнер: docker compose up -d --force-recreate.
Сбросить базу полностью: docker compose down -v и снова up.

## Запуск локально

Нужен запущенный Postgres. Настройки читаются из переменных окружения, поэтому задай
их под свою базу (DB_HOST=localhost, DB_USER, DB_PASSWORD, DB_NAME=database), плюс
SECRET_KEY и JWT_SECRET_KEY.

    poetry install
    python manage.py migrate
    python manage.py seed_data
    python manage.py runserver

seed_data локально нужно запустить вручную, чтобы появились тестовые данные. В Docker
эта команда уже в старте контейнера, поэтому там она не нужна.

Переменные окружения, которые читает приложение:
- SECRET_KEY, JWT_SECRET_KEY - ключи (JWT_SECRET_KEY используется для подписи токенов)
- DEBUG - True/False, по умолчанию False
- ALLOWED_HOSTS - список через запятую
- DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT - подключение к Postgres
- ACCESS_TOKEN_LIFETIME_MINUTES (5), REFRESH_TOKEN_LIFETIME_DAYS (7) - время жизни токенов

## Документация (Swagger)

Swagger UI лежит на http://localhost:8000/api/docs/, сама схема на /api/schema/.

Чтобы дёргать защищённые ручки из Swagger: залогинься через /api/v1/auth/login,
скопируй из ответа access, нажми Authorize и вставь токен (без слова Bearer).
Ручки сгруппированы по тегам, у запросов есть примеры.

## Тесты

Проект покрыт тестами (pytest + pytest-django) на всю функциональность ручек.
В Docker запускаются так:

    docker compose exec web pytest

Локально просто pytest, нужна доступная тестовая база.

## Линтеры

Подключены black (форматирование) и ruff (линт), конфиг в pyproject.toml.

    ruff check .
    black .

## Аутентификация

Своя, на таблице сессий, не на Django-сессиях и не на готовом JWT.

При логине создаётся UserSession с двумя токенами: access (по умолчанию 5 минут) и
refresh (7 дней). Сам токен подписан, это случайная строка и через точку HMAC-SHA256
по JWT_SECRET_KEY. В базе хранится только случайная часть, подпись проверяется ещё до
запроса в базу. Клиент шлёт заголовок Authorization: Bearer <access>.

CustomAuthentication проверяет подпись, находит сессию, смотрит срок и что юзер активен,
и кладёт его в request.user. refresh меняет старую пару на новую, logout удаляет текущую
сессию.

Удаление аккаунта мягкое: ставим is_active=False и убиваем все сессии. После этого юзер
не логинится и не проходит по токену.

## Права доступа

Модель ролевая. У пользователя одна роль, у роли список правил, что ей можно. Правило
это тройка (роль, ресурс, действие): например viewer может read у entity.

Таблицы:
- Role - роль (admin, viewer, guest)
- User.role - FK на роль
- AccessRule - роль, resource, action, уникальны вместе

resource и action это просто строки. Ресурсы у нас mock-овые, отдельных таблиц под них
нет, поэтому и справочников ресурсов/действий нет, правило под новый ресурс добавляется
через API, без миграций.

Проверка доступа:
1. superuser или роль admin - можно всё
2. нет роли - нельзя
3. иначе - можно, если есть подходящий AccessRule

Это лежит в permission-классе HasResourcePermission, а вьюха говорит какой ресурс и
действие ей нужны (required_resource, required_action). Менять роли и правила может
администратор через API (см. ниже).

Коды: 401 если не смогли понять кто это (нет или плохой токен), 403 если юзер понятен,
но правила на доступ нет. Разницу 401/403 даёт DRF, потому что у аутентификации задан
authenticate_header.

По умолчанию всё закрыто (глобальный дефолт IsAuthenticated), публичные ручки
(register, login, refresh) открываются явно.

## Тестовые данные

Роли admin, viewer, guest. Правило: viewer может read у entity.

Пользователи (email / пароль / роль):
- superuser@example.com / superuser_password / superuser
- admin@example.com / admin_password / admin
- viewer@example.com / viewer_password / viewer (видит entities)
- guest@example.com / guest_password / guest (не видит, ловит 403)

## Ручки

Префикс /api/v1.

Аутентификация и профиль (/auth):
- POST /auth/register - регистрация
- POST /auth/login - вход, выдаёт токены
- POST /auth/refresh - обновить токены по refresh
- POST /auth/logout - выход
- GET /auth/profile - свой профиль
- PATCH /auth/profile - поменять ФИО или email (роль и id менять нельзя)
- POST /auth/password - смена пароля, со старым паролем, остальные сессии гасятся
- POST /auth/profile/delete - мягко удалить себя

Управление юзерами (/users, только admin):
- POST /users/<pk>/role - сменить роль
- DELETE /users/<pk> - мягко удалить
- POST /users/<pk>/restore - восстановить

Управление правилами (/admin, только admin):
- GET /admin/permissions - список правил
- POST /admin/permissions - добавить правило {role, resource, action}
- DELETE /admin/permissions/<pk> - удалить правило

Mock-ресурсы:
- GET /entities - список объектов, нужен доступ entity:read

Документация:
- GET /api/schema/ - OpenAPI схема
- GET /api/docs/ - Swagger UI
