# -*- coding: utf-8 -*-
import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiohttp

class IlmaisetPelit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.check_games_loop.start()

    def cog_unload(self):
        self.check_games_loop.stop()

    @app_commands.command(name="ilmaiset_pelit_kanava", description="Aseta kanava, jonne ilmoitetaan ilmaiset PC-pelit (Steam, Epic, Ubisoft, EA).")
    @app_commands.default_permissions(administrator=True)
    async def set_free_games_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        if not interaction.guild: return
        
        await self.bot.config_col.update_one(
            {"guild_id": str(interaction.guild.id)},
            {"$set": {"free_games_channel": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Ilmaiset pelit ilmoitetaan jatkossa kanavalle: {kanava.mention}", ephemeral=True)

    @tasks.loop(hours=2) # Tarkistetaan automaattisesti kahden tunnin välein
    async def check_games_loop(self):
        await self.bot.wait_until_ready()
        
        # Haetaan pelit nyt neljältä alustalta: Epic Games, Steam, Ubisoft ja EA (Origin)
        url = "https://www.gamerpower.com/api/filter?platform=epic-games-store.steam.ubisoft.origin&type=game"
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                if resp.status != 200:
                    return
                games = await resp.json()
                
                if not isinstance(games, list):
                    return

                # Käydään läpi kaikki palvelimet tietokannassa, joille on asetettu ilmaiskanava
                async for config in self.bot.config_col.find({"free_games_channel": {"$exists": True}}):
                    guild_id = config.get("guild_id")
                    channel_id = config.get("free_games_channel")
                    announced_games = config.get("announced_free_games", [])
                    
                    guild = self.bot.get_guild(int(guild_id))
                    if not guild: continue
                        
                    channel = guild.get_channel(int(channel_id))
                    if not channel: continue

                    new_announced = list(announced_games)
                    new_games_found = False

                    # API palauttaa pelit usein uusimmasta vanhimpaan, käännetään jotta vanhimmat ilmoitetaan ensin
                    for game in reversed(games):
                        game_id = str(game.get("id"))
                        
                        # Jos peli on jo kertaalleen ilmoitettu tälle palvelimelle, hypätään yli
                        if game_id in announced_games:
                            continue 
                            
                        # Varmistetaan, että tarjous on yhä voimassa
                        if game.get("status") != "Active":
                            continue

                        title = game.get("title", "Tuntematon peli")
                        description = game.get("description", "Ei kuvausta.")
                        giveaway_url = game.get("open_giveaway_url", game.get("gamerpower_url"))
                        thumbnail = game.get("thumbnail")
                        
                        # Muokataan alustojen nimet nätimmäksi (esim. Origin -> EA App)
                        raw_platforms = game.get("platforms", "PC")
                        platforms = raw_platforms.replace("Origin", "EA App / Origin").replace("Epic Games Store", "Epic Games")
                        
                        worth = game.get("worth", "Tuntematon arvo")
                        end_date = game.get("end_date", "Ei tiedossa")
                        
                        # Luodaan tyylikäs ilmoitus
                        embed = discord.Embed(
                            title=f"🆓 ILMAINEN PELI: {title}",
                            url=giveaway_url,
                            description=description,
                            color=0x2b2d31 # Tumma Discord-teemaan sopiva väri
                        )
                        embed.add_field(name="🎮 Alusta", value=platforms, inline=True)
                        embed.add_field(name="💰 Normaali hinta", value=f"~~{worth}~~ **(NYT ILMAINEN)**", inline=True)
                        
                        if end_date and end_date != "N/A":
                            embed.add_field(name="⏳ Tarjous päättyy", value=end_date, inline=False)
                            
                        if thumbnail:
                            embed.set_image(url=thumbnail)
                            
                        embed.set_footer(text="TerasBot | Pelitarjoukset")

                        try:
                            # Lähetetään ilmoitus ja lisätään peli "jo ilmoitettujen" listaan
                            await channel.send(embed=embed)
                            new_announced.append(game_id)
                            new_games_found = True
                        except discord.HTTPException:
                            pass

                    # Tallennetaan uudet ilmoitetut pelit tietokantaan, jottei samoja lähetetä uudestaan
                    if new_games_found:
                        # Pidetään lista pienenä (vain 50 viimeisintä muistetaan), ettei tietokanta täyty
                        if len(new_announced) > 50:
                            new_announced = new_announced[-50:]
                            
                        await self.bot.config_col.update_one(
                            {"guild_id": str(guild_id)},
                            {"$set": {"announced_free_games": new_announced}}
                        )

async def setup(bot):
    await bot.add_cog(IlmaisetPelit(bot))