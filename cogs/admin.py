import discord
from discord import app_commands
from discord.ext import commands
import sys
import os
from typing import Literal

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Käytetään ensisijaisesti sovelluksen omistaja-tietoa, 
        # mutta pidetään ID-varalla, jos haluat kovakoodata sen
        self.owner_id = 398595888953557002

    async def cog_check(self, ctx: commands.Context):
        """Suojaa kaikki tämän Cogin perinteiset komennot."""
        return await self.bot.is_owner(ctx.author)

    def is_dev(self, interaction: discord.Interaction) -> bool:
        """Slash-komentojen oikeustarkistus."""
        return interaction.user.id == self.owner_id

    # --- KEHITYSPALVELIN & SYNKRONOINTI ---
    @app_commands.command(name="sync", description="🔄 Synkronoi komennot (Kehityspalvelin-optimoitu)")
    @app_commands.describe(scope="Kaikki (global) vai vain tämä palvelin (guild)")
    async def sync(self, interaction: discord.Interaction, scope: Literal["global", "guild"] = "guild"):
        if not self.is_dev(interaction):
            return await interaction.response.send_message("❌ Vain kehittäjä voi synkronoida.", ephemeral=True)
            
        await interaction.response.defer(ephemeral=True)
        
        try:
            if scope == "guild":
                # Kopioidaan globaalit komennot tälle palvelimelle ja synkronoidaan
                self.bot.tree.copy_global_to(guild=interaction.guild)
                synced = await self.bot.tree.sync(guild=interaction.guild)
                msg = f"✅ Synkronoitu `{len(synced)}` komentoa tälle palvelimelle. (Välitön)"
            else:
                # Globaali synkronointi (kaikki palvelimet)
                synced = await self.bot.tree.sync()
                msg = f"✅ Synkronoitu `{len(synced)}` komentoa globaalisti. (Viive 0-60min)"
            
            await interaction.followup.send(msg)
        except Exception as e:
            await interaction.followup.send(f"❌ Synkronointivirhe: {e}")

    # --- JÄRJESTELMÄ ---
    @app_commands.command(name="ping", description="🏓 Tarkista botin viive")
    async def ping(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"🏓 Pong! Viive: {round(self.bot.latency * 1000)}ms", ephemeral=True)

    @app_commands.command(name="reboot", description="🔌 Käynnistä botti uudelleen")
    async def reboot(self, interaction: discord.Interaction):
        if not self.is_dev(interaction): return
        await interaction.response.send_message("🚀 TeräsBot käynnistyy uudelleen...", ephemeral=True)
        # Suljetaan db-yhteys siististi jos main.py:ssä on close-metodi
        if hasattr(self.bot, 'close'):
            await self.bot.close()
        os.execv(sys.executable, ['python'] + sys.argv)

    @app_commands.command(name="testaa_virhe", description="⚠️ Testaa virhelokin toiminta")
    async def test_error(self, interaction: discord.Interaction):
        if not self.is_dev(interaction): return
        await interaction.response.send_message("Generoidaan testi-virhe...", ephemeral=True)
        tulos = 1 / 0

    @app_commands.command(name="statsit", description="📊 Botin tekniset tiedot")
    async def statsit(self, interaction: discord.Interaction):
        if not self.is_dev(interaction): return
        p = len(self.bot.guilds)
        k = sum(g.member_count for g in self.bot.guilds if g.member_count)
        await interaction.response.send_message(f"📊 **TeräsBot Stats:**\nPalvelimia: {p}\nKäyttäjiä: {k}", ephemeral=True)

    # --- HALLINTA ---
    @app_commands.command(name="reload", description="🔄 Päivitä moduuli ilman restarttia")
    @app_commands.describe(moduuli="Esim. musiikki (ei tarvitse cogs. etuliitettä)")
    async def reload(self, interaction: discord.Interaction, moduuli: str):
        if not self.is_dev(interaction): return
        await interaction.response.defer(ephemeral=True)
        try:
            m = moduuli if moduuli.startswith("cogs.") else f"cogs.{moduuli}"
            await self.bot.reload_extension(m)
            await interaction.followup.send(f"✅ Moduuli `{m}` päivitetty!")
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe: {e}")

    @app_commands.command(name="palvelimet", description="📜 Listaa kaikki palvelimet")
    async def servers(self, interaction: discord.Interaction):
        if not self.is_dev(interaction): return
        guilds = "\n".join([f"• {g.name} (`{g.id}`) | {g.member_count} jäsentä" for g in self.bot.guilds])
        embed = discord.Embed(title="Botin palvelimet", description=guilds[:3500] if guilds else "Ei palvelimia.", color=0x3498db)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # --- BLACKLIST (Tietokanta) ---
    @app_commands.command(name="estä_kayttaja", description="🚫 Estä käyttäjää käyttämästä bottia")
    async def blacklist_add(self, interaction: discord.Interaction, kayttaja: discord.User, syy: str = "Ei määritelty"):
        if not self.is_dev(interaction): return
        if not self.bot.db:
            return await interaction.response.send_message("❌ Tietokantayhteyttä ei löydy.", ephemeral=True)
            
        await self.bot.db.blacklist.update_one(
            {"_id": kayttaja.id}, 
            {"$set": {"nimi": str(kayttaja), "syy": syy}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ {kayttaja.mention} on nyt estolistalla.", ephemeral=True)

    @app_commands.command(name="poista_esto", description="🔓 Poista käyttäjän esto")
    async def blacklist_remove(self, interaction: discord.Interaction, kayttaja_id: str):
        if not self.is_dev(interaction): return
        try:
            result = await self.bot.db.blacklist.delete_one({"_id": int(kayttaja_id)})
            if result.deleted_count > 0:
                await interaction.response.send_message(f"✅ Käyttäjä `{kayttaja_id}` poistettu estolistalta.", ephemeral=True)
            else:
                await interaction.response.send_message("❌ Käyttäjää ei löytynyt listalta.", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: {e}", ephemeral=True)

    @app_commands.command(name="kuulutus", description="📢 Viesti kaikille palvelimille")
    async def kuulutus(self, interaction: discord.Interaction, viesti: str):
        if not self.is_dev(interaction): return
        await interaction.response.defer(ephemeral=True)
        onnistui = 0
        for g in self.bot.guilds:
            # Etsitään sopiva kanava lähetykseen
            c = g.system_channel or next((x for x in g.text_channels if x.permissions_for(g.me).send_messages), None)
            if c: 
                try: 
                    await c.send(f"📢 **TIEDOTE:**\n{viesti}")
                    onnistui += 1
                except: continue
        await interaction.followup.send(f"✅ Viesti lähetetty {onnistui} palvelimelle.")

async def setup(bot):
    await bot.add_cog(Admin(bot))
