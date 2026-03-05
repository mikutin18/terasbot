import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime
import random

class Yhteisö(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Käynnistetään taustatehtävä
        self.automaatio_looppi.start()

    def cog_unload(self):
        self.automaatio_looppi.cancel()

    @tasks.loop(minutes=60)
    async def automaatio_looppi(self):
        nyt = datetime.datetime.now()
        tunti = nyt.hour
        viikonpaiva = nyt.weekday() # 0=Ma, 4=Pe
        
        # Käydään läpi kaikki palvelimet, joilla botti on
        async for guild in self.bot.guilds:
            config = await self.bot.config_col.find_one({"guild_id": guild.id})
            if not config:
                continue

            # Valitaan kanava: ensisijaisesti ilmoituskanava, muuten ehdotuskanava
            channel_id = config.get("announcement_channel_id") or config.get("suggest_channel_id")
            if not channel_id:
                continue
            
            channel = self.bot.get_channel(int(channel_id))
            if not channel:
                continue

            # --- 1. PÄIVÄN KYSYMYS (Klo 12) ---
            if tunti == 12:
                kysymykset = [
                    "Kuuluuko ananas pizzaan?", "PC vai Konsoli?", "Mikä on paras peli?",
                    "Kissa vai koira?", "Mikä on unelmiesi matkakohde?", "Paras tapa rentoutua?",
                    "Mitä harrastusta suosittelisit muille?", "Oudoin ruokayhdistelmäsi?",
                    "Mikä on paras energiajuoma?", "Mikä peli on vienyt eniten tuntejasi?"
                ]
                valittu = random.choice(kysymykset)
                embed = discord.Embed(
                    title="❓ Päivän Kysymys!",
                    description=f"**{valittu}**",
                    color=0x2d55ff
                )
                embed.set_footer(text=f"{nyt.strftime('%d.%m.%Y')} • Klo 12.00")
                v = await channel.send(embed=embed)
                await v.add_reaction("✅")
                await v.add_reaction("❌")

            # --- 2. MAANANTAI-TSEMPPI (Klo 09) ---
            elif viikonpaiva == 0 and tunti == 9:
                embed = discord.Embed(
                    title="☕ Hyvää Maanantaita!",
                    description="Uusi viikko alkaa! Tsemppiä kaikille töihin, kouluun tai peleihin! 💪",
                    color=0x5865F2
                )
                await channel.send(embed=embed)

            # --- 3. PERJANTAI-FIILIS (Klo 16) ---
            elif viikonpaiva == 4 and tunti == 16:
                embed = discord.Embed(
                    title="🎉 Perjantai-fiilis!",
                    description="Viikonloppu häämöttää! Mitä aiotte pelata tänä viikonloppuna? 🎮",
                    color=0x1DB954
                )
                await channel.send(embed=embed)

    @app_commands.command(name="ehdota", description="💡 Jätä ehdotus palvelimelle")
    async def suggest(self, interaction: discord.Interaction, ehdotus: str):
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        
        if config and "suggest_channel_id" in config:
            channel = self.bot.get_channel(int(config["suggest_channel_id"]))
            
            embed = discord.Embed(
                title="💡 Uusi Ehdotus",
                description=ehdotus,
                color=0xffff00
            )
            embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
            embed.set_footer(text=f"Lähettäjä: {interaction.user.id}")
            
            # Lähetetään ehdotus ja lisätään reaktiot
            v = await channel.send(embed=embed)
            await v.add_reaction("👍")
            await v.add_reaction("👎")
            await v.add_reaction("🤔")
            
            await interaction.response.send_message("✅ Ehdotuksesi on lähetetty ehdotuskanavalle!", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Ehdotuskanavaa ei ole asetettu! Käytä `/aseta_ehdotuskanava`.", ephemeral=True)

    @app_commands.command(name="kysy_nyt", description="❓ Lähetä päivän kysymys heti")
    @app_commands.checks.has_permissions(administrator=True)
    async def kysy_nyt(self, interaction: discord.Interaction, kysymys: str):
        embed = discord.Embed(title="❓ Päivän Kysymys!", description=f"**{kysymys}**", color=0x2d55ff)
        embed.set_footer(text=f"{datetime.datetime.now().strftime('%d.%m.%Y %H.%M')}")
        
        await interaction.response.send_message("✅ Kysymys lähetetty!", ephemeral=True)
        v = await interaction.channel.send(embed=embed)
        await v.add_reaction("✅")
        await v.add_reaction("❌")

    @app_commands.command(name="kysely", description="📊 Luo nopea kysely")
    async def poll(self, interaction: discord.Interaction, kysymys: str):
        embed = discord.Embed(title="📊 Kysely", description=kysymys, color=0x2d55ff)
        embed.set_author(name=interaction.user.display_name)
        await interaction.response.send_message("✅ Kysely luotu!", ephemeral=True)
        v = await interaction.channel.send(embed=embed)
        await v.add_reaction("✅")
        await v.add_reaction("❌")

    @app_commands.command(name="tunnustus", description="🤫 Lähetä anonyymi tunnustus")
    async def confess(self, interaction: discord.Interaction, viesti: str):
