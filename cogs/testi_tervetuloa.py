import discord
from discord import app_commands
from discord.ext import commands
import asyncio

# Tuodaan näkymä welcome-tiedostosta nappien näyttämiseksi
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
            return await interaction.followup.send("❌ Tervetulokanavaa ei ole asetettu! Käytä /aseta_tervetuloa_kanava.")

        kanava = self.bot.get_channel(config["tervetuloa_kanava"])
        if not kanava:
            return await interaction.followup.send("❌ Asetettua kanavaa ei löydy.")

        kayttaja = interaction.user
        tervehdys = f"Tervetuloa palvelimelle {kayttaja.mention}!"
        
        # Tekoälyviestin generointi vakaalla kirjastolla
        if hasattr(self.bot, 'ai') and self.bot.ai is not None:
            try:
                prompt = f"Keksi lyhyt, ystävällinen ja energinen tervetuloviesti käyttäjälle {kayttaja.name}."
                loop = asyncio.get_event_loop()
                response = await loop.run_in_executor(
                    None, 
                    lambda: self.bot.ai.generate_content(prompt)
                )
                tervehdys = response.text
            except Exception as e:
                print(f"⚠️ Testi-AI virhe: {e}")
                # Pidetään oletustervehdys jos AI epäonnistuu

        roles_data = config.get("tervetuloa_roolit", {})
        view = DynamicRoleView(roles_data) if roles_data else None

        embed = discord.Embed(
            title="👋 TESTI: Uusi jäsen saapui!", 
            description=tervehdys, 
            color=0x2ecc71
        )
        embed.set_thumbnail(url=kayttaja.display_avatar.url)
        
        await kanava.send(content=kayttaja.mention, embed=embed, view=view)
        await interaction.followup.send(f"✅ Testiviesti lähetetty kanavalle {kanava.mention}!")

async def setup(bot):
    await bot.add_cog(TervetuloaTesti(bot))
