"""Subscription management service (placeholder for future implementation)."""
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import User, Subscription, SubscriptionTier


class SubscriptionService:
    """Service for managing user subscriptions."""
    
    @staticmethod
    async def create_subscription(
        session: AsyncSession,
        user_id: int,
        plan: SubscriptionTier,
        duration_days: int = 30,
        auto_renew: bool = False,
        payment_method_id: Optional[str] = None
    ) -> Subscription:
        """Create new subscription for user.
        
        Args:
            session: Database session
            user_id: User ID
            plan: Subscription plan
            duration_days: Subscription duration in days
            auto_renew: Enable auto-renewal
            payment_method_id: Payment method ID for auto-renewal
            
        Returns:
            Created subscription
        """
        start_date = datetime.utcnow()
        end_date = start_date + timedelta(days=duration_days)
        
        # Deactivate old subscriptions
        await session.execute(
            select(Subscription)
            .where(Subscription.user_id == user_id)
            .where(Subscription.is_active == True)
        )
        
        subscription = Subscription(
            user_id=user_id,
            plan=plan,
            start_date=start_date,
            end_date=end_date,
            auto_renew=auto_renew,
            payment_method_id=payment_method_id,
            is_active=True
        )
        
        session.add(subscription)
        
        # Update user subscription tier
        result = await session.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        if user:
            user.subscription_tier = plan
        
        await session.commit()
        return subscription
    
    @staticmethod
    async def get_active_subscription(
        session: AsyncSession,
        user_id: int
    ) -> Optional[Subscription]:
        """Get active subscription for user.
        
        Args:
            session: Database session
            user_id: User ID
            
        Returns:
            Active subscription or None
        """
        result = await session.execute(
            select(Subscription)
            .where(Subscription.user_id == user_id)
            .where(Subscription.is_active == True)
            .where(Subscription.end_date > datetime.utcnow())
            .order_by(Subscription.end_date.desc())
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def check_expired_subscriptions(session: AsyncSession):
        """Check and deactivate expired subscriptions.
        
        Args:
            session: Database session
        """
        result = await session.execute(
            select(Subscription)
            .where(Subscription.is_active == True)
            .where(Subscription.end_date < datetime.utcnow())
        )
        expired_subscriptions = result.scalars().all()
        
        for subscription in expired_subscriptions:
            subscription.is_active = False
            
            # Update user tier to FREE
            result = await session.execute(
                select(User).where(User.id == subscription.user_id)
            )
            user = result.scalar_one_or_none()
            if user:
                user.subscription_tier = SubscriptionTier.FREE
        
        await session.commit()

