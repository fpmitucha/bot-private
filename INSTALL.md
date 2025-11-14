# Инструкция по установке

## Требования

- Python 3.11 или выше
- PostgreSQL 14 или выше
- Telegram Bot Token (получить у @BotFather)
- Telegram API credentials (получить на https://my.telegram.org)

## Шаг 1: Установка Python зависимостей

```bash
# Создайте виртуальное окружение
python -m venv venv

# Активируйте виртуальное окружение
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Установите зависимости
pip install -r requirements.txt
```

## Шаг 2: Настройка PostgreSQL

### Windows (PostgreSQL установлен):

```sql
-- Откройте pgAdmin или psql
CREATE DATABASE telegram_bot;
CREATE USER bot_user WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE telegram_bot TO bot_user;
```

### Linux/Mac:

```bash
# Войдите в PostgreSQL
sudo -u postgres psql

# Выполните команды
CREATE DATABASE telegram_bot;
CREATE USER bot_user WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE telegram_bot TO bot_user;
\q
```

## Шаг 3: Настройка переменных окружения

Создайте файл `.env` в корне проекта:

```env
# Telegram Bot Configuration
BOT_TOKEN=your_bot_token_from_botfather
ADMIN_IDS=your_telegram_id

# Telegram API (для userbot функций)
API_ID=your_api_id
API_HASH=your_api_hash

# Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=telegram_bot
DB_USER=bot_user
DB_PASSWORD=your_secure_password

# YClients API (опционально)
YCLIENTS_BEARER_TOKEN=

# YooKassa (опционально, для платежей)
YOOKASSA_SHOP_ID=
YOOKASSA_SECRET_KEY=

# Encryption (сгенерируйте ключ)
ENCRYPTION_KEY=

# Application Settings
DEBUG=False
```

### Как получить необходимые данные:

#### 1. BOT_TOKEN
1. Откройте Telegram
2. Найдите @BotFather
3. Отправьте команду `/newbot`
4. Следуйте инструкциям
5. Скопируйте токен

#### 2. ADMIN_IDS (ваш Telegram ID)
1. Найдите @userinfobot в Telegram
2. Отправьте ему любое сообщение
3. Скопируйте ваш ID

#### 3. API_ID и API_HASH
1. Перейдите на https://my.telegram.org
2. Войдите с помощью вашего номера телефона
3. Перейдите в "API development tools"
4. Создайте новое приложение
5. Скопируйте `api_id` и `api_hash`

#### 4. ENCRYPTION_KEY
```python
# Запустите в Python:
from cryptography.fernet import Fernet
print(Fernet.generate_key().decode())
```

## Шаг 4: Инициализация базы данных

```bash
# Создайте таблицы в базе данных
python setup_db.py

# Создайте миграцию
alembic revision --autogenerate -m "Initial migration"

# Примените миграцию
alembic upgrade head
```

## Шаг 5: Запуск бота

```bash
# Запустите бота
python run.py

# Или через модуль
python -m bot.main
```

## Проверка работы

1. Найдите вашего бота в Telegram
2. Отправьте команду `/start`
3. Вы должны увидеть приветственное сообщение и главное меню

## Возможные проблемы

### Ошибка подключения к PostgreSQL

**Проблема:** `could not connect to server`

**Решение:**
- Убедитесь, что PostgreSQL запущен
- Проверьте настройки в `.env` файле
- Проверьте, что база данных создана

### Ошибка импорта модулей

**Проблема:** `ModuleNotFoundError`

**Решение:**
```bash
# Переустановите зависимости
pip install --upgrade -r requirements.txt
```

### Ошибка токена бота

**Проблема:** `Unauthorized`

**Решение:**
- Проверьте правильность `BOT_TOKEN` в `.env`
- Убедитесь, что токен не содержит лишних пробелов

## Дополнительные команды

```bash
# Создать новую миграцию после изменения моделей
alembic revision --autogenerate -m "description"

# Откатить последнюю миграцию
alembic downgrade -1

# Посмотреть статус миграций
alembic current

# Посмотреть историю миграций
alembic history
```

## Режим разработки

Для включения debug режима установите в `.env`:

```env
DEBUG=True
```

Это включит детальное логирование SQL запросов.

## Следующие шаги

После успешной установки вы можете:

1. Добавить клиентов через бота
2. Импортировать клиентов из txt файла
3. Настроить интеграцию с YClients (опционально)
4. Настроить платежную систему ЮKassa (опционально)
5. Подключить userbot функции (требует API_ID и API_HASH)

## Поддержка

При возникновении проблем проверьте:
- Логи бота (в консоли)
- Настройки `.env`
- Статус PostgreSQL
- Версию Python (должна быть 3.11+)

