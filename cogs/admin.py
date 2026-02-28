import discord
from discord.ext import commands
from discord import app_commands

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="tila", description="📊 Näytä botin tekninen tila ja tilastot")
    async def tila(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        # Lasketaan Twitch- ja Kick-kanavien määrät tietokannasta
        twitch_maara = await self.bot.twitch_col.count_documents({})
        kick_maara = await self.bot.kick_col.count_documents({})
        
        # Lasketaan palvelimet ja käyttäjät
        palvelimet = len(self.bot.guilds)
        kayttajat = sum(guild.member_count for guild in self.bot.guilds)

        embed = discord.Embed(
            title="📊 TeräsBot - Järjestelmän tila",
            color=discord.Color.green(),
            description="Tässä on kooste botin nykyisestä kuormituksesta."
        )
        
        embed.add_field(
            name="🎥 Striimi-seurannat",
            value=f"💜 **Twitch:** {twitch_maara} kanavaa\n💚 **Kick:** {kick_maara} kanavaa",
            inline=False
        )
        
        embed.add_field(
            name="🌐 Verkosto",
            value=f"🏠 **Palvelimet:** {palvelimet} kpl\n👥 **Käyttäjät:** {kayttajat} jäsentä",
            inline=False
        )
        
        ms = round(self.bot.latency * 1000)
        embed.add_field(
            name="⚡ Suorituskyky",
            value=f"Viive: `{ms}ms` (Ping)\nTila: `Yhteys kunnossa` ✅",
            inline=False
        )
        
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="ohje", description="📖 Näytä botin kaikki käyttöohjeet ja komennot")
    async def ohje(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot - Ohjekirja",
            description="Tässä on listaus botin komennoista!\nKaikki komennot aloitetaan vinoviivalla `/`.",
            color=discord.Color.blue()
        )
        
        embed.add_field(
            name="🛡️ Moderointi & Tila",
            value="`/tyhjenna` - Siivoa chat\n`/tila` - Botin tila 📊\n`/jaahy` - Laita käyttäjä jäähylle",
            inline=False
        )
        
        embed.add_field(
            name="⚙️ Asetukset (Admin)",
            value="`/aseta_tervetuloa`, `/aseta_jasenrooli`, `/aseta_striimaajarooli` tai `/testaa_tervetuloa`",
            inline=False
        )
        
        embed.add_field(
            name="🎥 Striimi-ilmoitukset",
            value="`/twitch_lisaa`, `/kick_lisaa`, `/twitch_lista`, `/kick_lista`, `/poista`, `/nollaa`",
            inline=False
        )
        
        embed.add_field(
            name="🛠️ Yhteisö & Työkalut",
            value="`/kysely`, `/vankila`, `/tikettipaneeli`",
            inline=False
        )
        
        embed.set_footer(text="TeräsBot • Voimanlähteenä kofeiini ja koodi ⚡")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="aseta_tervetuloa", description="Mihin tervetuloviestit lähetetään")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tervetuloa(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"welcome_channel_id": kanava.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}")

    @app_commands.command(name="aseta_jasenrooli", description="Rooli, jonka Jäsen-nappi antaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_jasenrooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"member_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Jäsen-rooli asetettu: **{rooli.name}**")

    @app_commands.command(name="aseta_striimaajarooli", description="Rooli, jonka Striimaaja-nappi antaa")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_striimaajarooli(self, interaction: discord.Interaction, rooli: discord.Role):
        await self.bot.config_col.update_one({"guild_id": interaction.guild.id}, {"$set": {"streamer_role_id": rooli.id}}, upsert=True)
        await interaction.response.send_message(f"✅ Striimaaja-rooli asetettu: **{rooli.name}**")

    @app_commands.command(name="twitch_lista", description="Näytä seuratut Twitch-kanavat")
    async def twitch_lista(self, interaction: discord.Interaction):
        docs = await self.bot.twitch_col.find({"guild_id": interaction.guild.id}).to_list(None)
        txt = "\n".join([f"• {d['nimi']}" for d in docs])
        await interaction.response.send_message(embed=discord.Embed(title="💜 Twitch-lista", description=txt if txt else "Tyhjä", color=0x9146FF))

    @app_commands.command(name="kick_lista", description="Näytä seuratut Kick-kanavat")
    async def kick_lista(self, interaction: discord.Interaction):
        docs = await self.bot.kick_col.find({"guild_id": interaction.guild.id}).to_list(None)
        txt = "\n".join([f"• {d['nimi']}" for d in docs])
        await interaction.response.send_message(embed=discord.Embed(title="💚 Kick-lista", description=txt if txt else "Tyhjä", color=0x53fc18))

    @app_commands.command(name="poista", description="Poista kanava seurannasta (Twitch/Kick)")
    @app_commands.checks.has_permissions(administrator=True)
    async def poista(self, interaction: discord.Interaction, nimi: str):
        nimi_lower = nimi.lower()
        await self.bot.twitch_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi_lower})
        await self.bot.kick_col.delete_one({"guild_id": interaction.guild.id, "nimi": nimi_lower})
        await interaction.response.send_message(f"🗑️ Poistettu: {nimi}")

    @app_commands.command(name="nollaa", description="Tyhjennä kaikki tämän palvelimen seuratut kanavat")
    @app_commands.checks.has_permissions(administrator=True)
    async def nollaa(self, interaction: discord.Interaction):
        await self.bot.twitch_col.delete_many({"guild_id": interaction.guild.id})
        await self.bot.kick_col.delete_many({"guild_id": interaction.guild.id})
        await interaction.response.send_message("⚠️ Kaikki kanavat nollattu tältä palvelimelta.")

    @app_commands.command(name="testaa_tervetuloa", description="Lähettää testiviestin asetetulle tervetulokanavalle")
    @app_commands.checks.has_permissions(administrator=True)
    async def testaa_tervetuloa(self, interaction: discord.Interaction):
        # Tämä "laukaisee" welcome.py:n on_member_join -tapahtuman koodilla
        self.bot.dispatch('member_join', interaction.user)
        await interaction.response.send_message("✅ Testiviesti laukaistu! Kurkkaa tervetulokanavalle.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Admin(bot))
