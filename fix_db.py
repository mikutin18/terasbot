import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv

load_dotenv()

async def fix():
    # Käytetään suoraan URL:ia varmuuden vuoksi
    uri = "mongodb+srv://botuser:TerasRauta2026@botti.37hzfi5.mongodb.net/terasbot_db?retryWrites=true&w=majority&appName=botti"
    client = AsyncIOMotorClient(uri)
    db = client.terasbot_db
    
    # Oletusasetukset
    default_config = {
        "prefix": "/",
        "admin_role_id": 0,
        "mod_role_id": 0
    }
    
    # Päivitetään tai luodaan (upsert)
    await db.settings.update_one(
        {"_id": "config"},
        {"$setOnInsert": default_config},
        upsert=True
    )
    print("✅ Tietokannan oletusasetukset luotu onnistuneesti!")
    client.close()

if __name__ == "__main__":
    asyncio.run(fix())
