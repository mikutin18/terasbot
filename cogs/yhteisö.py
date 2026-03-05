import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import random
import asyncio

class Yhteisö(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.automaatio_looppi.start()

    def cog_unload(self):
        self.automaatio_looppi.cancel()

    @tasks.loop(minutes=60)
    async def automaatio_looppi(self):
        # Odotetaan, että botti on valmis ennen kuin ajetaan looppia
        await self.bot.wait_until_ready()
        
        nyt = datetime.datetime.now()
        tunti = nyt.hour
        viikonpaiva = nyt.weekday()
        
        # KORJATTU: Tavallinen for-looppi (ei async for)
        for guild in self.bot.guilds:
            config = await self.bot.config_col.find_one({"guild_id": guild.id})
            if not config: continue

            channel_id = config.get("announcement_channel_id") or config.get("suggest_channel_id")
            if not channel_id: continue
            
            channel = self.bot.get_channel(int(channel_id))
            if not channel: continue

            if tunti == 12:
                kysymykset = ["Kuuluuko ananas pizzaan?", "PC vai Konsoli?", "Kissa vai koira?"]
                valittu = random.choice(kysymykset)
                embed = discord.Embed(title="❓ Päivän Kysymys!", description=f"**{valittu}**", color=0x2d55ff)
                v = await channel.send(embed=embed)
                await v.add_reaction("✅")
                await v.add_reaction("❌")
            elif viikonpaiva == 0 and tunti == 9:
                embed = discord.Embed(title="☕ Maanantai", description="Uusi viikko alkaa! 💪", color=0x5865F2)
                await channel.send(embed=embed)
            elif viikonpaiva == 4 and tunti == 16:
                embed = discord.Embed(title="🎉 Perjantai!", description="Viikonloppu häämöttää! 🎮", color=0x1DB954)
                await channel.send(embed=embed)

    # --- KOMENNOT (Pysyvät samoina) ---

    @app_commands.command(name="ehdota", description="💡 Jätä ehdotus palvelimelle")
    async def suggest(self, interaction: discord.Interaction, ehdotus: str):
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        if config and "suggest_channel_id" in config:
            channel = self.bot.get_channel(int(config["suggest_channel_id"]))
            embed = discord.Embed(title="💡 Uusi Ehdotus", description=ehdotus, color=0xffff00)
            embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
            v = await channel.send(embed=embed)
            await v.add_reaction("👍")
            await v.add_reaction("👎")
            await v.add_reaction("🤔")
            await interaction.response.send_message("✅ Ehdotus lähetetty!", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Ehdotuskanavaa ei ole asetettu!", ephemeral=True)

    @app_commands.command(name="kysy_nyt", description="❓ Lähetä päivän kysymys heti")
    @app_commands.checks.has_permissions(administrator=True)
    async def kysy_nyt(self, interaction: discord.Interaction, kysymys: str):
        embed = discord.Embed(title="❓ Päivän Kysymys!", description=f"**{kysymys}**", color=0x2d55ff)
        await interaction.response.send_message("✅ Lähetetty!", ephemeral=True)
        v = await interaction.channel.send(embed=embed)
        await v.add_reaction("✅")
        await v.add_reaction("❌")

    @app_commands.command(name="tunnustus", description="🤫 Lähetä anonyymi tunnustus")
    async def confess(self, interaction: discord.Interaction, viesti: str):
        embed = discord.Embed(title="🤫 Anonyymi Tunnustus", description=viesti, color=0x2f3136)
        await interaction.channel.send(embed=embed)
        await interaction.response.send_message("✅ Tunnustus lähetetty!", ephemeral=True)

    @app_commands.command(name="kysely", description="📊 Luo nopea kysely")
    async def poll(self, interaction: discord.Interaction, kysymys: str):
        embed = discord.Embed(title="📊 Kysely", description=kysymys, color=0x2d55ff)
        await interaction.response.send_message("✅ Kysely luotu!", ephemeral=True)
        v = await interaction.channel.send(embed=embed)
        await v.add_reaction("✅")
        await v.add_reaction("❌")

    @app_commands.command(name="tikettipaneeli", description="🎫 Luo tikettipaneeli")
    @app_commands.checks.has_permissions(administrator=True)
    async def ticket_panel(self, interaction: discord.Interaction):
        embed = discord.Embed(title="🎫 Tukipalvelu", description="Tarvitsetko apua? Avaa tiketti.", color=0x2d55ff)
        await interaction.response.send_message("✅ Paneeli luotu!", ephemeral=True)
        await interaction.channel.send(embed=embed)

    @app_commands.command(name="sulje_tiketti", description="🔒 Sulje aktiivinen tiketti")
    async def close_ticket(self, interaction: discord.Interaction):
        if "ticket-" in interaction.channel.name:
            await interaction.response.send_message("🔒 Suljetaan...")
            await asyncio.sleep(5)
            await interaction.channel.delete()
        else:
            await interaction.response.send_message("❌ Tämä ei ole tiketti!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Yhteisö(bot))
