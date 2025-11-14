"""Telethon userbot client."""
from typing import Optional
from telethon import TelegramClient
from telethon.sessions import StringSession
from utils.config import config
from utils.encryption import encryptor


class UserbotManager:
    """Manager for userbot clients."""
    
    def __init__(self):
        """Initialize userbot manager."""
        self.clients = {}
    
    async def create_client(
        self,
        user_id: int,
        phone_number: str,
        session_string: Optional[str] = None
    ) -> TelegramClient:
        """Create and connect userbot client.
        
        Args:
            user_id: User ID
            phone_number: Phone number
            session_string: Optional session string (encrypted)
            
        Returns:
            TelegramClient: Connected client
        """
        # Decrypt session string if provided
        decrypted_session = ""
        if session_string:
            try:
                decrypted_session = encryptor.decrypt(session_string)
            except Exception as e:
                print(f"Error decrypting session: {e}")
        
        # Create client with session
        session = StringSession(decrypted_session)
        client = TelegramClient(
            session,
            config.API_ID,
            config.API_HASH,
            device_model="Seller Bot",
            system_version="1.0",
            app_version="1.0"
        )
        
        # Connect client
        await client.connect()
        
        # Store client
        self.clients[user_id] = client
        
        return client
    
    async def authorize_client(
        self,
        client: TelegramClient,
        phone_number: str,
        code: Optional[str] = None,
        password: Optional[str] = None
    ) -> tuple[bool, str]:
        """Authorize client with phone, code, and password.
        
        Args:
            client: Telegram client
            phone_number: Phone number
            code: Verification code (optional)
            password: 2FA password (optional)
            
        Returns:
            Tuple of (success, message)
        """
        try:
            if not await client.is_user_authorized():
                if code is None:
                    # Send code request
                    await client.send_code_request(phone_number)
                    return False, "code_required"
                else:
                    # Sign in with code
                    try:
                        await client.sign_in(phone_number, code)
                    except Exception as e:
                        error_str = str(e)
                        if "Two-steps verification" in error_str or "2FA" in error_str:
                            if password:
                                await client.sign_in(password=password)
                            else:
                                return False, "password_required"
                        else:
                            return False, f"error: {error_str}"
            
            return True, "authorized"
        
        except Exception as e:
            return False, f"error: {str(e)}"
    
    async def get_session_string(self, client: TelegramClient) -> str:
        """Get encrypted session string from client.
        
        Args:
            client: Telegram client
            
        Returns:
            Encrypted session string
        """
        session_string = client.session.save()
        encrypted = encryptor.encrypt(session_string)
        return encrypted
    
    async def get_client(self, user_id: int) -> Optional[TelegramClient]:
        """Get existing userbot client.
        
        Args:
            user_id: User ID
            
        Returns:
            TelegramClient: Client if exists
        """
        return self.clients.get(user_id)
    
    async def disconnect_client(self, user_id: int):
        """Disconnect userbot client.
        
        Args:
            user_id: User ID
        """
        client = self.clients.get(user_id)
        if client:
            await client.disconnect()
            del self.clients[user_id]
    
    async def load_client_from_db(self, session_db, user_id: int) -> Optional[TelegramClient]:
        """Load client from database session.
        
        Args:
            session_db: Database session
            user_id: User ID
            
        Returns:
            TelegramClient if session exists
        """
        from database.models import UserSession, User
        from sqlalchemy import select
        
        # Check if already loaded
        if user_id in self.clients:
            return self.clients[user_id]
        
        # Get user
        result = await session_db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            return None
        
        # Get session
        result = await session_db.execute(
            select(UserSession).where(UserSession.user_id == user_id)
        )
        user_session = result.scalar_one_or_none()
        
        if not user_session:
            return None
        
        # Create client
        try:
            client = await self.create_client(
                user_id,
                user_session.phone_number,
                user_session.session_string
            )
            
            # Check if authorized
            if not await client.is_user_authorized():
                await client.disconnect()
                return None
            
            return client
        
        except Exception as e:
            print(f"Error loading client: {e}")
            return None


userbot_manager = UserbotManager()

