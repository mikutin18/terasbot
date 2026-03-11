import discord
from discord import app_commands
from discord.ext import commands
import random
import asyncio

class Moderointi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # --- VIIHDEMODEROINTI ---

    @app_commands.command(name="wanted", description="🚨 Etsintäkuuluta käyttäjä!")
    async def wanted(self, interaction: discord.Interaction, kayttaja: discord.Member):
        palkkio = random.randint(1000, 100000)
        embed = discord.Embed(title="🚨 WANTED - ETSINTÄKUULUTETTU", color=0xe74c3c)
        embed.set_image(url=kayttaja.display_avatar.url)
        embed.add_field(name="Kohde", value=kayttaja.mention)
        embed.add_field(name="Palkkio", value=f"${palkkio}")
        embed.set_footer(text="Elävänä tai kuolleena")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="vankila", description="🔒 Heitä käyttäjä vankilaan")
    async def vankila(self, interaction: discord.Interaction, kayttaja: discord.Member):
        embed = discord.Embed(title="🔒 Kiven sisään!", description=f"{kayttaja.mention} on tuomittu elinkautiseen!", color=0x2c3e50)
        embed.set_image(url="https://i.imgur.com/83uI6C9.gif")
        await interaction.response.send_message(embed=embed)

    # --- HYÖTYMODEROINTI ---

    @app_commands.command(name="tyhjenna", description="🧹 Poista viestejä kanavalta")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def tyhjenna(self, interaction: discord.Interaction, maara: int):
        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=maara)
        await interaction.followup.send(f"🧹 Poistettu {len(deleted)} viestiä.", ephemeral=True)

    @app_commands.command(name="jaahy", description="⏳ Laita käyttäjä jäähylle (timeout)")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def timeout(self, interaction: discord.Interaction, kayttaja: discord.Member, minuutit: int):
        # asyncio.timedelta on virheellinen, käytetään datetime.timedelta
        import datetime
        await kayttaja.timeout(datetime.timedelta(minutes=minuutit))
        await interaction.response.send_message(f"⏳ {kayttaja.mention} on laitettu {minuutit} minuutin jäähylle.")

    @app_commands.command(name="banni", description="🚫 Porttikielto käyttäjälle")
    @app_commands.checks.has_permissions(ban_members=True)
    async def banni(self, interaction: discord.Interaction, kayttaja: discord.Member, syy: str = "Ei syytä"):
        await kayttaja.ban(reason=syy)
        await interaction.response.send_message(f"🚫 {kayttaja.name} on bannattu. Syy: {syy}")

    @app_commands.command(name="unban", description="🔓 Poista porttikielto")
    @app_commands.checks.has_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, kayttaja_id: str):
        user = await self.bot.fetch_user(kayttaja_id)
        await interaction.guild.unban(user)
        await interaction.response.send_message(f"🔓 Porttikielto poistettu käyttäjältä {user.name}.")

    # --- GLOBAALI BLACKLIST (BOTIN ESTO) ---

    @app_commands.command(name="estä_käyttäjä", description="🚫 Estä käyttäjää käyttämästä bottia (Blacklist)")
    @app_commands.describe(kayttaja="Käyttäjä joka estetään", syy="Syy estolle")
    @app_commands.checks.has_permissions(administrator=True)
    async def blacklist_add(self, interaction: discord.Interaction, kayttaja: discord.User, syy: str = "Ei määritetty"):
        if kayttaja.id == interaction.user.id:
            return await interaction.response.send_message("❌ Et voi estää itseäsi.", ephemeral=True)
        
        if not self.bot.db:
            return await interaction.response.send_message("❌ Tietokantayhteys ei ole aktiivinen.", ephemeral=True)

        await self.bot.db.blacklist.update_one(
            {"_id": kayttaja.id},
            {"$set": {
                "kayttaja_nimi": str(kayttaja),
                "syy": syy,
                "estetty_pvm": discord.utils.utcnow(),
                "estaja": interaction.user.display_name
            }},
            upsert=True
        )

        embed = discord.Embed(title="🚫 Käyttäjä estetty botista", color=0xff0000)
        embed.add_field(name="Kohde", value=f"{kayttaja.mention} (`{kayttaja.id}`)")
        embed.add_field(name="Syy", value=syy)
        embed.set_footer(text=f"Estäjä: {interaction.user.display_name}")

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="poista_esto", description="✅ Poista käyttäjän botti-esto")
    @app_commands.describe(kayttaja_id="Käyttäjän ID jonka esto poistetaan")
    @app_commands.checks.has_permissions(administrator=True)
    async def blacklist_remove(self, interaction: discord.Interaction, kayttaja_id: str):
        try:
            uid = int(kayttaja_id)
        except ValueError:
            return await interaction.response.send_message("❌ Anna kelvollinen ID-numero.", ephemeral=True)

        result = await self.bot.db.blacklist.delete_one({"_id": uid})

        if result.deleted_count > 0:
            await interaction.response.send_message(f"✅ Käyttäjän `{kayttaja_id}` esto on poistettu tietokannasta.")
        else:
            await interaction.response.send_message(f"⚠️ Käyttäjää ID:llä `{kayttaja_id}` ei löytynyt estolistalta.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Moderointi(bot))
