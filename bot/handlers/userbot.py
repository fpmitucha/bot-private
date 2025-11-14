"""Userbot handlers."""
import json
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import User, UserSession, AutoReactionRule, AutoReplyRule
from bot.keyboards.inline import get_back_button
from userbot.client import userbot_manager
from utils.config import config

router = Router()


class UserbotAuthForm(StatesGroup):
    """States for userbot authorization."""
    phone = State()
    code = State()
    password = State()


class AutoReactionForm(StatesGroup):
    """States for setting up auto-reactions."""
    chat_id = State()
    keywords = State()
    reaction = State()


class AutoReplyForm(StatesGroup):
    """States for setting up auto-replies."""
    chat_id = State()
    keywords = State()
    replies = State()
    chance = State()


def get_userbot_menu_keyboard(is_connected: bool = False):
    """Get userbot menu keyboard.
    
    Args:
        is_connected: Whether userbot is connected
    """
    builder = InlineKeyboardBuilder()
    
    if not is_connected:
        builder.row(
            InlineKeyboardButton(text="🔐 Подключить аккаунт", callback_data="userbot_connect")
        )
    else:
        builder.row(
            InlineKeyboardButton(text="⚡ Автореакции", callback_data="userbot_reactions"),
            InlineKeyboardButton(text="💬 Автоответы", callback_data="userbot_replies")
        )
        builder.row(
            InlineKeyboardButton(text="📨 Пересылка постов", callback_data="userbot_forward")
        )
        builder.row(
            InlineKeyboardButton(text="🔴 Отключить", callback_data="userbot_disconnect")
        )
    
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="main_menu")
    )
    
    return builder.as_markup()


@router.callback_query(F.data == "userbot")
async def show_userbot_menu(callback: CallbackQuery, session: AsyncSession):
    """Show userbot menu.
    
    Args:
        callback: Callback query
        session: Database session
    """
    user_id = callback.from_user.id
    
    # Check if API credentials are set
    if not config.API_ID or not config.API_HASH:
        await callback.message.edit_text(
            "❌ <b>Userbot не настроен</b>\n\n"
            "Для работы userbot функций необходимо:\n"
            "1. Получить API_ID и API_HASH на https://my.telegram.org\n"
            "2. Добавить их в файл .env\n"
            "3. Перезапустить бота",
            reply_markup=get_back_button("main_menu"),
            parse_mode="HTML"
        )
        await callback.answer()
        return
    
    # Get user
    result = await session.execute(
        select(User).where(User.telegram_id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        await callback.answer("❌ Пользователь не найден", show_alert=True)
        return
    
    # Check if userbot session exists
    result = await session.execute(
        select(UserSession).where(UserSession.user_id == user.id)
    )
    user_session = result.scalar_one_or_none()
    
    is_connected = user_session is not None and user_session.is_active
    
    if is_connected:
        userbot_text = (
            "🤖 <b>Userbot функции</b>\n\n"
            "✅ Аккаунт подключен\n\n"
            "Доступные функции:\n"
            "• <b>Автореакции</b> - автоматически ставить реакции на сообщения\n"
            "• <b>Автоответы</b> - автоматически отвечать в группах\n"
            "• <b>Пересылка постов</b> - пересылать посты из групп\n\n"
            "Выберите действие:"
        )
    else:
        userbot_text = (
            "🤖 <b>Userbot функции</b>\n\n"
            "Userbot позволяет автоматизировать действия от вашего личного аккаунта:\n\n"
            "• Автореакции на сообщения\n"
            "• Автоответы в группах\n"
            "• Пересылка постов\n\n"
            "⚠️ Для работы требуется подключить ваш Telegram аккаунт\n\n"
            "Подключите свой аккаунт для начала работы:"
        )
    
    await callback.message.edit_text(
        userbot_text,
        reply_markup=get_userbot_menu_keyboard(is_connected),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "userbot_connect")
async def start_userbot_auth(callback: CallbackQuery, state: FSMContext):
    """Start userbot authorization.
    
    Args:
        callback: Callback query
        state: FSM context
    """
    await callback.message.edit_text(
        "🔐 <b>Подключение аккаунта</b>\n\n"
        "Шаг 1/3: Введите ваш номер телефона в международном формате\n\n"
        "Пример: +79991234567\n\n"
        "⚠️ Ваши данные хранятся в зашифрованном виде",
        parse_mode="HTML"
    )
    await state.set_state(UserbotAuthForm.phone)
    await callback.answer()


@router.message(UserbotAuthForm.phone)
async def process_userbot_phone(message: Message, state: FSMContext, session: AsyncSession):
    """Process userbot phone number.
    
    Args:
        message: Incoming message
        state: FSM context
        session: Database session
    """
    phone = message.text.strip()
    
    if not phone.startswith("+"):
        await message.answer(
            "❌ Номер должен начинаться с '+'\n"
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
    
    # Create userbot client
    try:
        client = await userbot_manager.create_client(user.id, phone)
        success, msg = await userbot_manager.authorize_client(client, phone)
        
        if msg == "code_required":
            await state.update_data(phone=phone)
            await message.answer(
                "📱 Шаг 2/3: Введите код из Telegram\n\n"
                "Код был отправлен вам в Telegram"
            )
            await state.set_state(UserbotAuthForm.code)
        else:
            await message.answer(f"❌ Ошибка: {msg}")
            await state.clear()
    
    except Exception as e:
        await message.answer(f"❌ Ошибка подключения: {str(e)}")
        await state.clear()


@router.message(UserbotAuthForm.code)
async def process_userbot_code(message: Message, state: FSMContext, session: AsyncSession):
    """Process userbot verification code.
    
    Args:
        message: Incoming message
        state: FSM context
        session: Database session
    """
    code = message.text.strip().replace(" ", "").replace("-", "")
    data = await state.get_data()
    phone = data.get("phone")
    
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
    
    # Get client
    client = await userbot_manager.get_client(user.id)
    
    if not client:
        await message.answer("❌ Сессия истекла. Начните заново с /start")
        await state.clear()
        return
    
    try:
        success, msg = await userbot_manager.authorize_client(client, phone, code)
        
        if success:
            # Save session to database
            session_string = await userbot_manager.get_session_string(client)
            
            # Check if session exists
            result = await session.execute(
                select(UserSession).where(UserSession.user_id == user.id)
            )
            user_session = result.scalar_one_or_none()
            
            if user_session:
                user_session.session_string = session_string
                user_session.phone_number = phone
                user_session.is_active = True
            else:
                user_session = UserSession(
                    user_id=user.id,
                    session_string=session_string,
                    phone_number=phone,
                    is_active=True
                )
                session.add(user_session)
            
            await session.commit()
            
            await message.answer(
                "✅ <b>Аккаунт успешно подключен!</b>\n\n"
                "Теперь вы можете использовать userbot функции.",
                reply_markup=get_back_button("userbot"),
                parse_mode="HTML"
            )
            await state.clear()
        
        elif msg == "password_required":
            await message.answer(
                "🔐 Шаг 3/3: Введите пароль двухфакторной аутентификации (2FA)"
            )
            await state.set_state(UserbotAuthForm.password)
        
        else:
            await message.answer(f"❌ Ошибка: {msg}")
            await state.clear()
    
    except Exception as e:
        await message.answer(f"❌ Ошибка авторизации: {str(e)}")
        await state.clear()


@router.message(UserbotAuthForm.password)
async def process_userbot_password(message: Message, state: FSMContext, session: AsyncSession):
    """Process userbot 2FA password.
    
    Args:
        message: Incoming message
        state: FSM context
        session: Database session
    """
    password = message.text.strip()
    data = await state.get_data()
    phone = data.get("phone")
    
    # Delete password message for security
    await message.delete()
    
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
    
    # Get client
    client = await userbot_manager.get_client(user.id)
    
    if not client:
        await message.answer("❌ Сессия истекла. Начните заново")
        await state.clear()
        return
    
    try:
        success, msg = await userbot_manager.authorize_client(client, phone, password=password)
        
        if success:
            # Save session
            session_string = await userbot_manager.get_session_string(client)
            
            result = await session.execute(
                select(UserSession).where(UserSession.user_id == user.id)
            )
            user_session = result.scalar_one_or_none()
            
            if user_session:
                user_session.session_string = session_string
                user_session.phone_number = phone
                user_session.is_active = True
            else:
                user_session = UserSession(
                    user_id=user.id,
                    session_string=session_string,
                    phone_number=phone,
                    is_active=True
                )
                session.add(user_session)
            
            await session.commit()
            
            await message.answer(
                "✅ <b>Аккаунт успешно подключен!</b>\n\n"
                "Теперь вы можете использовать userbot функции.",
                reply_markup=get_back_button("userbot"),
                parse_mode="HTML"
            )
            await state.clear()
        else:
            await message.answer(f"❌ Неверный пароль: {msg}")
            await state.clear()
    
    except Exception as e:
        await message.answer(f"❌ Ошибка авторизации: {str(e)}")
        await state.clear()


@router.callback_query(F.data == "userbot_disconnect")
async def disconnect_userbot(callback: CallbackQuery, session: AsyncSession):
    """Disconnect userbot.
    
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
    
    # Deactivate session
    result = await session.execute(
        select(UserSession).where(UserSession.user_id == user.id)
    )
    user_session = result.scalar_one_or_none()
    
    if user_session:
        user_session.is_active = False
        await session.commit()
    
    # Disconnect client
    await userbot_manager.disconnect_client(user.id)
    
    await callback.message.edit_text(
        "🔴 <b>Аккаунт отключен</b>\n\n"
        "Userbot функции деактивированы.",
        reply_markup=get_back_button("userbot"),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "userbot_reactions")
async def show_reactions_menu(callback: CallbackQuery):
    """Show auto-reactions menu.
    
    Args:
        callback: Callback query
    """
    await callback.message.edit_text(
        "⚡ <b>Автореакции</b>\n\n"
        "Настройте автоматические реакции на сообщения в группах.\n\n"
        "Функция будет полностью реализована в следующем обновлении.",
        reply_markup=get_back_button("userbot"),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "userbot_replies")
async def show_replies_menu(callback: CallbackQuery):
    """Show auto-replies menu.
    
    Args:
        callback: Callback query
    """
    await callback.message.edit_text(
        "💬 <b>Автоответы</b>\n\n"
        "Настройте автоматические ответы в группах.\n\n"
        "Функция будет полностью реализована в следующем обновлении.",
        reply_markup=get_back_button("userbot"),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "userbot_forward")
async def show_forward_menu(callback: CallbackQuery):
    """Show post forwarding menu.
    
    Args:
        callback: Callback query
    """
    await callback.message.edit_text(
        "📨 <b>Пересылка постов</b>\n\n"
        "Настройте пересылку постов из групп.\n\n"
        "Функция будет полностью реализована в следующем обновлении.",
        reply_markup=get_back_button("userbot"),
        parse_mode="HTML"
    )
    await callback.answer()

