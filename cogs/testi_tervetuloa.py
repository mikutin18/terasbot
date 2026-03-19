import discord
from discord import app_commands
from discord.ext import commands
import asyncio

# Tuodaan näkymä welcome-tiedostosta nappien näyttämiseksi
try:
    from cogs.welcome import DynamicRoleView
except ImportError:
    try:
        from welcome import DynamicRoleView
    except ImportError:
        DynamicRoleView = None # Varajärjestelmä, jos viewiä ei löydy ollenkaan

class TervetuloaTesti(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="testaa_tervetuloa", description="👋 Simuloi uuden jäsenen liittymistä")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        # Haetaan konfiguraatio tietokannasta
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        
        if not config or "tervetuloa_kanava" not in config:
            return await interaction.followup.send("❌ Tervetulokanavaa ei ole asetettu! Käytä `/aseta_tervetuloa_kanava`.")

        kanava = self.bot.get_channel(config["tervetuloa_kanava"])
        if not kanava:
            return await interaction.followup.send("❌ Asetettua kanavaa ei löydy palvelimelta.")

        kayttaja = interaction.user
        # Oletustervehdys siltä varalta, että AI epäonnistuu
        tervehdys = f"Tervetuloa palvelimelle {kayttaja.mention}! Mukavaa että liityit joukkoomme."
        
        # Tekoälyviestin generointi
        if hasattr(self.bot, 'ai') and self.bot.ai is not None:
            try:
                prompt = f"Kirjoita lyhyt (max 2 lausetta), ystävällinen ja energinen tervetuloviesti Discord-käyttäjälle {kayttaja.display_name}."
                loop = asyncio.get_event_loop()
                response = await loop.run_in_executor(
                    None, 
                    lambda: self.bot.ai.generate_content(prompt)
                )
                
                if response and response.text:
                    # Varmistetaan, ettei teksti ole liian pitkä embediin
                    tervehdys = response.text[:2000]
            except Exception as e:
                print(f"⚠️ Testi-AI virhe: {e}")

        # Roolien ja näkymän valmistelu
        roles_data = config.get("tervetuloa_roolit", {})
        view = None
        if DynamicRoleView and roles_data:
            view = DynamicRoleView(roles_data)

        # Rakennetaan embed
        embed = discord.Embed(
            title="👋 TESTI: Uusi jäsen saapui!", 
            description=tervehdys, 
            color=discord.Color.green()
        )
        embed.set_thumbnail(url=kayttaja.display_avatar.url)
        embed.set_footer(text=f"Testaaja: {interaction.user.name}", icon_url=interaction.user.display_avatar.url)
        
        try:
            await kanava.send(content=kayttaja.mention, embed=embed, view=view)
            await interaction.followup.send(f"✅ Testiviesti lähetetty kanavalle {kanava.mention}!")
        except discord.Forbidden:
            await interaction.followup.send("❌ Minulla ei ole oikeuksia lähettää viestejä kyseiselle kanavalle.")

async def setup(bot):
    await bot.add_cog(TervetuloaTesti(bot))
