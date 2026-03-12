import discord
from discord import app_commands
from discord.ext import commands

class Lokit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # --- APUFUNKTIO LOKIKANAVAN HAKUUN ---
    async def get_log_channel(self, guild):
        """Hakee lokikanavan tietokannasta ja varmistaa sen olemassaolon."""
        if not guild: return None
        
        try:
            conf = await self.bot.config_col.find_one({"guild_id": guild.id})
            ch_id = conf.get("log_channel") if conf else None
            
            if not ch_id: return None
            
            channel = self.bot.get_channel(int(ch_id))
            # Jos botti ei löydä kanavaa (esim. poistettu), palautetaan None
            return channel
        except Exception as e:
            print(f"❌ Virhe lokikanavan haussa: {e}")
            return None

    # --- KUUNTELIJAT ---

    @commands.Cog.listener()
    async def on_message_delete(self, m):
        if m.author.bot or not m.guild: return
        
        ch = await self.get_log_channel(m.guild)
        if not ch: return

        embed = discord.Embed(
            title="🗑️ Viesti poistettu", 
            color=0xe74c3c, 
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="Lähettäjä", value=m.author.mention, inline=True)
        embed.add_field(name="Kanava", value=m.channel.mention, inline=True)
        
        # Varmistetaan, ettei tyhjä viesti tai liian pitkä viesti riko embediä
        content = m.content[:1020] if m.content else "*Ei tekstiä (liite tai upotus)*"
        embed.add_field(name="Sisältö", value=content, inline=False)
        
        embed.set_footer(text=f"Käyttäjä-ID: {m.author.id}")
        
        try:
            await ch.send(embed=embed)
        except discord.Forbidden:
            pass # Ei oikeuksia lähettää viestiä

    @commands.Cog.listener()
    async def on_message_edit(self, ennen, jälkeen):
        if ennen.author.bot or ennen.content == jälkeen.content: return
        
        ch = await self.get_log_channel(ennen.guild)
        if not ch: return

        embed = discord.Embed(
            title="📝 Viestiä muokattu", 
            color=0xf1c40f,
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="Lähettäjä", value=ennen.author.mention, inline=True)
        embed.add_field(name="Kanava", value=ennen.channel.mention, inline=True)
        
        # Rajataan pituus 1024 merkkiin (Discordin field-raja)
        ennen_text = (ennen.content[:1020] + "...") if len(ennen.content) > 1020 else (ennen.content or "Tyhjä")
        jalkeen_text = (jälkeen.content[:1020] + "...") if len(jälkeen.content) > 1020 else (jälkeen.content or "Tyhjä")
        
        embed.add_field(name="Ennen", value=ennen_text, inline=False)
        embed.add_field(name="Jälkeen", value=jalkeen_text, inline=False)
        
        # Linkki muokattuun viestiin helpottaa moderaattoreita
        embed.description = f"[Hyppää viestiin]({jälkeen.jump_url})"
        
        try:
            await ch.send(embed=embed)
        except discord.Forbidden:
            pass

    # --- KOMENNOT ---

    @app_commands.command(name="aseta_lokikanava", description="📍 Aseta kanava palvelimen lokeille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_log_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id},
            {"$set": {"log_channel": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Lokit ohjattu kanavalle: {kanava.mention}")

    @app_commands.command(name="lokit_tila", description="📈 Tarkista lokijärjestelmän tila")
    async def log_status(self, interaction: discord.Interaction):
        ch = await self.get_log_channel(interaction.guild)
        
        if ch:
            status = f"✅ Aktiivinen (Kanava: {ch.mention})"
            color = discord.Color.green()
        else:
            status = "⚠️ Ei määritetty (Käytä `/aseta_lokikanava`)"
            color = discord.Color.red()
            
        embed = discord.Embed(title="📈 Lokijärjestelmän tila", description=status, color=color)
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Lokit(bot))
