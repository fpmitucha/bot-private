"""Settings handlers."""
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import User, PromoSettings
from bot.keyboards.inline import get_back_button
from services.promo import PromoService

router = Router()


class PromoForm(StatesGroup):
    """States for promo settings."""
    inactive_days = State()
    message = State()


def get_settings_menu_keyboard():
    """Get settings menu keyboard."""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="🎁 Промокоды неактивным", callback_data="settings_promo")
    )
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="main_menu")
    )
    
    return builder.as_markup()


def get_promo_settings_keyboard(is_active: bool):
    """Get promo settings keyboard.
    
    Args:
        is_active: Whether promo automation is active
    """
    builder = InlineKeyboardBuilder()
    
    if is_active:
        builder.row(
            InlineKeyboardButton(text="❌ Отключить", callback_data="promo_toggle")
        )
    else:
        builder.row(
            InlineKeyboardButton(text="✅ Включить", callback_data="promo_toggle")
        )
    
    builder.row(
        InlineKeyboardButton(text="⚙️ Настроить период", callback_data="promo_set_days"),
        InlineKeyboardButton(text="✏️ Изменить текст", callback_data="promo_set_message")
    )
    builder.row(
        InlineKeyboardButton(text="🚀 Отправить сейчас", callback_data="promo_send_now")
    )
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="settings")
    )
    
    return builder.as_markup()


@router.callback_query(F.data == "settings")
async def show_settings(callback: CallbackQuery):
    """Show settings menu.
    
    Args:
        callback: Callback query
    """
    await callback.message.edit_text(
        "⚙️ <b>Настройки</b>\n\n"
        "Здесь вы можете настроить автоматизацию бота.\n\n"
        "Выберите раздел:",
        reply_markup=get_settings_menu_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "settings_promo")
async def show_promo_settings(callback: CallbackQuery, session: AsyncSession):
    """Show promo settings.
    
    Args:
        callback: Callback query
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
    
    # Get or create promo settings
    promo_settings = await PromoService.get_or_create_promo_settings(session, user.id)
    
    status = "✅ Включено" if promo_settings.is_active else "❌ Выключено"
    
    settings_text = (
        "🎁 <b>Промокоды неактивным клиентам</b>\n\n"
        f"📊 <b>Статус:</b> {status}\n"
        f"⏰ <b>Период неактивности:</b> {promo_settings.inactive_days} дней\n\n"
        f"💬 <b>Текст сообщения:</b>\n{promo_settings.promo_message[:200]}...\n\n"
        "Бот автоматически отправит промокод клиентам, которые не делали заказ "
        f"более {promo_settings.inactive_days} дней."
    )
    
    await callback.message.edit_text(
        settings_text,
        reply_markup=get_promo_settings_keyboard(promo_settings.is_active),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "promo_toggle")
async def toggle_promo(callback: CallbackQuery, session: AsyncSession):
    """Toggle promo automation.
    
    Args:
        callback: Callback query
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
    
    # Toggle settings
    promo_settings = await PromoService.get_or_create_promo_settings(session, user.id)
    promo_settings.is_active = not promo_settings.is_active
    await session.commit()
    
    await show_promo_settings(callback, session)


@router.callback_query(F.data == "promo_set_days")
async def start_set_days(callback: CallbackQuery, state: FSMContext):
    """Start setting inactive days.
    
    Args:
        callback: Callback query
        state: FSM context
    """
    await callback.message.edit_text(
        "⏰ <b>Настройка периода неактивности</b>\n\n"
        "Введите количество дней после последнего заказа,\n"
        "после которых клиент считается неактивным:\n\n"
        "Например: 30",
        parse_mode="HTML"
    )
    await state.set_state(PromoForm.inactive_days)
    await callback.answer()


@router.message(PromoForm.inactive_days)
async def process_inactive_days(message: Message, state: FSMContext, session: AsyncSession):
    """Process inactive days.
    
    Args:
        message: Incoming message
        state: FSM context
        session: Database session
    """
    try:
        days = int(message.text.strip())
        
        if days < 1 or days > 365:
            await message.answer(
                "❌ Количество дней должно быть от 1 до 365.\n"
                "Попробуйте снова:"
            )
            return
        
        # Get user
        user_id = message.from_user.id
        result = await session.execute(
            select(User).where(User.telegram_id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            await message.answer("❌ Пользователь не найден")
            await state.clear()
            return
        
        # Update settings
        promo_settings = await PromoService.get_or_create_promo_settings(session, user.id)
        promo_settings.inactive_days = days
        await session.commit()
        
        await message.answer(
            f"✅ Период неактивности установлен: {days} дней",
            reply_markup=get_back_button("settings_promo")
        )
        await state.clear()
    
    except ValueError:
        await message.answer(
            "❌ Неверный формат. Введите число:"
        )


@router.callback_query(F.data == "promo_set_message")
async def start_set_message(callback: CallbackQuery, state: FSMContext):
    """Start setting promo message.
    
    Args:
        callback: Callback query
        state: FSM context
    """
    await callback.message.edit_text(
        "✏️ <b>Настройка текста промокода</b>\n\n"
        "Введите текст сообщения с промокодом.\n\n"
        "💡 Вы можете использовать:\n"
        "• {имя} - имя клиента\n"
        "• HTML форматирование\n\n"
        "Пример:\n"
        "Привет, {имя}! Вот промокод: <code>СКИДКА10</code>",
        parse_mode="HTML"
    )
    await state.set_state(PromoForm.message)
    await callback.answer()


@router.message(PromoForm.message)
async def process_promo_message(message: Message, state: FSMContext, session: AsyncSession):
    """Process promo message.
    
    Args:
        message: Incoming message
        state: FSM context
        session: Database session
    """
    # Get user
    user_id = message.from_user.id
    result = await session.execute(
        select(User).where(User.telegram_id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        await message.answer("❌ Пользователь не найден")
        await state.clear()
        return
    
    # Update settings
    promo_settings = await PromoService.get_or_create_promo_settings(session, user.id)
    promo_settings.promo_message = message.text
    await session.commit()
    
    await message.answer(
        "✅ Текст промокода обновлен",
        reply_markup=get_back_button("settings_promo")
    )
    await state.clear()


@router.callback_query(F.data == "promo_send_now")
async def send_promo_now(callback: CallbackQuery, session: AsyncSession):
    """Send promo codes now.
    
    Args:
        callback: Callback query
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
    
    # Get promo settings
    promo_settings = await PromoService.get_or_create_promo_settings(session, user.id)
    
    status_msg = await callback.message.edit_text(
        "⏳ Отправка промокодов...",
        parse_mode="HTML"
    )
    
    # Send promos
    sent, errors = await PromoService.send_promo_to_inactive_clients(
        session,
        callback.bot,
        user.id
    )
    
    await status_msg.edit_text(
        f"✅ <b>Рассылка завершена!</b>\n\n"
        f"📤 Отправлено: {sent}\n"
        f"❌ Ошибок: {errors}",
        reply_markup=get_back_button("settings_promo"),
        parse_mode="HTML"
    )
    await callback.answer()

