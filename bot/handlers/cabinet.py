"""Personal cabinet handlers."""
from datetime import datetime
from aiogram import Router, F
from aiogram.types import CallbackQuery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import User, Subscription, Transaction, TransactionStatus, SubscriptionTier
from bot.keyboards.inline import (
    get_cabinet_keyboard,
    get_tariffs_keyboard,
    get_back_button,
)

router = Router()


@router.callback_query(F.data == "cabinet")
async def show_cabinet(callback: CallbackQuery, session: AsyncSession):
    """Show personal cabinet.
    
    Args:
        callback: Callback query
        session: Database session
    """
    user_id = callback.from_user.id
    
    # Get user data
    result = await session.execute(
        select(User).where(User.telegram_id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        await callback.answer("❌ Пользователь не найден", show_alert=True)
        return
    
    # Get active subscription
    result = await session.execute(
        select(Subscription)
        .where(Subscription.user_id == user.id)
        .where(Subscription.is_active == True)
        .order_by(Subscription.end_date.desc())
    )
    subscription = result.scalar_one_or_none()
    
    # Format subscription info
    if subscription and subscription.end_date > datetime.utcnow():
        sub_info = (
            f"📦 <b>Подписка:</b> {subscription.plan.value.title()}\n"
            f"📅 <b>Действует до:</b> {subscription.end_date.strftime('%d.%m.%Y')}\n"
            f"🔄 <b>Автопродление:</b> {'✅ Включено' if subscription.auto_renew else '❌ Выключено'}"
        )
        has_subscription = True
    else:
        sub_info = "📦 <b>Подписка:</b> Отсутствует"
        has_subscription = False
    
    cabinet_text = (
        f"💼 <b>Личный кабинет</b>\n\n"
        f"👤 <b>ID:</b> {user.telegram_id}\n"
        f"💰 <b>Баланс:</b> {user.balance:.2f} ₽\n\n"
        f"{sub_info}\n\n"
        "Выберите действие:"
    )
    
    await callback.message.edit_text(
        cabinet_text,
        reply_markup=get_cabinet_keyboard(has_subscription),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "tariffs")
async def show_tariffs(callback: CallbackQuery):
    """Show available tariffs.
    
    Args:
        callback: Callback query
    """
    tariffs_text = (
        "📊 <b>Доступные тарифы</b>\n\n"
        
        "🥉 <b>Базовый - 990₽/мес</b>\n"
        "• База клиентов (до 500)\n"
        "• Рассылки (до 100 в день)\n"
        "• Импорт из txt\n"
        "• YClients интеграция\n\n"
        
        "🥈 <b>Стандарт - 1990₽/мес</b>\n"
        "• База клиентов (до 2000)\n"
        "• Рассылки (до 500 в день)\n"
        "• Импорт из txt и YClients\n"
        "• Автореакции (до 5 групп)\n"
        "• Автоответы (до 5 групп)\n\n"
        
        "🥇 <b>Премиум - 2990₽/мес</b>\n"
        "• Неограниченная база клиентов\n"
        "• Неограниченные рассылки\n"
        "• Все интеграции\n"
        "• Автореакции (безлимит)\n"
        "• Автоответы (безлимит)\n"
        "• Пересылка постов\n"
        "• Приоритетная поддержка\n\n"
        "Выберите подходящий тариф:"
    )
    
    await callback.message.edit_text(
        tariffs_text,
        reply_markup=get_tariffs_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


# Buy tariff handler moved to bot/handlers/payments.py


@router.callback_query(F.data == "balance_deposit")
async def show_balance_deposit(callback: CallbackQuery):
    """Show balance deposit options.
    
    Args:
        callback: Callback query
    """
    deposit_text = (
        "💰 <b>Пополнение баланса</b>\n\n"
        "Выберите сумму пополнения:\n\n"
        "• 500₽\n"
        "• 1000₽\n"
        "• 2000₽\n"
        "• 5000₽\n\n"
        "⚠️ Оплата будет доступна после интеграции с ЮKassa.\n"
        "Пока что эта функция находится в разработке."
    )
    
    await callback.message.edit_text(
        deposit_text,
        reply_markup=get_back_button("cabinet"),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "referral")
async def show_referral_program(callback: CallbackQuery, session: AsyncSession):
    """Show referral program.
    
    Args:
        callback: Callback query
        session: Database session
    """
    user_id = callback.from_user.id
    
    # Get user data
    result = await session.execute(
        select(User).where(User.telegram_id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        await callback.answer("❌ Пользователь не найден", show_alert=True)
        return
    
    # Count referrals
    result = await session.execute(
        select(User).where(User.referred_by_id == user.id)
    )
    referrals = result.scalars().all()
    referral_count = len(referrals)
    
    # Calculate earnings from referrals
    from database.models import Transaction, TransactionType
    result = await session.execute(
        select(Transaction)
        .where(Transaction.user_id == user.id)
        .where(Transaction.transaction_type == TransactionType.REFERRAL_BONUS)
    )
    referral_transactions = result.scalars().all()
    total_earned = sum(t.amount for t in referral_transactions)
    
    # Get bot username for referral link
    bot = callback.bot
    bot_me = await bot.me()
    referral_link = f"https://t.me/{bot_me.username}?start={user.referral_code}"
    
    # Build referrals list
    referrals_info = []
    for ref in referrals[:5]:  # Show only first 5
        ref_name = ref.first_name or ref.username or "Пользователь"
        # Check if they have subscription
        result = await session.execute(
            select(Subscription)
            .where(Subscription.user_id == ref.id)
            .where(Subscription.is_active == True)
        )
        has_sub = result.scalar_one_or_none() is not None
        status = "✅ Купил подписку" if has_sub else "👤 Зарегистрирован"
        referrals_info.append(f"• {ref_name} - {status}")
    
    referrals_list = "\n".join(referrals_info) if referrals_info else "Пока нет рефералов"
    
    referral_text = (
        "🎁 <b>Реферальная программа</b>\n\n"
        f"👥 <b>Приглашено друзей:</b> {referral_count}\n"
        f"💰 <b>Заработано:</b> {total_earned:.2f}₽\n\n"
        "💡 <b>Как это работает:</b>\n"
        "• Получайте 100₽ за каждого друга\n"
        "• Получайте 10% от их покупок подписок\n\n"
        f"👥 <b>Ваши рефералы:</b>\n{referrals_list}\n"
    )
    
    if referral_count > 5:
        referral_text += f"\n<i>И еще {referral_count - 5}...</i>\n"
    
    referral_text += (
        f"\n🔗 <b>Ваша реферальная ссылка:</b>\n"
        f"<code>{referral_link}</code>\n\n"
        "Поделитесь ссылкой с друзьями!"
    )
    
    await callback.message.edit_text(
        referral_text,
        reply_markup=get_back_button("cabinet"),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "transactions")
async def show_transactions(callback: CallbackQuery, session: AsyncSession):
    """Show transaction history.
    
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
    
    # Get last transactions
    result = await session.execute(
        select(Transaction)
        .where(Transaction.user_id == user.id)
        .order_by(Transaction.created_at.desc())
        .limit(10)
    )
    transactions = result.scalars().all()
    
    if not transactions:
        transactions_text = (
            "📜 <b>История транзакций</b>\n\n"
            "У вас пока нет транзакций."
        )
    else:
        transactions_list = []
        for txn in transactions:
            status_emoji = "✅" if txn.status == TransactionStatus.COMPLETED else "⏳" if txn.status == TransactionStatus.PENDING else "❌"
            amount_str = f"+{txn.amount}" if txn.amount > 0 else str(txn.amount)
            transactions_list.append(
                f"{status_emoji} {amount_str}₽ - {txn.transaction_type.value}\n"
                f"   {txn.created_at.strftime('%d.%m.%Y %H:%M')}"
            )
        
        transactions_text = (
            "📜 <b>История транзакций</b>\n\n"
            + "\n\n".join(transactions_list)
        )
    
    await callback.message.edit_text(
        transactions_text,
        reply_markup=get_back_button("cabinet"),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "manage_subscription")
async def manage_subscription(callback: CallbackQuery, session: AsyncSession):
    """Manage active subscription.
    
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
    
    # Get active subscription
    result = await session.execute(
        select(Subscription)
        .where(Subscription.user_id == user.id)
        .where(Subscription.is_active == True)
        .order_by(Subscription.end_date.desc())
    )
    subscription = result.scalar_one_or_none()
    
    if not subscription:
        await callback.answer("❌ У вас нет активной подписки", show_alert=True)
        return
    
    manage_text = (
        "🔄 <b>Управление подпиской</b>\n\n"
        f"📦 <b>Тариф:</b> {subscription.plan.value.title()}\n"
        f"📅 <b>Действует до:</b> {subscription.end_date.strftime('%d.%m.%Y')}\n"
        f"🔄 <b>Автопродление:</b> {'✅ Включено' if subscription.auto_renew else '❌ Выключено'}\n\n"
        "Функции управления подпиской будут добавлены после интеграции с ЮKassa."
    )
    
    await callback.message.edit_text(
        manage_text,
        reply_markup=get_back_button("cabinet"),
        parse_mode="HTML"
    )
    await callback.answer()

