import discord
from discord import app_commands
from discord.ext import commands

# Tuodaan näkymä samalla tavalla kuin varsinaisessa koodissa, 
# jotta napit toimivat testissä.
from cogs.tervetuloa import DynamicRoleView # type: ignore

class TervetuloaTesti(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="testaa_tervetuloa", description="👋 Simuloi uuden jäsenen liittymistä")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        # Haetaan asetukset tietokannasta
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id}) # type: ignore
        
        if not config or "tervetuloa_kanava" not in config:
            return await interaction.followup.send(
                "❌ Tervetulokanavaa ei ole asetettu! Käytä ensin `/aseta_tervetuloa_kanava`."
            )

        kanava = self.bot.get_channel(config["tervetuloa_kanava"])
        if not kanava:
            return await interaction.followup.send("❌ Asetettua kanavaa ei löytynyt.")

        # AI-tervehdys (simuloidaan member-objektia interaction.userilla)
        kayttaja = interaction.user
        tervehdys = f"Tervetuloa palvelimelle, {kayttaja.mention}! (Testiviesti)"
        
        if hasattr(self.bot, 'ai') and self.bot.ai:
            try:
                prompt = f"Keksi lyhyt ja energinen tervetuloviesti käyttäjälle {kayttaja.name}. Kerro että roolit voi valita alta."
                res = self.bot.ai.models.generate_content(model=self.bot.ai_malli, contents=prompt)
                tervehdys = res.text
            except:
                pass

        roles_data = config.get("tervetuloa_roolit", {})
        view = DynamicRoleView(roles_data) if roles_data else None

        embed = discord.Embed(
            title="👋 Testi: Uusi jäsen saapui!", 
            description=tervehdys, 
            color=0x2ecc71
        )
        embed.set_thumbnail(url=kayttaja.display_avatar.url)
        embed.set_footer(text="Tämä on automaattinen testi.")
        
        # Lähetetään testi oikealle kanavalle
        await kanava.send(content=kayttaja.mention, embed=embed, view=view)
        await interaction.followup.send(f"✅ Testiviesti lähetetty kanavalle {kanava.mention}!")

async def setup(bot):
    await bot.add_cog(TervetuloaTesti(bot))