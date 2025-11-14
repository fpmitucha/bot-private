"""Background tasks for bot."""
import asyncio
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import select

from database.database import async_session_maker
from database.models import User, Subscription
from services.subscription import SubscriptionService
from services.yookassa import YooKassaService
from services.promo import PromoService


async def check_subscription_renewals(bot):
    """Check and process subscription renewals.
    
    Args:
        bot: Bot instance
    """
    async with async_session_maker() as session:
        # Get subscriptions ending in 3 days
        three_days_later = datetime.utcnow() + timedelta(days=3)
        
        result = await session.execute(
            select(Subscription)
            .where(Subscription.is_active == True)
            .where(Subscription.end_date <= three_days_later)
            .where(Subscription.end_date > datetime.utcnow())
        )
        expiring_subscriptions = result.scalars().all()
        
        yookassa = YooKassaService()
        
        for subscription in expiring_subscriptions:
            # Get user
            result = await session.execute(
                select(User).where(User.id == subscription.user_id)
            )
            user = result.scalar_one_or_none()
            
            if not user:
                continue
            
            days_left = (subscription.end_date - datetime.utcnow()).days
            
            # Notify about upcoming renewal
            if subscription.auto_renew and subscription.payment_method_id:
                try:
                    await bot.send_message(
                        user.telegram_id,
                        f"🔔 <b>Уведомление о продлении</b>\n\n"
                        f"Ваша подписка <b>{subscription.plan.value.title()}</b> "
                        f"будет автоматически продлена через {days_left} дня.\n\n"
                        f"Для отключения автопродления перейдите в Личный кабинет.",
                        parse_mode="HTML"
                    )
                except Exception:
                    pass
                
                # Try to renew if 1 day left
                if days_left <= 1:
                    try:
                        # Get price for subscription
                        from bot.handlers.payments import TARIFF_PRICES
                        
                        tariff_map = {
                            "basic": "basic",
                            "standard": "standard",
                            "premium": "premium"
                        }
                        tariff = tariff_map.get(subscription.plan.value, "basic")
                        price = TARIFF_PRICES.get(tariff, 990)
                        
                        # Create auto payment
                        payment = await yookassa.create_auto_payment(
                            amount=float(price),
                            payment_method_id=subscription.payment_method_id,
                            description=f"Автопродление подписки {subscription.plan.value.title()}",
                            user_id=user.id
                        )
                        
                        if payment and payment.status == "succeeded":
                            # Extend subscription
                            subscription.end_date = datetime.utcnow() + timedelta(days=30)
                            await session.commit()
                            
                            # Notify success
                            try:
                                await bot.send_message(
                                    user.telegram_id,
                                    f"✅ <b>Подписка продлена!</b>\n\n"
                                    f"Ваша подписка <b>{subscription.plan.value.title()}</b> "
                                    f"продлена на 30 дней.\n\n"
                                    f"Спасибо! 🎉",
                                    parse_mode="HTML"
                                )
                            except Exception:
                                pass
                        else:
                            # Payment failed
                            subscription.is_active = False
                            subscription.auto_renew = False
                            await session.commit()
                            
                            try:
                                await bot.send_message(
                                    user.telegram_id,
                                    f"❌ <b>Ошибка автопродления</b>\n\n"
                                    f"Не удалось продлить подписку.\n"
                                    f"Пожалуйста, проверьте способ оплаты или продлите вручную.",
                                    parse_mode="HTML"
                                )
                            except Exception:
                                pass
                    
                    except Exception as e:
                        print(f"Auto-renewal error: {e}")
            
            # Notify about expiration if no auto-renew
            else:
                if days_left <= 3:
                    try:
                        await bot.send_message(
                            user.telegram_id,
                            f"⚠️ <b>Подписка заканчивается</b>\n\n"
                            f"Ваша подписка <b>{subscription.plan.value.title()}</b> "
                            f"заканчивается через {days_left} дня.\n\n"
                            f"Продлите подписку, чтобы продолжить пользоваться всеми функциями.",
                            parse_mode="HTML"
                        )
                    except Exception:
                        pass


async def check_expired_subscriptions(bot):
    """Check and deactivate expired subscriptions.
    
    Args:
        bot: Bot instance
    """
    async with async_session_maker() as session:
        await SubscriptionService.check_expired_subscriptions(session)


async def send_promo_to_inactive(bot):
    """Send promo codes to inactive clients.
    
    Args:
        bot: Bot instance
    """
    async with async_session_maker() as session:
        # Get all users with active promo settings
        from database.models import PromoSettings
        
        result = await session.execute(
            select(PromoSettings).where(PromoSettings.is_active == True)
        )
        promo_settings_list = result.scalars().all()
        
        for promo_settings in promo_settings_list:
            try:
                await PromoService.send_promo_to_inactive_clients(
                    session,
                    bot,
                    promo_settings.user_id
                )
            except Exception as e:
                print(f"Error sending promos for user {promo_settings.user_id}: {e}")


def start_background_tasks(bot):
    """Start background tasks.
    
    Args:
        bot: Bot instance
    """
    scheduler = AsyncIOScheduler()
    
    # Check subscription renewals every hour
    scheduler.add_job(
        check_subscription_renewals,
        CronTrigger(hour="*"),
        args=[bot],
        id="check_renewals"
    )
    
    # Check expired subscriptions daily at 00:00
    scheduler.add_job(
        check_expired_subscriptions,
        CronTrigger(hour=0, minute=0),
        args=[bot],
        id="check_expired"
    )
    
    # Send promo codes daily at 10:00
    scheduler.add_job(
        send_promo_to_inactive,
        CronTrigger(hour=10, minute=0),
        args=[bot],
        id="send_promos"
    )
    
    scheduler.start()
    return scheduler

