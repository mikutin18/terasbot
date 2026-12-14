# -*- coding: utf-8 -*-
import os
import aiohttp
import discord
from discord.ext import commands
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv(override=True)


class TerasBot(commands.Bot):

    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        self._startup_notified = False

    async def setup_hook(self):
        self.aiohttp_session = aiohttp.ClientSession()

        mongo_url = (
            os.getenv("MONGODB_URL")
            or os.getenv("MONGO_URL")
            or "mongodb://localhost:27017"
        )
        self.db_client = AsyncIOMotorClient(mongo_url)
        self.db = self.db_client["terasbotti"]
        self.config_col = self.db["configs"]

        cogs = [
            "cogs.admin",
            "cogs.admin_config",
            "cogs.ai_toiminnot",
            "cogs.info",
            "cogs.kysely",
            "cogs.lokit",
            "cogs.moderointi",
            "cogs.musiikki",
            "cogs.saa",
            "cogs.status",
            "cogs.striimit",
            "cogs.synttarit",
            "cogs.tervetuloa",
            "cogs.tikettipaneeli",
            "cogs.varmuuskopio",
            "cogs.viihde",
            "cogs.youtube_ilmoitukset",
            "cogs.error_handler",
            "cogs.ilmaiset_pelit",
            "cogs.paivan_kysymys",
        ]

        print("--- Moduulien lataus aloitetaan ---")
        for cog in cogs:
            try:
                await self.load_extension(cog)
                print(f"✅ Ladattu: {cog}")
            except Exception as e:
                print(f"❌ Virhe ladatessa {cog}: {e}")

        try:
            from cogs.tikettipaneeli import TicketControlView, TicketLaunchView

            self.add_view(TicketLaunchView(self))
            self.add_view(TicketControlView(self))
            print("✅ Persistent viewt rekisteröity.")
        except Exception as e:
            print(f"ℹ️ Huomio persistent viewien latauksessa: {e}")

        try:
            await self.tree.sync()
            print("✅ Slash-komennot synkronoitu globaalisti kaikille palvelimille!")
        except Exception as e:
            print(f"❌ Komentojen synkronointi epäonnistui: {e}")

        print("--- Botti on täysin valmis ja online! ---")

    async def on_ready(self):
        print(f"✅ Kirjauduttu sisään nimellä {self.user}")
        if self._startup_notified:
            return
        self._startup_notified = True

        try:
            app_info = await self.application_info()
            owner = (
                app_info.team.owner
                if app_info.team and app_info.team.owner
                else (
                    app_info.team.members[0].user
                    if app_info.team and app_info.team.members
                    else app_info.owner
                )
            )
            if owner:
                embed = discord.Embed(
                    title="🟢 Botti linjoilla!",
                    description=(
                        "TeräsBot on käynnistetty onnistuneesti ja on nyt täydessä"
                        " toimintavalmiudessa."
                    ),
                    color=0x2ECC71,
                )
                await owner.send(embed=embed)
                print("Käynnistysilmoitus lähetetty kehittäjän yksityisviesteihin.")
        except discord.Forbidden:
            print("En voinut lähettää DM-viestiä omistajalle (suljetut yksityisviestit).")
        except Exception as e:
            print(f"Virhe käynnistysilmoituksen lähetyksessä: {e}")

    async def close(self):
        if (
            hasattr(self, "aiohttp_session")
            and self.aiohttp_session
            and not self.aiohttp_session.closed
        ):
            await self.aiohttp_session.close()
        if hasattr(self, "db_client") and self.db_client:
            self.db_client.close()
        await super().close()


bot = TerasBot()

if __name__ == "__main__":
    token = os.getenv("DISCORD_TOKEN")
    if token:
        print(f"DEBUG: Token löytyi (pituus: {len(token)})")
        bot.run(token.strip())
    else:
        print("❌ DISCORD_TOKEN puuttuu .env-tiedostosta!")
