import discord
from discord.ext import commands
import datetime
import logging

logger = logging.getLogger('terasbot')

class Twitch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Tallennetaan viestit muodossa: {user_id: [lista_viesteistä]} 
        # (Jotta toimii jos striimaaja on usealla eri palvelimella)
        self.live_notifications = {}

    async def send_live_notification(self, data):
        """Kutsutaan main.py webhookista: Lähettää ilmoituksen kaikille asetelluille kanaville."""
        user_id = data.get("broadcaster_user_id")
        user_name = data.get("broadcaster_user_name")
        user_login = data.get("broadcaster_user_login")
        game_name = data.get("game_name", "Ei peliä")
        title = data.get("title", "Ei otsikkoa")
        
        if user_id not in self.live_notifications:
            self.live_notifications[user_id] = []

        # Käydään läpi kaikki palvelimet joissa botti on
        for guild in self.bot.guilds:
            config = await self.bot.config_col.find_one({"guild_id": guild.id})
            
            if config and "announcement_channel_id" in config:
                channel = guild.get_channel(int(config["announcement_channel_id"]))
                if channel:
                    # Luodaan Embed
                    embed = discord.Embed(
                        title=f"🔴 {user_name} on NYT LIVENÄ!",
                        url=f"https://twitch.tv/{user_login}",
                        description=f"**{title}**\n\nPelataan: `{game_name}`",
                        color=0x9146FF,
                        timestamp=discord.utils.utcnow()
                    )
                    
                    # Dynaaminen thumbnail Twitch-screenshotista
                    img_url = f"https://static-cdn.jtvnw.net/previews-ttv/live_user_{user_login}-1280x720.jpg?v={int(datetime.datetime.now().timestamp())}"
                    embed.set_image(url=img_url)
                    embed.set_footer(text="TeräsBot Twitch-vahti", icon_url=self.bot.user.display_avatar.url)

                    view = discord.ui.View()
                    view.add_item(discord.ui.Button(label="Liity striimiin", url=f"https://twitch.tv/{user_login}", emoji="🎮"))

                    try:
                        msg = await channel.send(embed=embed, view=view)
                        self.live_notifications[user_id].append(msg)
                        logger.info(f"✅ Ilmoitus lähetetty: {user_name} ({guild.name})")
                    except Exception as e:
                        logger.error(f"❌ Virhe ilmoituksen lähetyksessä ({guild.name}): {e}")

    async def remove_offline_notification(self, user_id):
        """Poistaa kaikki kyseisen striimaajan ilmoitusviestit kaikilta kanavilta."""
        if user_id in self.live_notifications:
            messages = self.live_notifications.pop(user_id)
            for msg in messages:
                try:
                    await msg.delete()
                    logger.info(f"🗑️ Poistettu vanha striimi-ilmoitus (ID: {user_id})")
                except discord.NotFound:
                    pass # Viesti poistettu jo
                except Exception as e:
                    logger.error(f"❌ Virhe viestin poistossa: {e}")

async def setup(bot):
    await bot.add_cog(Twitch(bot))
