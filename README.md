# Student Planner API

Бэкенд-сервис для управления студенческими задачами с интеграцией внешних данных.

## Возможности

- Аутентификация пользователей с JWT
- Управление задачами (CRUD операции)
- Импорт внешних данных (праздники, погода, новости)
- Кеширование Redis с событийной инвалидацией
- Структурированное JSON-логирование с контекстом
- Трассировка запросов и мониторинг
- Dependency Injection для всех компонентов
- Фоновые задачи (автоимпорт, очистка, напоминания)
- Пул соединений MongoDB и Redis

## Переменные окружения

### Фоновые задачи
- SCHEDULER_ENABLED=true
- AUTO_IMPORT_ENABLED=false
- AUTO_IMPORT_INTERVAL_MINUTES=60
- CLEANUP_ENABLED=true
- CLEANUP_INTERVAL_HOURS=24
- CLEANUP_EXPIRED_DAYS=90
- REMINDERS_ENABLED=true
- REMINDER_CHECK_INTERVAL_MINUTES=15
- REMINDER_BEFORE_MINUTES=30

### Пул соединений
- MONGO_POOL_SIZE=10
- REDIS_POOL_SIZE=10

### Аутентификация
- JWT_SECRET=dev-secret-change-me-32-characters-minimum
- JWT_ALG=HS256  
- JWT_EXPIRE_MINUTES=60

### База данных
- MONGO_DSN=mongodb://localhost:27017
- MONGO_DB=planner
- DISABLE_MONGO_STARTUP=0

### Кеширование
- REDIS_URL=redis://localhost:6379/0
- CACHE_ENABLED=true
- CACHE_TTL_SECONDS=900
- CACHE_MAX_BYTES=1048576
- CACHE_TTL_TASKS=900
- CACHE_TTL_PREVIEW=300

### Логирование
- LOG_LEVEL=INFO
- LOG_FORMAT=json
- LOG_FILE_PATH=logs/app.log
- LOG_ROTATE_MB=10
- LOG_BACKUP_COUNT=5

### HTTP
- HTTP_TIMEOUT=10
- HTTP_MAX_CONNECTIONS=10
- CORS_ALLOW_ORIGINS=*

### Приложение
- APP_NAME=studplanner
- APP_ENV=dev

## Запуск

1. Установите зависимости:
```
pip install -r requirements.txt
```
2. Настройте переменные окружения:
```
cp example.env .env
```

3. Запустите приложение:
```
uvicorn src.app.main:app --reload
```

## API Endpoints

### Аутентификация
- POST /auth/register - регистрация
- POST /auth/jwt/login - вход

### Задачи
- GET /tasks - список задач
- POST /tasks - создание задачи
- GET /tasks/{id} - получить задачу
- PATCH /tasks/{id} - обновить задачу
- DELETE /tasks/{id} - удалить задачу

### Импорт
- POST /import/nager - импорт праздников
- POST /import/weather - импорт погоды
- POST /import/news - импорт новостей

## Логирование

Приложение использует структурированное JSON-логирование с автоматическим обогащением контекстом:

- Логи пишутся в STDOUT и файл logs/app.log
- Ротация логов по размеру файла (10MB)
- Автоматическое добавление request_id, user_id, HTTP-контекста
- Маскировка чувствительных данных

## Кеширование

- GET-запросы кешируются в Redis
- Инвалидация кеша при изменении данных (CRUD, импорт)
- Индексные множества для предотвращения Cache Bloat
- Защита от race conditions при инвалидации

Заголовок X-Cache в ответах указывает на попадание в кеш (HIT/MISS).