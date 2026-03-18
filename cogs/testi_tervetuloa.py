import discord
from discord import app_commands
from discord.ext import commands

try:
    from cogs.welcome import DynamicRoleView
except ImportError:
    from welcome import DynamicRoleView

class TervetuloaTesti(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="testaa_tervetuloa", description="👋 Simuloi uuden jäsenen liittymistä")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        
        if not config or "tervetuloa_kanava" not in config:
            return await interaction.followup.send("❌ Tervetulokanavaa ei ole asetettu!")

        kanava = self.bot.get_channel(config["tervetuloa_kanava"])
        if not kanava:
            return await interaction.followup.send("❌ Kanavaa ei löytynyt.")

        kayttaja = interaction.user
        tervehdys = f"Tervehdys {kayttaja.mention}! Tervetuloa testin merkeissä."
        
        if self.bot.ai:
            try:
                # PAKOTETAAN mallin nimi puhtaaksi tässä
                malli_nimi = self.bot.ai_malli.split("/")[-1] 
                
                prompt = f"Keksi lyhyt ja energinen tervetuloviesti käyttäjälle {kayttaja.name}."
                res = self.bot.ai.models.generate_content(
                    model=malli_nimi, 
                    contents=prompt
                )
                tervehdys = res.text
            except Exception as e:
                print(f"Testi AI-virhe: {e}")
                # Jos AI epäonnistuu, käytetään oletustekstiä

        roles_data = config.get("tervetuloa_roolit", {})
        view = DynamicRoleView(roles_data) if roles_data else None

        embed = discord.Embed(title="👋 TESTI: Uusi jäsen saapui!", description=tervehdys, color=0x2ecc71)
        embed.set_thumbnail(url=kayttaja.display_avatar.url)
        
        await kanava.send(content=kayttaja.mention, embed=embed, view=view)
        await interaction.followup.send(f"✅ Testiviesti lähetetty kanavalle {kanava.mention}!")

async def setup(bot):
    await bot.add_cog(TervetuloaTesti(bot))
