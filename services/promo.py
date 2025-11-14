"""Promo code service for inactive clients."""
from datetime import datetime, timedelta
from typing import List, Tuple
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import User, Client, PromoSettings, PromoLog


class PromoService:
    """Service for managing promo codes to inactive clients."""
    
    @staticmethod
    async def get_inactive_clients(
        session: AsyncSession,
        user_id: int,
        inactive_days: int = 30
    ) -> List[Client]:
        """Get list of inactive clients.
        
        Args:
            session: Database session
            user_id: User ID
            inactive_days: Number of days to consider as inactive
            
        Returns:
            List of inactive clients
        """
        cutoff_date = datetime.utcnow() - timedelta(days=inactive_days)
        
        result = await session.execute(
            select(Client)
            .where(Client.user_id == user_id)
            .where(Client.last_order_date.isnot(None))
            .where(Client.last_order_date < cutoff_date)
            .where(Client.telegram_id.isnot(None))
        )
        
        return result.scalars().all()
    
    @staticmethod
    async def check_promo_sent(
        session: AsyncSession,
        client_id: int,
        days_ago: int = 30
    ) -> bool:
        """Check if promo was sent to client recently.
        
        Args:
            session: Database session
            client_id: Client ID
            days_ago: Days to check back
            
        Returns:
            True if promo was sent recently
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days_ago)
        
        result = await session.execute(
            select(PromoLog)
            .where(PromoLog.client_id == client_id)
            .where(PromoLog.sent_at > cutoff_date)
        )
        
        return result.scalar_one_or_none() is not None
    
    @staticmethod
    async def send_promo_to_inactive_clients(
        session: AsyncSession,
        bot,
        user_id: int
    ) -> Tuple[int, int]:
        """Send promo codes to inactive clients.
        
        Args:
            session: Database session
            bot: Bot instance
            user_id: User ID
            
        Returns:
            Tuple of (sent_count, error_count)
        """
        # Get promo settings
        result = await session.execute(
            select(PromoSettings).where(PromoSettings.user_id == user_id)
        )
        promo_settings = result.scalar_one_or_none()
        
        if not promo_settings or not promo_settings.is_active:
            return 0, 0
        
        # Get inactive clients
        inactive_clients = await PromoService.get_inactive_clients(
            session,
            user_id,
            promo_settings.inactive_days
        )
        
        sent = 0
        errors = 0
        
        for client in inactive_clients:
            # Check if promo already sent
            if await PromoService.check_promo_sent(session, client.id):
                continue
            
            # Send promo
            try:
                # Replace variables in message
                message = promo_settings.promo_message
                message = message.replace("{имя}", client.name)
                
                await bot.send_message(
                    client.telegram_id,
                    message,
                    parse_mode="HTML"
                )
                
                # Log success
                log = PromoLog(
                    user_id=user_id,
                    client_id=client.id,
                    success=True
                )
                session.add(log)
                sent += 1
                
            except Exception as e:
                # Log error
                log = PromoLog(
                    user_id=user_id,
                    client_id=client.id,
                    success=False
                )
                session.add(log)
                errors += 1
                print(f"Error sending promo to {client.telegram_id}: {e}")
        
        # Update last check
        promo_settings.last_check = datetime.utcnow()
        await session.commit()
        
        return sent, errors
    
    @staticmethod
    async def get_or_create_promo_settings(
        session: AsyncSession,
        user_id: int
    ) -> PromoSettings:
        """Get or create promo settings for user.
        
        Args:
            session: Database session
            user_id: User ID
            
        Returns:
            PromoSettings instance
        """
        result = await session.execute(
            select(PromoSettings).where(PromoSettings.user_id == user_id)
        )
        promo_settings = result.scalar_one_or_none()
        
        if not promo_settings:
            promo_settings = PromoSettings(
                user_id=user_id,
                is_active=False,
                inactive_days=30,
                promo_message=(
                    "👋 Привет, {имя}!\n\n"
                    "Мы скучали по вам! 😊\n\n"
                    "Специально для вас промокод на скидку 10%:\n"
                    "<code>COMEBACK10</code>\n\n"
                    "Ждем вас снова! ❤️"
                )
            )
            session.add(promo_settings)
            await session.commit()
        
        return promo_settings

