import discord
from discord.ext import commands
import datetime

class Twitch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Sanakirja, joka pitää kirjaa aktiivisista ilmoitusviesteistä: {user_id: viesti_objekti}
        self.live_notifications = {}

    async def send_live_notification(self, data):
        """Kutsutaan main.py:n webhookista, kun striimi alkaa."""
        user_id = data.get("broadcaster_user_id")
        user_name = data.get("broadcaster_user_name")
        user_login = data.get("broadcaster_user_login")
        
        # Haetaan palvelimen asetukset tietokannasta
        # Huom: Oletetaan, että käytämme ensimmäistä palvelinta, jossa botti on, 
        # tai voit laajentaa tätä etsimään kaikki palvelimet, joissa käyttäjä on seurannassa.
        async for guild in self.bot.fetch_guilds():
            config = await self.bot.config_col.find_one({"guild_id": guild.id})
            if not config or "announcement_channel_id" not in config:
                continue

            kanava = self.bot.get_channel(int(config["announcement_channel_id"]))
            if not kanava:
                continue

            # Luodaan tyylikäs Embed
            embed = discord.Embed(
                title=f"🔴 {user_name} on NYT LIVENÄ!",
                url=f"https://twitch.tv/{user_login}",
                description=f"🔥 Menkääpäs katsomaan ja ottamaan paikka haltuun!",
                color=0x9146FF, # Twitchin violetti
                timestamp=discord.utils.utcnow()
            )
            
            # Lisätään esikatselukuva (screenshot striimistä)
            img_url = f"https://static-cdn.jtvnw.net/previews-ttv/live_user_{user_login}-1280x720.jpg?t={int(datetime.datetime.now().timestamp())}"
            embed.set_image(url=img_url)
            embed.set_footer(text="TeräsBot • Twitch-ilmoitukset", icon_url=self.bot.user.display_avatar.url)

            # Lisätään nappi
            view = discord.ui.View()
            view.add_item(discord.ui.Button(label="Katso striimiä", url=f"https://twitch.tv/{user_login}", emoji="🎮"))

            # Lähetetään ilmoitus ja tallennetaan se muistiin poistoa varten
            try:
                msg = await kanava.send(embed=embed, view=view)
                self.live_notifications[user_id] = msg
            except Exception as e:
                print(f"Virhe ilmoitusviestin lähetyksessä: {e}")

    async def remove_offline_notification(self, user_id):
        """Kutsutaan main.py:n webhookista, kun striimi päättyy."""
        if user_id in self.live_notifications:
            msg = self.live_notifications.pop(user_id)
            try:
                await msg.delete()
                print(f"✅ Poistettu striimi-ilmoitus käyttäjältä {user_id}")
            except discord.NotFound:
                pass # Viesti on jo poistettu manuaalisesti
            except Exception as e:
                print(f"Virhe ilmoitusviestin poistamisessa: {e}")

async def setup(bot):
    await bot.add_cog(Twitch(bot))
