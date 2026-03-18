import discord
from discord import app_commands
from discord.ext import commands

# TÄMÄ ON TÄRKEÄ KORJAUS: viitataan welcome-tiedostoon
try:
    from cogs.welcome import DynamicRoleView
except ImportError:
    # Varmistus jos tiedostonimi onkin eri
    from welcome import DynamicRoleView

class TervetuloaTesti(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="testaa_tervetuloa", description="👋 Simuloi uuden jäsenen liittymistä")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa(self, interaction: discord.Interaction):
        # Ephemeral=True tarkoittaa että vain sinä näet tämän viestin aluksi
        await interaction.response.defer(ephemeral=True)
        
        # Haetaan asetukset tietokannasta
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        
        if not config or "tervetuloa_kanava" not in config:
            return await interaction.followup.send(
                "❌ Tervetulokanavaa ei ole asetettu! Käytä ensin `/aseta_tervetuloa_kanava`."
            )

        kanava = self.bot.get_channel(config["tervetuloa_kanava"])
        if not kanava:
            return await interaction.followup.send("❌ Asetettua kanavaa ei löytynyt tästä serveristä.")

        # Käytetään interaction.useria simuloimaan uutta jäsentä
        kayttaja = interaction.user
        tervehdys = f"Tervehdys {kayttaja.mention}! Tervetuloa testin merkeissä."
        
        if hasattr(self.bot, 'ai') and self.bot.ai:
            try:
                prompt = f"Keksi lyhyt ja energinen tervetuloviesti käyttäjälle {kayttaja.name}. Kerro että roolit voi valita alta."
                res = self.bot.ai.models.generate_content(model=self.bot.ai_malli, contents=prompt)
                tervehdys = res.text
            except Exception as e:
                print(f"Testi AI-virhe: {e}")

        roles_data = config.get("tervetuloa_roolit", {})
        view = DynamicRoleView(roles_data) if roles_data else None

        embed = discord.Embed(
            title="👋 TESTI: Uusi jäsen saapui!", 
            description=tervehdys, 
            color=0x2ecc71
        )
        embed.set_thumbnail(url=kayttaja.display_avatar.url)
        embed.set_footer(text="Tämä on automaattinen testi.")
        
        # Lähetetään varsinainen tervetuloviesti määritetylle kanavalle
        await kanava.send(content=kayttaja.mention, embed=embed, view=view)
        await interaction.followup.send(f"✅ Testiviesti lähetetty kanavalle {kanava.mention}!")

async def setup(bot):
    await bot.add_cog(TervetuloaTesti(bot))
