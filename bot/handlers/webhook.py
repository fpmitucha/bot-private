"""Webhook handlers for payment notifications."""
import json
from aiogram import Router, Bot
from aiogram.types import Update
from sqlalchemy.ext.asyncio import AsyncSession

from services.yookassa import YooKassaService
from bot.handlers.payments import process_successful_payment

router = Router()


async def process_yookassa_webhook(data: dict, session: AsyncSession, bot: Bot):
    """Process YooKassa webhook notification.
    
    Args:
        data: Webhook data from YooKassa
        session: Database session
        bot: Bot instance
    """
    event = data.get("event")
    payment_data = data.get("object")
    
    if not payment_data:
        return
    
    payment_id = payment_data.get("id")
    status = payment_data.get("status")
    metadata = payment_data.get("metadata", {})
    
    user_id = metadata.get("user_id")
    
    if not user_id:
        return
    
    # Process successful payment
    if event == "payment.succeeded" and status == "succeeded":
        payment_method_id = payment_data.get("payment_method", {}).get("id")
        
        # Extract tariff from description or metadata
        description = payment_data.get("description", "")
        tariff = "basic"  # Default
        
        if "Стандарт" in description:
            tariff = "standard"
        elif "Премиум" in description:
            tariff = "premium"
        
        await process_successful_payment(
            session,
            bot,
            payment_id,
            int(user_id),
            tariff,
            payment_method_id
        )
    
    # Process failed payment
    elif event == "payment.canceled" or status == "canceled":
        from database.models import User, Transaction, TransactionStatus
        from sqlalchemy import select
        
        # Update transaction status
        result = await session.execute(
            select(Transaction).where(Transaction.payment_id == payment_id)
        )
        transaction = result.scalar_one_or_none()
        
        if transaction:
            transaction.status = TransactionStatus.FAILED
            await session.commit()
            
            # Notify user
            result = await session.execute(
                select(User).where(User.id == int(user_id))
            )
            user = result.scalar_one_or_none()
            
            if user:
                try:
                    await bot.send_message(
                        user.telegram_id,
                        "❌ <b>Оплата не прошла</b>\n\n"
                        "Попробуйте еще раз или используйте другой способ оплаты.",
                        parse_mode="HTML"
                    )
                except Exception:
                    pass

