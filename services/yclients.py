"""YClients API integration (placeholder for future implementation)."""
import aiohttp
from typing import List, Dict, Optional
from utils.config import config


class YClientsAPI:
    """YClients API client."""
    
    BASE_URL = "https://api.yclients.com/api/v1"
    
    def __init__(self, bearer_token: Optional[str] = None):
        """Initialize YClients API client.
        
        Args:
            bearer_token: Bearer token for API authentication
        """
        self.bearer_token = bearer_token or config.YCLIENTS_BEARER_TOKEN
        self.headers = {
            "Accept": "application/vnd.yclients.v2+json",
            "Authorization": f"Bearer {self.bearer_token}",
        }
    
    async def get_clients(self, company_id: int, page: int = 1) -> List[Dict]:
        """Get clients from YClients.
        
        Args:
            company_id: Company ID in YClients
            page: Page number (default: 1)
            
        Returns:
            List of clients
        """
        async with aiohttp.ClientSession() as session:
            url = f"{self.BASE_URL}/company/{company_id}/clients"
            params = {"page": page, "count": 200}
            
            try:
                async with session.get(url, headers=self.headers, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get("data", [])
                    elif response.status == 401:
                        print("YClients: Unauthorized - check bearer token")
                    elif response.status == 404:
                        print(f"YClients: Company {company_id} not found")
                    else:
                        print(f"YClients: Error {response.status}")
                    return []
            except Exception as e:
                print(f"YClients API error: {e}")
                return []
    
    async def get_client_records(
        self,
        company_id: int,
        client_id: int,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> List[Dict]:
        """Get client records (orders) from YClients.
        
        Args:
            company_id: Company ID in YClients
            client_id: Client ID in YClients
            start_date: Start date in format YYYY-MM-DD (optional)
            end_date: End date in format YYYY-MM-DD (optional)
            
        Returns:
            List of client records
        """
        async with aiohttp.ClientSession() as session:
            url = f"{self.BASE_URL}/records/{company_id}"
            params = {"client_id": client_id}
            
            if start_date:
                params["start_date"] = start_date
            if end_date:
                params["end_date"] = end_date
            
            try:
                async with session.get(url, headers=self.headers, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get("data", [])
                    return []
            except Exception as e:
                print(f"YClients API error: {e}")
                return []
    
    async def sync_clients(
        self,
        session_db,
        user_id: int,
        company_id: int
    ) -> tuple[int, int]:
        """Synchronize clients from YClients to database.
        
        Args:
            session_db: Database session
            user_id: User ID in our system
            company_id: Company ID in YClients
            
        Returns:
            Tuple of (imported_count, updated_count)
        """
        from database.models import Client
        from sqlalchemy import select
        from datetime import datetime
        
        imported = 0
        updated = 0
        page = 1
        
        while True:
            clients_data = await self.get_clients(company_id, page)
            
            if not clients_data:
                break
            
            for client_data in clients_data:
                try:
                    # Check if client exists
                    phone = client_data.get("phone", "")
                    name = client_data.get("name", "")
                    
                    if not name:
                        continue
                    
                    # Try to find existing client by phone
                    existing_client = None
                    if phone:
                        result = await session_db.execute(
                            select(Client)
                            .where(Client.user_id == user_id)
                            .where(Client.phone == phone)
                        )
                        existing_client = result.scalar_one_or_none()
                    
                    # Get last visit date
                    last_visit_time = client_data.get("last_visit_time")
                    last_order_date = None
                    if last_visit_time:
                        try:
                            last_order_date = datetime.fromisoformat(last_visit_time.replace("Z", "+00:00"))
                        except Exception:
                            pass
                    
                    if existing_client:
                        # Update existing client
                        existing_client.name = name
                        if last_order_date:
                            existing_client.last_order_date = last_order_date
                        updated += 1
                    else:
                        # Create new client
                        new_client = Client(
                            user_id=user_id,
                            name=name,
                            phone=phone if phone else None,
                            last_order_date=last_order_date,
                            source="yclients"
                        )
                        session_db.add(new_client)
                        imported += 1
                
                except Exception as e:
                    print(f"Error processing client: {e}")
                    continue
            
            page += 1
            
            # Limit to prevent infinite loops
            if page > 100:
                break
        
        await session_db.commit()
        return imported, updated

