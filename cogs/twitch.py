import discord
from discord import app_commands
from discord.ext import commands
import os
import sys
import aiohttp

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Luetaan asetukset Railwayn ympäristömuuttujista
        self.twitch_id = os.environ.get("TWITCH_ID")
        self.twitch_secret = os.environ.get("TWITCH_SECRET")
        self.app_url = os.environ.get("APP_URL")

    @app_commands.command(name="massatwitch", description="💜 Lisää roolin jäsenet reaaliaikaiseen seurantaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def mass_t(self, interaction: discord.Interaction, rooli: discord.Role):
        """Lisää kaikki tietyn roolin jäsenet Twitch-seurantaan ja tilaa Webhookit."""
        await interaction.response.defer(ephemeral=True)
        
        # 1. Haetaan pääsytoken Twitchiltä
        auth_url = f"https://id.twitch.tv/oauth2/token?client_id={self.twitch_id}&client_secret={self.twitch_secret}&grant_type=client_credentials"
        async with aiohttp.ClientSession() as session:
            async with session.post(auth_url) as resp:
                token_data = await resp.json()
                token = token_data.get("access_token")

            if not token:
                return await interaction.followup.send("❌ Virhe: Twitch-tokenin haku epäonnistui. Tarkista tunnukset!")

            headers = {
                "Client-ID": self.twitch_id,
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            }

            lisatyt = 0
            epäonnistuneet = []

            for member in rooli.members:
                # Puhdistetaan nimi: nickname ensin, poistetaan välilyönnit
                nimi = (member.nick or member.display_name).lower().replace(" ", "")
                
                # 2. Haetaan Twitch ID nimen perusteella
                async with session.get(f"https://api.twitch.tv/helix/users?login={nimi}", headers=headers) as r:
                    u_data = await r.json()
                    
                    if not u_data.get('data') or len(u_data['data']) == 0:
                        epäonnistuneet.append(member.display_name)
                        continue
                    
                    user_id = u_data['data'][0]['id']
                    twitch_oikea_nimi = u_data['data'][0]['login']

                # 3. Tallennetaan tietokantaan
                await self.bot.db.twitch_users.update_one(
                    {"guild_id": interaction.guild.id, "twitch_name": twitch_oikea_nimi},
                    {"$set": {"user_id": user_id, "type": "auto"}},
                    upsert=True
                )

                # 4. Tilataan reaaliaikainen EventSub-ilmoitus
                sub_data = {
                    "type": "stream.online",
                    "version": "1",
                    "condition": {"broadcaster_user_id": user_id},
                    "transport": {
                        "method": "webhook",
                        "callback": f"{self.app_url}/callback",
                        "secret": "terasbot_webhook_secret_2026"
                    }
                }
                await session.post("https://api.twitch.tv/helix/eventsub/subscriptions", headers=headers, json=sub_data)
                lisatyt += 1

        # Muodostetaan loppuraportti
        vastaus = f"✅ Lisätty **{lisatyt}** striimaajaa seurantaan."
        if epäonnistuneet:
            vastaus += f"\n\n❌ **Seuraavia ei löytynyt Twitchistä (nimi ei täsmää):**\n" + ", ".join(epäonnistuneet)
            vastaus += "\n\n💡 *Vinkki: Pyydä heitä vaihtamaan Discord-nimekseen Twitch-tunnus tai lisää heidät käsin `/twitch_lisaa`.*"

        await interaction.followup.send(vastaus)

    @app_commands.command(name="aseta_twitchkanava", description="💜 Aseta kanava live-ilmoituksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_t_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        """Asettaa kanavan, jonne Twitch-ilmoitukset lähetetään."""
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"twitch_channel_id": str(kanava.id)}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Twitch-ilmoitukset ohjattu kanavalle: {kanava.mention}")

    @app_commands.command(name="synkkaa", description="🔄 Synkronoi slash-komennot Discordiin")
    @app_commands.checks.has_permissions(administrator=True)
    async def synkkaa(self, interaction: discord.Interaction):
        """Pakottaa komentojen päivityksen Discordiin."""
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ {len(synced)} komentoa synkronoitu!")

    @app_commands.command(name="restart", description="🔌 Käynnistä botti uudelleen")
    @app_commands.checks.has_permissions(administrator=True)
    async def restart(self, interaction: discord.Interaction):
        """Käynnistää botin prosessin uudelleen."""
        await interaction.response.send_message("🔄 Käynnistetään uudelleen...")
        os.execv(sys.executable, ['python'] + sys.argv)

    @app_commands.command(name="ohje", description="📖 Näytä botin ohjeet")
    async def ohje(self, interaction: discord.Interaction):
        """Tulostaa selkeän ohjeen botin käyttöön."""
        embed = discord.Embed(title="🤖 TeräsBot Hallinta", color=0x2d55ff)
        embed.add_field(name="⚙️ Ylläpito", value="`/synkkaa`, `/restart`, `/aseta_twitchkanava`", inline=False)
        embed.add_field(name="💜 Twitch-automaatio", value="`/massatwitch`, `/twitch_lisaa`, `/twitch_lista`", inline=False)
        embed.set_footer(text="Käytä /komento nähdäksesi tarkemmat tiedot.")
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Admin(bot))
