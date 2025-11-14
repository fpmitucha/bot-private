"""Client management handlers."""
import io
from datetime import datetime
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import User, Client
from bot.keyboards.inline import (
    get_clients_menu_keyboard,
    get_import_source_keyboard,
    get_back_button,
    get_pagination_keyboard,
)

router = Router()


class ClientForm(StatesGroup):
    """States for adding client."""
    name = State()
    phone = State()
    last_order_date = State()


class ImportClientsState(StatesGroup):
    """States for importing clients."""
    waiting_for_file = State()


@router.callback_query(F.data == "clients")
async def show_clients_menu(callback: CallbackQuery):
    """Show clients management menu.
    
    Args:
        callback: Callback query
    """
    menu_text = (
        "👥 <b>Управление клиентами</b>\n\n"
        "Здесь вы можете:\n"
        "• Просматривать список клиентов\n"
        "• Добавлять новых клиентов\n"
        "• Импортировать клиентов из файла\n"
        "• Синхронизировать с YClients\n\n"
        "Выберите действие:"
    )
    
    await callback.message.edit_text(
        menu_text,
        reply_markup=get_clients_menu_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("clients_list"))
async def show_clients_list(callback: CallbackQuery, session: AsyncSession):
    """Show list of clients with pagination.
    
    Args:
        callback: Callback query
        session: Database session
    """
    user_id = callback.from_user.id
    
    # Parse page number
    page = 0
    if ":" in callback.data:
        page = int(callback.data.split(":")[1])
    
    # Get user
    result = await session.execute(
        select(User).where(User.telegram_id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        await callback.answer("❌ Пользователь не найден", show_alert=True)
        return
    
    # Get total count
    result = await session.execute(
        select(func.count(Client.id)).where(Client.user_id == user.id)
    )
    total_clients = result.scalar_one()
    
    if total_clients == 0:
        await callback.message.edit_text(
            "👥 <b>Список клиентов</b>\n\n"
            "У вас пока нет клиентов.\n"
            "Добавьте первого клиента вручную или импортируйте из файла.",
            reply_markup=get_back_button("clients"),
            parse_mode="HTML"
        )
        await callback.answer()
        return
    
    # Pagination
    per_page = 10
    total_pages = (total_clients + per_page - 1) // per_page
    offset = page * per_page
    
    # Get clients for current page
    result = await session.execute(
        select(Client)
        .where(Client.user_id == user.id)
        .order_by(Client.created_at.desc())
        .limit(per_page)
        .offset(offset)
    )
    clients = result.scalars().all()
    
    # Format clients list
    clients_list = []
    for idx, client in enumerate(clients, start=offset + 1):
        last_order = client.last_order_date.strftime("%d.%m.%Y") if client.last_order_date else "Нет данных"
        clients_list.append(
            f"{idx}. <b>{client.name}</b>\n"
            f"   📞 {client.phone or 'Не указан'}\n"
            f"   🛒 Последний заказ: {last_order}"
        )
    
    clients_text = (
        f"👥 <b>Список клиентов</b>\n\n"
        f"Всего клиентов: {total_clients}\n"
        f"Страница {page + 1} из {total_pages}\n\n"
        + "\n\n".join(clients_list)
    )
    
    await callback.message.edit_text(
        clients_text,
        reply_markup=get_pagination_keyboard(page, total_pages, "clients_list"),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "client_add")
async def start_add_client(callback: CallbackQuery, state: FSMContext):
    """Start adding new client.
    
    Args:
        callback: Callback query
        state: FSM context
    """
    await callback.message.edit_text(
        "➕ <b>Добавление клиента</b>\n\n"
        "Введите имя клиента:",
        parse_mode="HTML"
    )
    await state.set_state(ClientForm.name)
    await callback.answer()


@router.message(ClientForm.name)
async def process_client_name(message: Message, state: FSMContext):
    """Process client name.
    
    Args:
        message: Incoming message
        state: FSM context
    """
    await state.update_data(name=message.text)
    await message.answer(
        "📞 Введите номер телефона клиента\n"
        "(или отправьте '-' чтобы пропустить):"
    )
    await state.set_state(ClientForm.phone)


@router.message(ClientForm.phone)
async def process_client_phone(message: Message, state: FSMContext):
    """Process client phone.
    
    Args:
        message: Incoming message
        state: FSM context
    """
    phone = None if message.text == "-" else message.text
    await state.update_data(phone=phone)
    
    await message.answer(
        "📅 Введите дату последнего заказа в формате ДД.ММ.ГГГГ\n"
        "(или отправьте '-' чтобы пропустить):"
    )
    await state.set_state(ClientForm.last_order_date)


@router.message(ClientForm.last_order_date)
async def process_client_last_order(message: Message, state: FSMContext, session: AsyncSession):
    """Process client last order date and save client.
    
    Args:
        message: Incoming message
        state: FSM context
        session: Database session
    """
    user_id = message.from_user.id
    
    # Parse date
    last_order_date = None
    if message.text != "-":
        try:
            last_order_date = datetime.strptime(message.text, "%d.%m.%Y")
        except ValueError:
            await message.answer(
                "❌ Неверный формат даты. Попробуйте снова (ДД.ММ.ГГГГ):"
            )
            return
    
    # Get user
    result = await session.execute(
        select(User).where(User.telegram_id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        await message.answer("❌ Пользователь не найден")
        await state.clear()
        return
    
    # Get form data
    data = await state.get_data()
    
    # Create client
    client = Client(
        user_id=user.id,
        name=data["name"],
        phone=data.get("phone"),
        last_order_date=last_order_date,
        source="manual"
    )
    
    session.add(client)
    await session.commit()
    
    await message.answer(
        f"✅ Клиент <b>{client.name}</b> успешно добавлен!",
        reply_markup=get_back_button("clients"),
        parse_mode="HTML"
    )
    await state.clear()


@router.callback_query(F.data == "clients_import")
async def show_import_menu(callback: CallbackQuery):
    """Show import source selection.
    
    Args:
        callback: Callback query
    """
    await callback.message.edit_text(
        "📥 <b>Импорт клиентов</b>\n\n"
        "Выберите источник импорта:",
        reply_markup=get_import_source_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "import_txt")
async def start_import_txt(callback: CallbackQuery, state: FSMContext):
    """Start import from txt/csv file.
    
    Args:
        callback: Callback query
        state: FSM context
    """
    await callback.message.edit_text(
        "📄 <b>Импорт клиентов из файла</b>\n\n"
        "Отправьте файл (.txt или .csv) с данными клиентов.\n\n"
        "<b>Поддерживаемые форматы:</b>\n"
        "• CSV (разделитель: запятая)\n"
        "• TSV (разделитель: табуляция)\n"
        "• Точка с запятой (;)\n\n"
        "<b>Колонки:</b> Имя, Телефон, Дата заказа\n\n"
        "<b>Примеры:</b>\n"
        "Иван Иванов, +79991234567, 15.10.2024\n"
        "Петр Петров; +79997654321; 20.09.2024\n"
        "Мария Сидорова	89001234567	10.11.2024\n\n"
        "💡 Дата может быть в формате: ДД.ММ.ГГГГ, ГГГГ-ММ-ДД или пустое поле\n\n"
        "Отправьте файл:",
        parse_mode="HTML"
    )
    await state.set_state(ImportClientsState.waiting_for_file)
    await callback.answer()


def detect_delimiter(content: str) -> str:
    """Auto-detect delimiter in CSV content.
    
    Args:
        content: File content
        
    Returns:
        Detected delimiter
    """
    first_line = content.split("\n")[0]
    
    # Count different delimiters
    delimiters = [",", ";", "\t", "|"]
    counts = {d: first_line.count(d) for d in delimiters}
    
    # Return most common delimiter
    max_count = max(counts.values())
    if max_count > 0:
        return [d for d, c in counts.items() if c == max_count][0]
    return ","


def parse_date_flexible(date_str: str) -> datetime | None:
    """Parse date from various formats.
    
    Args:
        date_str: Date string
        
    Returns:
        Parsed datetime or None
    """
    if not date_str or date_str.strip() in ["-", "", "нет", "Нет", "н/д"]:
        return None
    
    date_str = date_str.strip()
    
    # Try different date formats
    formats = [
        "%d.%m.%Y",      # 15.10.2024
        "%Y-%m-%d",      # 2024-10-15
        "%d/%m/%Y",      # 15/10/2024
        "%d-%m-%Y",      # 15-10-2024
        "%d.%m.%y",      # 15.10.24
        "%Y.%m.%d",      # 2024.10.15
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    
    return None


def normalize_phone(phone: str) -> str | None:
    """Normalize phone number.
    
    Args:
        phone: Raw phone number
        
    Returns:
        Normalized phone or None
    """
    if not phone or phone.strip() in ["-", "", "нет", "Нет"]:
        return None
    
    # Remove all non-digit characters
    digits = "".join(c for c in phone if c.isdigit())
    
    if not digits:
        return None
    
    # Add + if starts with 7 and has correct length
    if digits.startswith("7") and len(digits) == 11:
        return f"+{digits}"
    elif digits.startswith("8") and len(digits) == 11:
        return f"+7{digits[1:]}"
    
    return phone.strip()


@router.message(ImportClientsState.waiting_for_file, F.document)
async def process_import_file(message: Message, state: FSMContext, session: AsyncSession):
    """Process uploaded import file with smart parsing.
    
    Args:
        message: Incoming message with document
        state: FSM context
        session: Database session
    """
    user_id = message.from_user.id
    
    # Get user
    result = await session.execute(
        select(User).where(User.telegram_id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        await message.answer("❌ Пользователь не найден")
        await state.clear()
        return
    
    # Download file
    try:
        file = await message.bot.download(message.document)
        content = file.read()
        
        # Try different encodings
        for encoding in ["utf-8", "cp1251", "windows-1251", "utf-8-sig"]:
            try:
                text_content = content.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        else:
            await message.answer("❌ Не удалось прочитать файл. Проверьте кодировку.")
            await state.clear()
            return
    except Exception as e:
        await message.answer(f"❌ Ошибка загрузки файла: {str(e)}")
        await state.clear()
        return
    
    # Auto-detect delimiter
    delimiter = detect_delimiter(text_content)
    
    # Parse lines
    lines = text_content.strip().split("\n")
    imported = 0
    errors = 0
    error_details = []
    
    # Skip header if it looks like header (contains keywords)
    start_idx = 0
    if lines and any(keyword in lines[0].lower() for keyword in ["имя", "name", "телефон", "phone", "дата", "date"]):
        start_idx = 1
    
    for idx, line in enumerate(lines[start_idx:], start=start_idx + 1):
        if not line.strip():
            continue
        
        try:
            parts = [p.strip() for p in line.split(delimiter)]
            
            if len(parts) < 1:
                errors += 1
                continue
            
            # Extract fields
            name = parts[0] if parts[0] else None
            phone = normalize_phone(parts[1]) if len(parts) > 1 else None
            last_order_date = parse_date_flexible(parts[2]) if len(parts) > 2 else None
            
            if not name:
                errors += 1
                error_details.append(f"Строка {idx}: пустое имя")
                continue
            
            # Create client
            client = Client(
                user_id=user.id,
                name=name,
                phone=phone,
                last_order_date=last_order_date,
                source="file_import"
            )
            session.add(client)
            imported += 1
            
        except Exception as e:
            errors += 1
            error_details.append(f"Строка {idx}: {str(e)[:50]}")
            continue
    
    await session.commit()
    
    # Build result message
    result_text = (
        f"✅ <b>Импорт завершен!</b>\n\n"
        f"📊 <b>Статистика:</b>\n"
        f"✅ Импортировано: {imported}\n"
        f"❌ Ошибок: {errors}\n"
        f"📁 Разделитель: {repr(delimiter)}\n"
    )
    
    if error_details and len(error_details) <= 5:
        result_text += f"\n<b>Детали ошибок:</b>\n"
        result_text += "\n".join(f"• {err}" for err in error_details[:5])
    
    await message.answer(
        result_text,
        reply_markup=get_back_button("clients"),
        parse_mode="HTML"
    )
    await state.clear()


class YClientsForm(StatesGroup):
    """States for YClients setup."""
    company_id = State()


@router.callback_query(F.data == "yclients_sync")
async def yclients_sync_start(callback: CallbackQuery, state: FSMContext):
    """Start YClients synchronization.
    
    Args:
        callback: Callback query
        state: FSM context
    """
    from utils.config import config
    
    if not config.YCLIENTS_BEARER_TOKEN:
        await callback.message.edit_text(
            "❌ <b>YClients не настроен</b>\n\n"
            "Для работы с YClients необходимо:\n"
            "1. Получить Bearer Token в личном кабинете YClients\n"
            "2. Добавить токен в файл .env (YCLIENTS_BEARER_TOKEN)\n"
            "3. Перезапустить бота",
            reply_markup=get_back_button("clients"),
            parse_mode="HTML"
        )
        await callback.answer()
        return
    
    await callback.message.edit_text(
        "🔄 <b>Синхронизация с YClients</b>\n\n"
        "Введите ID вашей компании в YClients:\n\n"
        "💡 ID компании можно найти в URL личного кабинета YClients:\n"
        "https://yclients.com/timetable/<b>XXXXXX</b>/",
        parse_mode="HTML"
    )
    await state.set_state(YClientsForm.company_id)
    await callback.answer()


@router.message(YClientsForm.company_id)
async def process_yclients_company_id(message: Message, state: FSMContext, session: AsyncSession):
    """Process YClients company ID and sync.
    
    Args:
        message: Incoming message
        state: FSM context
        session: Database session
    """
    user_id = message.from_user.id
    
    # Validate company ID
    try:
        company_id = int(message.text.strip())
    except ValueError:
        await message.answer(
            "❌ Неверный формат ID компании. Введите числовой ID:"
        )
        return
    
    # Get user
    result = await session.execute(
        select(User).where(User.telegram_id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        await message.answer("❌ Пользователь не найден")
        await state.clear()
        return
    
    # Start synchronization
    status_msg = await message.answer(
        "⏳ Синхронизация с YClients...\n"
        "Это может занять несколько минут."
    )
    
    try:
        from services.yclients import YClientsAPI
        
        yclients = YClientsAPI()
        imported, updated = await yclients.sync_clients(session, user.id, company_id)
        
        await status_msg.edit_text(
            f"✅ <b>Синхронизация завершена!</b>\n\n"
            f"📥 Импортировано новых клиентов: {imported}\n"
            f"🔄 Обновлено существующих: {updated}\n\n"
            f"Всего обработано: {imported + updated}",
            reply_markup=get_back_button("clients"),
            parse_mode="HTML"
        )
    except Exception as e:
        await status_msg.edit_text(
            f"❌ <b>Ошибка синхронизации</b>\n\n"
            f"Проверьте:\n"
            "• Правильность ID компании\n"
            "• Токен YClients в .env файле\n"
            "• Доступ к интернету\n\n"
            f"Подробности: {str(e)}",
            reply_markup=get_back_button("clients"),
            parse_mode="HTML"
        )
    
    await state.clear()

