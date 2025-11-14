"""Database setup script - creates initial migration."""
import asyncio
import sys
from database.database import init_db


async def setup():
    """Setup database."""
    print("🔧 Setting up database...")
    try:
        await init_db()
        print("✅ Database initialized successfully!")
        print("\n📝 To create migrations, run:")
        print("   alembic revision --autogenerate -m 'Initial migration'")
        print("\n📤 To apply migrations, run:")
        print("   alembic upgrade head")
    except Exception as e:
        print(f"❌ Error setting up database: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(setup())

