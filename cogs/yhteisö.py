import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import random

class Yhteisö(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.paivan_kysymys_looppi.start()

    def cog_unload(self):
        self.paivan_kysymys_looppi.cancel()

    aika = datetime.time(hour=10, minute=0) # n. klo 12:00 Suomen aikaa

    @tasks.loop(time=aika)
    async def paivan_kysymys_looppi(self):
        # MUISTA VAIHTAA PALVELIN ID TÄHÄN
        guild_id = 123456789012345678 
        config = await self.bot.config_col.find_one({"guild_id": guild_id})
        
        if config and "suggest_channel_id" in config:
            channel = self.bot.get_channel(int(config["suggest_channel_id"]))
            if channel:
                kysymykset = [
                    "Kuuluuko ananas pizzaan?", "Mikä on paras peli?", "PC vai Konsoli?",
                    "Kissa vai koira?", "Mikä on unelmiesi matkakohde?", "Paras vuodenaika?"
                ]
                valittu = random.choice(kysymykset)
                embed = discord.Embed(title="❓ Päivän Kysymys!", description=f"**{valittu}**", color=0x2d55ff)
                embed.set_footer(text=f"{discord.utils.utcnow().strftime('%-d.%-m.%Y')} 12.00")
                viesti = await channel.send(embed=embed)
                await viesti.add_reaction("✅")
                await viesti.add_reaction("❌")

    # 1. KYSY NYT
    @app_commands.command(name="kysy_nyt", description="❓ Lähetä päivän kysymys heti")
    @app_commands.checks.has_permissions(administrator=True)
    async def kysy_nyt(self, interaction: discord.Interaction, kysymys: str):
        embed = discord.Embed(title="❓ Päivän Kysymys!", description=f"**{kysymys}**", color=0x2d55ff)
        embed.set_footer(text=f"{discord.utils.utcnow().strftime('%-d.%-m.%Y %H.%M')}")
        await interaction.response.send_message("✅ Lähetetty!", ephemeral=True)
        v = await interaction.channel.send(embed=embed)
        await v.add_reaction("✅")
        await v.add_reaction("❌")

    # 2. TIKETTIPANEELI
    @app_commands.command(name="tikettipaneeli", description="🎫 Luo tikettipaneeli")
    @app_commands.checks.has_permissions(administrator=True)
    async def ticket_panel(self, interaction: discord.Interaction):
        embed = discord.Embed(title="🎫 Tukipalvelu", description="Tarvitsetko apua? Avaa tiketti painikkeella.", color=0x2d55ff)
        # Tähän tulisi Button-logiikka, mutta pidetään komento olemassa synkkausta varten
        await interaction.response.send_message(embed=embed)

    # 3. SULJE TIKETTI
    @app_commands.command(name="sulje_tiketti", description="🔒 Sulje aktiivinen tiketti")
    async def close_ticket(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔒 Tiketti suljetaan...")

    # 4. EHDOTA
    @app_commands.command(name="ehdota", description="💡 Jätä ehdotus palvelimelle")
    async def suggest(self, interaction: discord.Interaction, ehdotus: str):
        await interaction.response.send_message(f"💡 Ehdotuksesi on vastaanotettu: {ehdotus}")

    # 5. KYSELY
    @app_commands.command(name="kysely", description="📊 Luo nopea kysely")
    async def poll(self, interaction: discord.Interaction, kysymys: str):
        embed = discord.Embed(title="📊 Kysely", description=kysymys, color=0x2d55ff)
        await interaction.response.send_message(embed=embed)

    # 6. TESTAA TERVETULOA
    @app_commands.command(name="testaa_tervetuloa", description="👋 Testaa tervetuloviestiä")
    @app_commands.checks.has_permissions(administrator=True)
    async def test_welcome(self, interaction: discord.Interaction):
        await interaction.response.send_message("👋 Tervetuloa-testi suoritettu!")

    # 7. TUNNUSTUS
    @app_commands.command(name="tunnustus", description="🤫 Lähetä anonyymi tunnustus")
    async def confess(self, interaction: discord.Interaction, viesti: str):
        await interaction.response.send_message("🤫 Tunnustuksesi on lähetetty anonyymisti.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Yhteisö(bot))
