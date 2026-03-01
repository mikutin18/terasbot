import discord
from discord.ext import commands
from discord import app_commands
import os

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def get_twitch_cog(self):
        """Hakee Twitch-moduulin integraatiota varten."""
        return self.bot.get_cog("Twitch")

    # --- OHJEKIRJA (Täsmää kuvaasi: Näyttökuva 2026-02-28 190447.jpg) ---
    @app_commands.command(name="ohje", description="📖 Näytä botin kaikki käyttöohjeet ja komennot")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot - Virallinen Ohjekirja",
            description="Tässä on kattava listaus kaikista komennoista. Kaikki komennot alkavat `/`.",
            color=0x2d55ff
        )
        embed.add_field(name="🛡️ Moderointi & Tila", value="`/tyhjenna` [määrä] • `/jaahy` [jäsen] • `/potki` • `/tila` 📊", inline=False)
        embed.add_field(name="🎥 Striimi-ilmoitukset (Twitch & Kick)", value="`/twitch_lisaa` [nimi] • `/kick_lisaa` [nimi] • `/rooli_seurantaan` • `/poista` • `/nollaa`", inline=False)
        embed.add_field(name="⚙️ Admin-asetukset", value="`/aseta_tervetuloa` • `/aseta_jasenrooli` • `/aseta_striimaajarooli` • `/massaroolitus` ⚡", inline=False)
        embed.add_field(name="🛠️ Yhteisö & Viihde", value="`/kysely` • `/vankila` • `/tikettipaneeli` • `/roolilista` ✅", inline=False)
        embed.set_footer(text="TeräsBot • Pysyy pystyssä koodilla ja kofeiinilla ⚡")
        await interaction.response.send_message(embed=embed)

    # --- UUSI: ROOLILISTA ---
    @app_commands.command(name="roolilista", description="Näytä listaus tietyn roolin jäsenistä")
    async def roolilista(self, interaction: discord.Interaction, rooli: discord.Role):
        """Listaa kaikki käyttäjät, joilla on tietty rooli."""
        jasenet = [m.display_name for m in rooli.members if not m.bot]
        
        if not jasenet:
            return await interaction.response.send_message(f"⚠️ Roolissa **{rooli.name}** ei ole ihmisjäseniä.", ephemeral=True)
        
        lista_str = "\n".join(jasenet[:20]) # Näytetään max 20 ekaa
        if len(jasenet) > 20:
            lista_str += f"\n*...ja {len(jasenet) - 20} muuta.*"
            
        embed = discord.Embed(
            title=f"👥 Jäsenet roolissa: {rooli.name}",
            description=f"Yhteensä: **{len(jasenet)}** käyttäjää\n\n{lista_str}",
            color=rooli.color
        )
        await interaction.response.send_message(embed=embed)

    # --- VIIHDE & TYÖKALUT ---
    @app_commands.command(name="vankila", description="Heitä käyttäjä hetkeksi 'tyrmään'")
    async def vankila(self, interaction: discord.Interaction, kayttaja: discord.Member):
        await interaction.response.send_message(f"🚨 **{kayttaja.display_name}** on heitetty vankilaan! ⛓️ Syy: Liian kova meno.")

    @app_commands.command(name="kysely", description="Luo tyylikäs äänestys")
    async def kysely(self, interaction: discord.Interaction, kysymys: str):
        embed = discord.Embed(title="📊 Äänestys", description=kysymys, color=discord.Color.gold())
        embed.set_footer(text=f"Kyselyn aloitti: {interaction.user.display_name}")
        msg = await interaction.channel.send(embed=embed)
        await msg.add_reaction("✅")
        await msg.add_reaction("❌")
        await interaction.response.send_message("Kysely julkaistu!", ephemeral=True)

    # --- ASETUKSET & ADMIN ---
    @app_commands.command(name="aseta_jasenrooli", description="Valitse rooli Jäsen-napille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasenrooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"member_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Jäsen-rooli asetettu: **{rooli.name}**")

    @app_commands.command(name="aseta_striimaajarooli", description="Valitse rooli Striimaaja-napille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_striimaajarooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"streamer_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Striimaaja-rooli asetettu: **{rooli.name}**")

    @app_commands.command(name="massaroolitus", description="Lisää rooli kaikille jäsenille")
    @app_commands.checks.has_permissions(administrator=True)
    async def massaroolitus(self, interaction: discord.Interaction, rooli: discord.Role):
        await interaction.response.defer(ephemeral=True)
        lisatty = 0
        for member in interaction.guild.members:
            if not member.bot and rooli not in member.roles:
                try:
                    await member.add_roles(rooli)
                    lisatty += 1
                except: continue
        await interaction.followup.send(f"⚡ Roolitettu **{lisatty}** jäsentä!")

    @app_commands.command(name="tila", description="📊 Tarkista botin tekninen kunto")
    async def tila(self, interaction: discord.Interaction):
        latency = round(self.bot.latency * 1000)
        t_m = await self.bot.twitch_col.count_documents({"guild_id": interaction.guild.id})
        embed = discord.Embed(title="📊 Botin tila", color=0x00ff00)
        embed.add_field(name="Viive (Ping)", value=f"`{latency}ms`", inline=True)
        embed.add_field(name="Seurannat", value=f"Twitch/Kick: `{t_m}`", inline=True)
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Admin(bot))
