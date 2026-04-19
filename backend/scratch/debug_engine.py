from app.core.config import settings
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import create_async_engine
import os

_async_url = settings.DATABASE_URL.replace(
    "mysql+pymysql://", "mysql+aiomysql://"
).replace(
    "mysql://", "mysql+aiomysql://"
)

print(f"Sync URL: {settings.DATABASE_URL}")
print(f"Async URL: {_async_url}")

try:
    engine = create_engine(settings.DATABASE_URL)
    print("Sync Engine created successfully")
    
    async_engine = create_async_engine(_async_url)
    print("Async Engine created successfully")
except Exception as e:
    import traceback
    traceback.print_exc()
