# Telegram Bot для Селлеров

Профессиональный Telegram бот для управления клиентской базой, рассылками и автоматизации работы в Telegram для селлеров.

## Функционал

- 💼 **Личный кабинет** - управление профилем, баланс, подписки
- 👥 **База клиентов** - хранение и управление клиентами, импорт из YClients
- 📧 **Рассылки** - массовые рассылки с инлайн-кнопками
- 🤖 **Userbot функции** - автореакции, автоответы, пересылка постов
- 💰 **Платежи** - интеграция с ЮKassa, автопродление подписок
- 🎁 **Реферальная система** - привлечение пользователей с бонусами

## Технологии

- Python 3.11+
- aiogram 3.x - основной бот
- Telethon - userbot функции
- PostgreSQL - база данных
- SQLAlchemy 2.x - ORM
- Alembic - миграции БД
- YooKassa - платежи

## Установка

### 1. Клонирование и настройка окружения

```bash
git clone <repository-url>
cd telegram-bot
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows
```

### 2. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 3. Настройка PostgreSQL

Создайте базу данных:

```sql
CREATE DATABASE telegram_bot;
CREATE USER bot_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE telegram_bot TO bot_user;
```

### 4. Настройка переменных окружения

Скопируйте `.env.example` в `.env` и заполните:

```bash
cp .env.example .env
```

Отредактируйте `.env` и укажите:
- `BOT_TOKEN` - токен от @BotFather
- `API_ID` и `API_HASH` - получите на https://my.telegram.org
- Данные для подключения к PostgreSQL
- Ключи API для YClients и YooKassa

### 5. Инициализация базы данных

```bash
alembic upgrade head
```

### 6. Запуск бота

```bash
python -m bot.main
```

## Структура проекта

```
project/
├── bot/                    # Основной бот
│   ├── handlers/          # Обработчики команд
│   ├── keyboards/         # Клавиатуры
│   ├── middlewares/       # Middleware
│   └── main.py           # Точка входа
├── userbot/               # Userbot функции
│   ├── client.py         # Telethon клиент
│   ├── handlers.py       # Обработчики событий
│   └── tasks.py          # Фоновые задачи
├── database/              # База данных
│   ├── models.py         # SQLAlchemy модели
│   └── database.py       # Подключение к БД
├── services/              # Сервисы
│   ├── yclients.py       # YClients API
│   ├── yookassa.py       # ЮKassa
│   └── mailing.py        # Рассылки
└── utils/                # Утилиты
    ├── config.py         # Конфигурация
    └── encryption.py     # Шифрование
```

## Использование

### Запуск бота

```bash
python -m bot.main
```

### Создание новой миграции

```bash
alembic revision --autogenerate -m "описание изменений"
```

### Применение миграций

```bash
alembic upgrade head
```

## Разработка

Бот разрабатывается поэтапно согласно плану:

1. ✅ Базовая инфраструктура
2. ✅ Личный кабинет
3. 🔄 База клиентов
4. ⏳ Рассылки
5. ⏳ Userbot функции
6. ⏳ Продвинутые функции
7. ⏳ Платежная интеграция
8. ⏳ Реферальная система

## Безопасность

- Session strings для userbot хранятся в зашифрованном виде
- Используйте сильные пароли для базы данных
- Не публикуйте файл `.env` в репозитории
- Регулярно обновляйте зависимости

## Лицензия

Proprietary - All rights reserved

## Контакты

По вопросам разработки и поддержки обращайтесь к администратору.

