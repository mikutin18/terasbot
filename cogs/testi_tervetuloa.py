import discord
from discord import app_commands
from discord.ext import commands
import asyncio
import os
import aiohttp

# Tuodaan näkymä tervetuloa-tiedostosta nappien näyttämiseksi
try:
    from cogs.tervetuloa import DynamicRoleView
except ImportError:
    DynamicRoleView = None 

class TervetuloaTesti(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.groq_key = os.getenv("GROQ_API_KEY")

    async def hae_testi_tervehdys(self, nimi):
        """Hakee Groqilta testi-tervehdyksen."""
        if not self.groq_key:
            return f"Tervetuloa testiin {nimi}! ✨"

        prompt = f"Kirjoita yksi erittäin lyhyt, ystävällinen ja energinen tervetuloviesti Discord-käyttäjälle {nimi}. Käytä emojeita!"
        headers = {
            "Authorization": f"Bearer {self.groq_key.strip()}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": "llama-3.1-8b-instant",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.8
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data['choices'][0]['message']['content'].strip()
        except Exception as e:
            print(f"⚠️ Testi-AI virhe: {e}")
        
        return f"Tervetuloa palvelimelle {nimi}! Mukavaa että liityit joukkoomme. 😊"

    @app_commands.command(name="testaa_tervetuloa", description="👋 Simuloi uuden jäsenen liittymistä")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        # Haetaan konfiguraatio tietokannasta (huom: guild_id str-muodossa)
        config = await self.bot.config_col.find_one({"guild_id": str(interaction.guild.id)})
        
        if not config or "tervetuloa_kanava" not in config:
            return await interaction.followup.send("❌ Tervetulokanavaa ei ole asetettu! Käytä `/aseta_tervetuloa_kanava`.")

        kanava_id = int(config["tervetuloa_kanava"])
        kanava = self.bot.get_channel(kanava_id)
        
        if not kanava:
            return await interaction.followup.send("❌ Asetettua kanavaa ei löydy. Tarkista kanavan oikeudet!")

        # Simuloidaan käyttäjää testaajan tiedoilla
        kayttaja = interaction.user
        tervehdys = await self.hae_testi_tervehdys(kayttaja.display_name)

        # Roolien ja näkymän valmistelu
        roles_data = config.get("tervetuloa_roolit", {})
        view = None
        if DynamicRoleView and roles_data:
            # Luodaan uusi näkymä tallennetuilla rooleilla
            view = DynamicRoleView(roles_data)

        # Rakennetaan embed
        embed = discord.Embed(
            title="👋 TESTI: Uusi jäsen saapui!", 
            description=tervehdys, 
            color=discord.Color.green(),
            timestamp=discord.utils.utcnow()
        )
        embed.set_thumbnail(url=kayttaja.display_avatar.url)
        embed.set_footer(text=f"Testaaja: {interaction.user.name}", icon_url=interaction.user.display_avatar.url)
        
        try:
            await kanava.send(content=kayttaja.mention, embed=embed, view=view)
            await interaction.followup.send(f"✅ Testiviesti lähetetty kanavalle {kanava.mention}!")
        except discord.Forbidden:
            await interaction.followup.send("❌ Minulla ei ole oikeuksia lähettää viestejä kyseiselle kanavalle tai lisätä nappeja.")

async def setup(bot):
    await bot.add_cog(TervetuloaTesti(bot))
