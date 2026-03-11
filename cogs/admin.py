import discord
from discord import app_commands
from discord.ext import commands
import sys
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # ⚠️ VAIHDA TÄHÄN OMA DISCORD ID (Esim. 123456789012345678)
        self.owner_id = 398595888953557002

    def is_owner(self, interaction: discord.Interaction):
        return interaction.user.id == self.owner_id

    # --- JÄRJESTELMÄ ---
    @app_commands.command(name="ping", description="🏓 Tarkista botin viive")
    async def ping(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"🏓 Pong! Viive: {round(self.bot.latency * 1000)}ms", ephemeral=True)

    @app_commands.command(name="reboot", description="🔌 Käynnistä botti uudelleen")
    async def reboot(self, interaction: discord.Interaction):
        if not self.is_owner(interaction):
            return await interaction.response.send_message("❌ Vain kehittäjä voi tehdä tämän.", ephemeral=True)
        await interaction.response.send_message("🚀 TeräsBot käynnistyy uudelleen...", ephemeral=True)
        os.execv(sys.executable, ['python'] + sys.argv)

    @app_commands.command(name="testaa_virhe", description="⚠️ Testaa virhelokin toiminta")
    async def test_error(self, interaction: discord.Interaction):
        if not self.is_owner(interaction):
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        await interaction.response.send_message("Generoidaan testi-virhe lokia varten...", ephemeral=True)
        # Tahallinen nollalla jako virhelokin testaamiseen
        tulos = 1 / 0

    @app_commands.command(name="statsit", description="📊 Botin tekniset tiedot")
    async def statsit(self, interaction: discord.Interaction):
        if not self.is_owner(interaction):
            return await interaction.response.send_message("❌ Ei oikeuksia.", ephemeral=True)
        p = len(self.bot.guilds)
        k = sum(g.member_count for g in self.bot.guilds)
        await interaction.response.send_message(f"📊 **TeräsBot Stats:**\nPalvelimia: {p}\nKäyttäjiä: {k}", ephemeral=True)

    # --- HALLINTA ---
    @app_commands.command(name="reload", description="🔄 Päivitä moduuli ilman restarttia")
    async def reload(self, interaction: discord.Interaction, moduuli: str):
        if not self.is_owner(interaction): return
        try:
            await self.bot.reload_extension(f"cogs.{moduuli}")
            await interaction.response.send_message(f"✅ Moduuli `cogs.{moduuli}` päivitetty!", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"❌ Virhe: {e}", ephemeral=True)

    @app_commands.command(name="palvelimet", description="📜 Listaa kaikki palvelimet")
    async def servers(self, interaction: discord.Interaction):
        if not self.is_owner(interaction): return
        guilds = "\n".join([f"• {g.name} (`{g.id}`) | {g.member_count} jäsentä" for g in self.bot.guilds])
        embed = discord.Embed(title="Botin palvelimet", description=guilds[:2000] if guilds else "Ei palvelimia.", color=0x3498db)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # --- BLACKLIST ---
    @app_commands.command(name="estä_kayttaja", description="🚫 Estä käyttäjää käyttämästä bottia")
    async def blacklist_add(self, interaction: discord.Interaction, kayttaja: discord.User, syy: str = "Ei määritelty"):
        if not self.is_owner(interaction): return
        await self.bot.db.blacklist.update_one(
            {"_id": kayttaja.id}, 
            {"$set": {"nimi": str(kayttaja), "syy": syy}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ {kayttaja.mention} on nyt estolistalla.", ephemeral=True)

    @app_commands.command(name="poista_esto", description="🔓 Poista käyttäjän esto")
    async def blacklist_remove(self, interaction: discord.Interaction, kayttaja_id: str):
        if not self.is_owner(interaction): return
        try:
            result = await self.bot.db.blacklist.delete_one({"_id": int(kayttaja_id)})
            if result.deleted_count > 0:
                await interaction.response.send_message(f"✅ Käyttäjä `{kayttaja_id}` poistettu estolistalta.", ephemeral=True)
            else:
                await interaction.response.send_message("❌ Käyttäjää ei löytynyt listalta.", ephemeral=True)
        except ValueError:
            await interaction.response.send_message("❌ Virheellinen ID.", ephemeral=True)

    @app_commands.command(name="kuulutus", description="📢 Viesti kaikille palvelimille")
    async def kuulutus(self, interaction: discord.Interaction, viesti: str):
        if not self.is_owner(interaction): return
        await interaction.response.send_message("Lähetetään kuulutusta...", ephemeral=True)
        onnistui = 0
        for g in self.bot.guilds:
            c = g.system_channel or next((x for x in g.text_channels if x.permissions_for(g.me).send_messages), None)
            if c: 
                try: 
                    await c.send(f"📢 **TIEDOTE:**\n{viesti}")
                    onnistui += 1
                except: continue
        await interaction.followup.send(f"✅ Viesti lähetetty {onnistui} palvelimelle.")

async def setup(bot):
    await bot.add_cog(Admin(bot))
