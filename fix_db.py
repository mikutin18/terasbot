import asyncio
import os
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv()


async def fix():
    uri = os.getenv("MONGODB_URL")
    if not uri:
        raise ValueError("MONGODB_URL-ympäristömuuttuja puuttuu!")

    client = AsyncIOMotorClient(uri)
    db = client.terasbot_db

    default_config = {
        "prefix": "/",
        "admin_role_id": 0,
        "mod_role_id": 0,
    }

    await db.settings.update_one(
        {"_id": "config"},
        {"$setOnInsert": default_config},
        upsert=True,
    )
    print("✅ Tietokannan oletusasetukset luotu onnistuneesti!")
    client.close()


if __name__ == "__main__":
    asyncio.run(fix())