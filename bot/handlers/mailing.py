"""Mailing handlers."""
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import User, Client, MailingTemplate
from bot.keyboards.inline import get_back_button, get_confirm_keyboard
from services.mailing import MailingService

router = Router()


class MailingForm(StatesGroup):
    """States for creating mailing."""
    text = State()
    button_choice = State()
    button_text = State()
    button_url = State()
    recipients_choice = State()
    confirm = State()


class TemplateForm(StatesGroup):
    """States for template."""
    name = State()


def get_mailing_menu_keyboard():
    """Get mailing menu keyboard."""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="📨 Создать рассылку", callback_data="mailing_create")
    )
    builder.row(
        InlineKeyboardButton(text="📝 Шаблоны", callback_data="mailing_templates"),
        InlineKeyboardButton(text="📊 Статистика", callback_data="mailing_stats")
    )
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="main_menu")
    )
    
    return builder.as_markup()


@router.callback_query(F.data == "mailing")
async def show_mailing_menu(callback: CallbackQuery):
    """Show mailing menu.
    
    Args:
        callback: Callback query
    """
    mailing_text = (
        "📧 <b>Рассылки</b>\n\n"
        "Создавайте и отправляйте массовые рассылки своим клиентам.\n\n"
        "• Текст с форматированием\n"
        "• Инлайн-кнопки со ссылками\n"
        "• Выбор получателей\n"
        "• Сохранение шаблонов\n\n"
        "Выберите действие:"
    )
    
    await callback.message.edit_text(
        mailing_text,
        reply_markup=get_mailing_menu_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "mailing_create")
async def start_create_mailing(callback: CallbackQuery, state: FSMContext):
    """Start creating new mailing.
    
    Args:
        callback: Callback query
        state: FSM context
    """
    await callback.message.edit_text(
        "📨 <b>Создание рассылки</b>\n\n"
        "Шаг 1/5: Введите текст сообщения\n\n"
        "💡 Вы можете использовать HTML форматирование:\n"
        "• <code>&lt;b&gt;жирный&lt;/b&gt;</code>\n"
        "• <code>&lt;i&gt;курсив&lt;/i&gt;</code>\n"
        "• <code>&lt;code&gt;код&lt;/code&gt;</code>\n\n"
        "Переменные:\n"
        "• {имя} - имя клиента",
        parse_mode="HTML"
    )
    await state.set_state(MailingForm.text)
    await callback.answer()


@router.message(MailingForm.text)
async def process_mailing_text(message: Message, state: FSMContext):
    """Process mailing text.
    
    Args:
        message: Incoming message
        state: FSM context
    """
    await state.update_data(text=message.text)
    
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Да", callback_data="mailing_button_yes"),
        InlineKeyboardButton(text="❌ Нет", callback_data="mailing_button_no")
    )
    
    await message.answer(
        "📨 Шаг 2/5: Добавить инлайн-кнопку?",
        reply_markup=builder.as_markup()
    )
    await state.set_state(MailingForm.button_choice)


@router.callback_query(F.data == "mailing_button_no")
async def skip_button(callback: CallbackQuery, state: FSMContext):
    """Skip adding button.
    
    Args:
        callback: Callback query
        state: FSM context
    """
    await state.update_data(has_button=False)
    await choose_recipients(callback, state)


@router.callback_query(F.data == "mailing_button_yes")
async def add_button(callback: CallbackQuery, state: FSMContext):
    """Add button to mailing.
    
    Args:
        callback: Callback query
        state: FSM context
    """
    await callback.message.edit_text(
        "📨 Шаг 3/5: Введите текст кнопки\n\n"
        "Например: 'Заказать', 'Перейти на сайт', 'Подробнее'"
    )
    await state.set_state(MailingForm.button_text)
    await callback.answer()


@router.message(MailingForm.button_text)
async def process_button_text(message: Message, state: FSMContext):
    """Process button text.
    
    Args:
        message: Incoming message
        state: FSM context
    """
    await state.update_data(button_text=message.text)
    await message.answer(
        "📨 Шаг 4/5: Введите URL для кнопки\n\n"
        "Например: https://example.com"
    )
    await state.set_state(MailingForm.button_url)


@router.message(MailingForm.button_url)
async def process_button_url(message: Message, state: FSMContext):
    """Process button URL.
    
    Args:
        message: Incoming message
        state: FSM context
    """
    url = message.text.strip()
    
    if not url.startswith(("http://", "https://")):
        await message.answer(
            "❌ URL должен начинаться с http:// или https://\n"
            "Попробуйте снова:"
        )
        return
    
    await state.update_data(button_url=url, has_button=True)
    
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Да", callback_data="mailing_recipients_yes")
    )
    
    await message.answer(
        "📨 Переходим к выбору получателей",
        reply_markup=builder.as_markup()
    )


async def choose_recipients(callback: CallbackQuery, state: FSMContext):
    """Choose recipients for mailing.
    
    Args:
        callback: Callback query
        state: FSM context
    """
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="👥 Всем клиентам", callback_data="recipients_all")
    )
    builder.row(
        InlineKeyboardButton(text="❌ Отмена", callback_data="mailing")
    )
    
    await callback.message.edit_text(
        "📨 Шаг 5/5: Выберите получателей",
        reply_markup=builder.as_markup()
    )
    await state.set_state(MailingForm.recipients_choice)
    await callback.answer()


@router.callback_query(F.data == "mailing_recipients_yes")
async def proceed_to_recipients(callback: CallbackQuery, state: FSMContext):
    """Proceed to recipients selection.
    
    Args:
        callback: Callback query
        state: FSM context
    """
    await choose_recipients(callback, state)


@router.callback_query(F.data == "recipients_all")
async def select_all_recipients(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    """Select all clients as recipients.
    
    Args:
        callback: Callback query
        state: FSM context
        session: Database session
    """
    user_id = callback.from_user.id
    
    # Get user
    result = await session.execute(
        select(User).where(User.telegram_id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        await callback.answer("❌ Пользователь не найден", show_alert=True)
        return
    
    # Count clients with telegram_id
    result = await session.execute(
        select(func.count(Client.id))
        .where(Client.user_id == user.id)
        .where(Client.telegram_id.isnot(None))
    )
    recipients_count = result.scalar_one()
    
    if recipients_count == 0:
        await callback.message.edit_text(
            "❌ <b>Нет получателей</b>\n\n"
            "У вас нет клиентов с указанным Telegram ID.\n"
            "Добавьте Telegram ID в профили клиентов.",
            reply_markup=get_back_button("mailing"),
            parse_mode="HTML"
        )
        await callback.answer()
        await state.clear()
        return
    
    await state.update_data(recipients="all", recipients_count=recipients_count)
    await show_mailing_preview(callback, state, session)


async def show_mailing_preview(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    """Show mailing preview and confirm.
    
    Args:
        callback: Callback query
        state: FSM context
        session: Database session
    """
    data = await state.get_data()
    
    text = data["text"]
    has_button = data.get("has_button", False)
    recipients_count = data.get("recipients_count", 0)
    
    # Create preview
    preview_text = (
        "📨 <b>Предпросмотр рассылки</b>\n\n"
        f"<b>Текст:</b>\n{text[:200]}{'...' if len(text) > 200 else ''}\n\n"
    )
    
    if has_button:
        button_text = data.get("button_text", "")
        button_url = data.get("button_url", "")
        preview_text += f"<b>Кнопка:</b> {button_text}\n<b>Ссылка:</b> {button_url}\n\n"
    
    preview_text += f"<b>Получателей:</b> {recipients_count}\n\n"
    preview_text += "Подтвердите отправку:"
    
    await callback.message.edit_text(
        preview_text,
        reply_markup=get_confirm_keyboard("mailing_send"),
        parse_mode="HTML"
    )
    await state.set_state(MailingForm.confirm)
    await callback.answer()


@router.callback_query(F.data == "confirm_mailing_send")
async def confirm_send_mailing(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    """Confirm and send mailing.
    
    Args:
        callback: Callback query
        state: FSM context
        session: Database session
    """
    user_id = callback.from_user.id
    
    # Get user
    result = await session.execute(
        select(User).where(User.telegram_id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        await callback.answer("❌ Пользователь не найден", show_alert=True)
        return
    
    # Get recipients
    result = await session.execute(
        select(Client.telegram_id)
        .where(Client.user_id == user.id)
        .where(Client.telegram_id.isnot(None))
    )
    recipients = [r[0] for r in result.all()]
    
    if not recipients:
        await callback.message.edit_text(
            "❌ Нет получателей для рассылки",
            reply_markup=get_back_button("mailing"),
            parse_mode="HTML"
        )
        await callback.answer()
        await state.clear()
        return
    
    # Get mailing data
    data = await state.get_data()
    text = data["text"]
    has_button = data.get("has_button", False)
    
    # Create keyboard if needed
    keyboard = None
    if has_button:
        from services.mailing import MailingService
        mailing_service = MailingService(callback.bot)
        keyboard = mailing_service.create_keyboard_with_button(
            data["button_text"],
            data["button_url"]
        )
    
    # Start sending
    status_msg = await callback.message.edit_text(
        "⏳ <b>Отправка рассылки...</b>\n\n"
        f"Получателей: {len(recipients)}\n"
        "Пожалуйста, подождите.",
        parse_mode="HTML"
    )
    
    # Send mailing
    from services.mailing import MailingService
    mailing_service = MailingService(callback.bot)
    
    sent, errors = await mailing_service.send_mailing(
        text=text,
        recipient_ids=recipients,
        keyboard=keyboard
    )
    
    # Show result
    await status_msg.edit_text(
        f"✅ <b>Рассылка завершена!</b>\n\n"
        f"📤 Отправлено: {sent}\n"
        f"❌ Ошибок: {errors}\n\n"
        f"Всего получателей: {len(recipients)}",
        reply_markup=get_back_button("mailing"),
        parse_mode="HTML"
    )
    
    await state.clear()
    await callback.answer()


@router.callback_query(F.data == "cancel_mailing_send")
async def cancel_send_mailing(callback: CallbackQuery, state: FSMContext):
    """Cancel mailing sending.
    
    Args:
        callback: Callback query
        state: FSM context
    """
    await state.clear()
    await show_mailing_menu(callback)


@router.callback_query(F.data == "mailing_templates")
async def show_templates(callback: CallbackQuery):
    """Show saved templates.
    
    Args:
        callback: Callback query
    """
    await callback.message.edit_text(
        "📝 <b>Шаблоны рассылок</b>\n\n"
        "Функция сохранения и использования шаблонов\n"
        "будет добавлена в следующем обновлении.",
        reply_markup=get_back_button("mailing"),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "mailing_stats")
async def show_stats(callback: CallbackQuery):
    """Show mailing statistics.
    
    Args:
        callback: Callback query
    """
    await callback.message.edit_text(
        "📊 <b>Статистика рассылок</b>\n\n"
        "Статистика будет добавлена\n"
        "в следующем обновлении.",
        reply_markup=get_back_button("mailing"),
        parse_mode="HTML"
    )
    await callback.answer()

