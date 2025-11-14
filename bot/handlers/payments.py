"""Payment handlers."""
from datetime import datetime, timedelta
from aiogram import Router, F
from aiogram.types import CallbackQuery, LabeledPrice, PreCheckoutQuery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import User, Subscription, Transaction, TransactionType, TransactionStatus, SubscriptionTier
from bot.keyboards.inline import get_back_button
from services.yookassa import YooKassaService
from services.subscription import SubscriptionService

router = Router()

# Prices in rubles
TARIFF_PRICES = {
    "basic": 990,
    "standard": 1990,
    "premium": 2990
}

TARIFF_NAMES = {
    "basic": "Базовый",
    "standard": "Стандарт",
    "premium": "Премиум"
}


@router.callback_query(F.data.startswith("buy_"))
async def process_tariff_purchase(callback: CallbackQuery, session: AsyncSession):
    """Process tariff purchase with YooKassa.
    
    Args:
        callback: Callback query
        session: Database session
    """
    user_id = callback.from_user.id
    tariff = callback.data.split("_")[1]
    
    # Get user
    result = await session.execute(
        select(User).where(User.telegram_id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        await callback.answer("❌ Пользователь не найден", show_alert=True)
        return
    
    price = TARIFF_PRICES.get(tariff, 0)
    tariff_name = TARIFF_NAMES.get(tariff, "Unknown")
    
    # Create payment with YooKassa
    yookassa = YooKassaService()
    
    try:
        payment = await yookassa.create_payment(
            amount=float(price),
            description=f"Подписка {tariff_name} на 1 месяц",
            return_url=f"https://t.me/your_bot",  # Replace with actual bot link
            user_id=user.id,
            save_payment_method=True  # For auto-renewal
        )
        
        if payment:
            # Create pending transaction
            transaction = Transaction(
                user_id=user.id,
                amount=float(price),
                transaction_type=TransactionType.SUBSCRIPTION,
                status=TransactionStatus.PENDING,
                payment_id=payment.id,
                description=f"Покупка подписки {tariff_name}"
            )
            session.add(transaction)
            await session.commit()
            
            # Get payment URL
            confirmation_url = payment.confirmation.confirmation_url
            
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            from aiogram.types import InlineKeyboardButton
            
            builder = InlineKeyboardBuilder()
            builder.row(
                InlineKeyboardButton(text="💳 Оплатить", url=confirmation_url)
            )
            builder.row(
                InlineKeyboardButton(text="🔙 Назад", callback_data="tariffs")
            )
            
            await callback.message.edit_text(
                f"💳 <b>Оплата подписки</b>\n\n"
                f"📦 <b>Тариф:</b> {tariff_name}\n"
                f"💰 <b>Стоимость:</b> {price}₽\n\n"
                f"Нажмите кнопку ниже для оплаты.\n"
                f"После успешной оплаты подписка активируется автоматически.",
                reply_markup=builder.as_markup(),
                parse_mode="HTML"
            )
            await callback.answer()
        else:
            await callback.message.edit_text(
                "❌ <b>Ошибка создания платежа</b>\n\n"
                "Попробуйте позже или обратитесь в поддержку.",
                reply_markup=get_back_button("tariffs"),
                parse_mode="HTML"
            )
            await callback.answer()
    
    except Exception as e:
        print(f"Payment error: {e}")
        await callback.message.edit_text(
            f"❌ <b>Ошибка оплаты</b>\n\n"
            f"Проверьте настройки ЮKassa в .env файле.\n\n"
            f"Пока что эта функция находится в тестировании.",
            reply_markup=get_back_button("tariffs"),
            parse_mode="HTML"
        )
        await callback.answer()


async def process_successful_payment(
    session: AsyncSession,
    bot,
    payment_id: str,
    user_id: int,
    tariff: str,
    payment_method_id: str = None
):
    """Process successful payment.
    
    Args:
        session: Database session
        bot: Bot instance
        payment_id: Payment ID from YooKassa
        user_id: User ID
        tariff: Tariff name
        payment_method_id: Payment method ID for auto-renewal
    """
    # Get user
    result = await session.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        return
    
    # Update transaction status
    result = await session.execute(
        select(Transaction).where(Transaction.payment_id == payment_id)
    )
    transaction = result.scalar_one_or_none()
    
    if transaction:
        transaction.status = TransactionStatus.COMPLETED
    
    # Create subscription
    tier_map = {
        "basic": SubscriptionTier.BASIC,
        "standard": SubscriptionTier.STANDARD,
        "premium": SubscriptionTier.PREMIUM
    }
    
    tier = tier_map.get(tariff, SubscriptionTier.BASIC)
    
    await SubscriptionService.create_subscription(
        session,
        user_id=user.id,
        plan=tier,
        duration_days=30,
        auto_renew=payment_method_id is not None,
        payment_method_id=payment_method_id
    )
    
    # Notify user
    tariff_name = TARIFF_NAMES.get(tariff, "Unknown")
    
    try:
        await bot.send_message(
            user.telegram_id,
            f"✅ <b>Оплата успешна!</b>\n\n"
            f"📦 Подписка <b>{tariff_name}</b> активирована на 30 дней.\n\n"
            f"Спасибо за покупку! 🎉",
            parse_mode="HTML"
        )
    except Exception:
        pass
    
    # Give bonus to referrer if exists
    if user.referred_by_id:
        result = await session.execute(
            select(User).where(User.id == user.referred_by_id)
        )
        referrer = result.scalar_one_or_none()
        
        if referrer:
            bonus = TARIFF_PRICES.get(tariff, 0) * 0.1  # 10% bonus
            referrer.balance += bonus
            
            # Create transaction
            ref_transaction = Transaction(
                user_id=referrer.id,
                amount=bonus,
                transaction_type=TransactionType.REFERRAL_BONUS,
                status=TransactionStatus.COMPLETED,
                description=f"10% от покупки подписки рефералом @{user.username or 'пользователь'}"
            )
            session.add(ref_transaction)
            
            # Notify referrer
            try:
                await bot.send_message(
                    referrer.telegram_id,
                    f"💰 <b>Реферальный бонус!</b>\n\n"
                    f"Ваш реферал купил подписку {tariff_name}\n"
                    f"Вам начислено: {bonus:.2f}₽\n\n"
                    f"Новый баланс: {referrer.balance:.2f}₽",
                    parse_mode="HTML"
                )
            except Exception:
                pass
    
    await session.commit()

