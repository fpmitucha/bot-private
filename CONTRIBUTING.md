# Руководство по разработке

## Структура проекта

```
project/
├── bot/                    # Основной бот
│   ├── handlers/          # Обработчики команд и callback
│   │   ├── start.py       # Стартовая команда и главное меню
│   │   ├── cabinet.py     # Личный кабинет
│   │   ├── clients.py     # Управление клиентами
│   │   ├── mailing.py     # Рассылки
│   │   └── userbot.py     # Userbot функции
│   ├── keyboards/         # Клавиатуры
│   │   └── inline.py      # Inline клавиатуры
│   ├── middlewares/       # Middleware
│   │   └── database.py    # Database middleware
│   └── main.py           # Точка входа
├── database/              # База данных
│   ├── models.py         # SQLAlchemy модели
│   ├── database.py       # Подключение к БД
│   └── migrations/       # Alembic миграции
├── services/              # Сервисы
│   ├── yclients.py       # YClients API
│   ├── yookassa.py       # ЮKassa интеграция
│   ├── mailing.py        # Сервис рассылок
│   └── subscription.py   # Управление подписками
├── userbot/               # Userbot функции
│   ├── client.py         # Telethon клиент
│   ├── handlers.py       # Обработчики событий
│   └── tasks.py          # Фоновые задачи
└── utils/                # Утилиты
    ├── config.py         # Конфигурация
    └── encryption.py     # Шифрование
```

## Добавление новых функций

### 1. Создание нового обработчика

```python
# bot/handlers/my_feature.py
from aiogram import Router, F
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

router = Router()

@router.callback_query(F.data == "my_feature")
async def show_my_feature(callback: CallbackQuery, session: AsyncSession):
    """Handle my feature callback."""
    # Your code here
    await callback.message.edit_text("My feature!")
    await callback.answer()
```

### 2. Регистрация обработчика

```python
# bot/main.py
from bot.handlers import my_feature

# В функции main():
dp.include_router(my_feature.router)
```

### 3. Добавление новой модели

```python
# database/models.py
class MyModel(Base):
    """My model description."""
    __tablename__ = "my_table"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # ... other fields
```

### 4. Создание миграции

```bash
alembic revision --autogenerate -m "Add MyModel table"
alembic upgrade head
```

## Соглашения о коде

### Python Style Guide

- Следуйте PEP 8
- Используйте type hints
- Документируйте функции с помощью docstrings
- Максимальная длина строки: 100 символов

### Примеры:

```python
# ✅ Хорошо
async def get_user_by_id(
    session: AsyncSession,
    user_id: int
) -> Optional[User]:
    """Get user by ID.
    
    Args:
        session: Database session
        user_id: User ID
        
    Returns:
        User object or None
    """
    result = await session.execute(
        select(User).where(User.id == user_id)
    )
    return result.scalar_one_or_none()

# ❌ Плохо
async def get_user(s, id):
    result = await s.execute(select(User).where(User.id == id))
    return result.scalar_one_or_none()
```

## Тестирование

### Ручное тестирование

1. Запустите бота локально
2. Проверьте все команды и callback
3. Проверьте работу с базой данных
4. Проверьте обработку ошибок

### Автоматическое тестирование (TODO)

```bash
# Будет добавлено в будущем
pytest tests/
```

## Работа с базой данных

### Создание записи

```python
async def create_user(session: AsyncSession, telegram_id: int) -> User:
    user = User(telegram_id=telegram_id)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user
```

### Чтение записи

```python
async def get_user(session: AsyncSession, telegram_id: int) -> Optional[User]:
    result = await session.execute(
        select(User).where(User.telegram_id == telegram_id)
    )
    return result.scalar_one_or_none()
```

### Обновление записи

```python
async def update_balance(session: AsyncSession, user_id: int, amount: float):
    result = await session.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    if user:
        user.balance += amount
        await session.commit()
```

### Удаление записи

```python
async def delete_user(session: AsyncSession, user_id: int):
    result = await session.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    if user:
        await session.delete(user)
        await session.commit()
```

## Работа с Telegram Bot API

### Отправка сообщений

```python
# Простое сообщение
await message.answer("Текст сообщения")

# С клавиатурой
await message.answer(
    "Текст сообщения",
    reply_markup=keyboard
)

# С HTML форматированием
await message.answer(
    "<b>Жирный</b> <i>курсив</i>",
    parse_mode="HTML"
)
```

### Редактирование сообщений

```python
await callback.message.edit_text(
    "Новый текст",
    reply_markup=new_keyboard
)
```

### Отправка файлов

```python
from aiogram.types import FSInputFile

file = FSInputFile("path/to/file.txt")
await message.answer_document(file)
```

## Работа с FSM (Finite State Machine)

```python
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

class MyForm(StatesGroup):
    step1 = State()
    step2 = State()

@router.message(Command("start_form"))
async def start_form(message: Message, state: FSMContext):
    await message.answer("Шаг 1")
    await state.set_state(MyForm.step1)

@router.message(MyForm.step1)
async def process_step1(message: Message, state: FSMContext):
    await state.update_data(step1_data=message.text)
    await message.answer("Шаг 2")
    await state.set_state(MyForm.step2)

@router.message(MyForm.step2)
async def process_step2(message: Message, state: FSMContext):
    data = await state.get_data()
    # Process data
    await state.clear()
```

## Логирование

```python
import logging

logger = logging.getLogger(__name__)

# Уровни логирования
logger.debug("Debug message")
logger.info("Info message")
logger.warning("Warning message")
logger.error("Error message")
logger.critical("Critical message")
```

## Обработка ошибок

```python
@router.callback_query(F.data == "action")
async def handle_action(callback: CallbackQuery):
    try:
        # Your code
        pass
    except Exception as e:
        logger.error(f"Error in handle_action: {e}")
        await callback.answer(
            "❌ Произошла ошибка. Попробуйте позже.",
            show_alert=True
        )
```

## Безопасность

1. **Никогда не коммитьте .env файлы**
2. **Шифруйте чувствительные данные** (session strings)
3. **Валидируйте пользовательский ввод**
4. **Используйте prepared statements** (SQLAlchemy делает это автоматически)
5. **Проверяйте права доступа** перед выполнением административных действий

## Чек-лист перед коммитом

- [ ] Код соответствует PEP 8
- [ ] Добавлены docstrings для новых функций
- [ ] Добавлены type hints
- [ ] Протестировано вручную
- [ ] Нет закомментированного кода
- [ ] Нет print() для отладки (используйте logger)
- [ ] Обновлена документация (если нужно)

## Git Workflow

```bash
# Создайте новую ветку для фичи
git checkout -b feature/my-feature

# Внесите изменения и закоммитьте
git add .
git commit -m "Add: my feature description"

# Push в удаленный репозиторий
git push origin feature/my-feature

# Создайте Pull Request
```

## Полезные команды

```bash
# Проверка кода с помощью flake8
flake8 bot/ database/ services/ userbot/ utils/

# Форматирование кода с помощью black
black bot/ database/ services/ userbot/ utils/

# Проверка типов с помощью mypy
mypy bot/ database/ services/ userbot/ utils/
```

