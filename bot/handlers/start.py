"""Start command handler and main menu."""
import uuid
from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import User
from bot.keyboards.inline import get_main_menu_keyboard
from utils.config import config

router = Router()


def generate_referral_code() -> str:
    """Generate unique referral code.
    
    Returns:
        str: Unique referral code
    """
    return str(uuid.uuid4())[:8].upper()


@router.message(CommandStart())
async def cmd_start(message: Message, session: AsyncSession):
    """Handle /start command.
    
    Args:
        message: Incoming message
        session: Database session
    """
    user_id = message.from_user.id
    
    # Check if user exists
    result = await session.execute(
        select(User).where(User.telegram_id == user_id)
    )
    user = result.scalar_one_or_none()
    
    # Extract referral code from deep link
    referred_by_code = None
    if message.text and len(message.text.split()) > 1:
        referred_by_code = message.text.split()[1]
    
    if not user:
        # Create new user
        user = User(
            telegram_id=user_id,
            username=message.from_user.username,
            first_name=message.from_user.first_name,
            last_name=message.from_user.last_name,
            referral_code=generate_referral_code(),
        )
        
        # Handle referral
        if referred_by_code:
            result = await session.execute(
                select(User).where(User.referral_code == referred_by_code)
            )
            referrer = result.scalar_one_or_none()
            if referrer and referrer.telegram_id != user_id:
                user.referred_by_id = referrer.id
                
                # Give referral bonus
                from database.models import Transaction, TransactionType, TransactionStatus
                
                referral_bonus = 100.0  # 100 рублей за реферала
                referrer.balance += referral_bonus
                
                # Create transaction
                transaction = Transaction(
                    user_id=referrer.id,
                    amount=referral_bonus,
                    transaction_type=TransactionType.REFERRAL_BONUS,
                    status=TransactionStatus.COMPLETED,
                    description=f"Бонус за приглашение пользователя @{message.from_user.username or 'пользователь'}"
                )
                session.add(transaction)
        
        session.add(user)
        await session.commit()
        
        # Notify referrer if exists
        if user.referred_by_id:
            try:
                from aiogram import Bot
                bot = message.bot
                await bot.send_message(
                    referrer.telegram_id,
                    f"🎉 <b>У вас новый реферал!</b>\n\n"
                    f"👤 {message.from_user.first_name}\n"
                    f"💰 Начислено: {referral_bonus}₽\n\n"
                    f"Ваш новый баланс: {referrer.balance:.2f}₽",
                    parse_mode="HTML"
                )
            except Exception:
                pass  # User might have blocked the bot
        
        welcome_text = (
            f"👋 Добро пожаловать, {message.from_user.first_name}!\n\n"
            "🤖 Я бот для автоматизации работы селлеров в Telegram.\n\n"
            "📌 Что я умею:\n"
            "• Управление базой клиентов\n"
            "• Массовые рассылки с кнопками\n"
            "• Автореакции и автоответы в группах\n"
            "• Интеграция с YClients\n"
            "• И многое другое!\n\n"
            "Выберите нужный раздел в меню:"
        )
    else:
        welcome_text = (
            f"👋 С возвращением, {message.from_user.first_name}!\n\n"
            "Выберите нужный раздел в меню:"
        )
    
    await message.answer(
        welcome_text,
        reply_markup=get_main_menu_keyboard()
    )


@router.callback_query(F.data == "main_menu")
async def show_main_menu(callback: CallbackQuery):
    """Show main menu.
    
    Args:
        callback: Callback query
    """
    await callback.message.edit_text(
        "🏠 Главное меню\n\n"
        "Выберите нужный раздел:",
        reply_markup=get_main_menu_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data == "help")
async def show_help(callback: CallbackQuery):
    """Show help information.
    
    Args:
        callback: Callback query
    """
    help_text = (
        "ℹ️ <b>Справка по боту</b>\n\n"
        "<b>💼 Личный кабинет</b>\n"
        "Управление балансом, подписками и реферальной программой\n\n"
        "<b>👥 Мои клиенты</b>\n"
        "Добавление, просмотр и импорт клиентов из различных источников\n\n"
        "<b>📧 Рассылки</b>\n"
        "Создание и отправка массовых рассылок с инлайн-кнопками\n\n"
        "<b>🤖 Userbot</b>\n"
        "Автореакции, автоответы и пересылка постов из групп\n\n"
        "<b>⚙️ Настройки</b>\n"
        "Настройка параметров бота и интеграций\n\n"
        "По всем вопросам обращайтесь к администратору."
    )
    
    from bot.keyboards.inline import get_back_button
    
    await callback.message.edit_text(
        help_text,
        reply_markup=get_back_button("main_menu"),
        parse_mode="HTML"
    )
    await callback.answer()


# Settings handler moved to bot/handlers/settings.py


@router.message(Command("admin"))
async def cmd_admin(message: Message, session: AsyncSession):
    """Admin command (for testing).
    
    Args:
        message: Incoming message
        session: Database session
    """
    if message.from_user.id not in config.ADMIN_IDS:
        await message.answer("❌ У вас нет доступа к админ-панели")
        return
    
    # Get user stats
    result = await session.execute(select(User))
    users = result.scalars().all()
    
    stats_text = (
        f"📊 <b>Статистика бота</b>\n\n"
        f"👥 Всего пользователей: {len(users)}\n"
    )
    
    await message.answer(stats_text, parse_mode="HTML")

