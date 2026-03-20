import discord
from discord.ext import commands
from discord import app_commands
from discord.ui import View, ChannelSelect, Button

class ConfigView(View):
    """Näkymä, joka sisältää asetuspaneelin komponentit."""
    def __init__(self, cog, guild_id, current_config):
        super().__init__(timeout=180)
        self.cog = cog
        self.guild_id = guild_id
        self.config = current_config

    @discord.ui.select(cls=ChannelSelect, placeholder="Valitse tervetulokanava...", channel_types=[discord.ChannelType.text])
    async def set_welcome(self, interaction: discord.Interaction, select: ChannelSelect):
        channel = select.values[0]
        await self.cog.update_config(self.guild_id, "welcome_channel", channel.id)
        await interaction.response.send_message(f"✅ Tervetulokanavaksi asetettu {channel.mention}", ephemeral=True)

    @discord.ui.select(cls=ChannelSelect, placeholder="Valitse lokikanava...", channel_types=[discord.ChannelType.text])
    async def set_logs(self, interaction: discord.Interaction, select: ChannelSelect):
        channel = select.values[0]
        await self.cog.update_config(self.guild_id, "log_channel", channel.id)
        await interaction.response.send_message(f"✅ Lokikanavaksi asetettu {channel.mention}", ephemeral=True)

    @discord.ui.button(label="🤖 Vaihda AI-tila", style=discord.ButtonStyle.primary)
    async def toggle_ai(self, interaction: discord.Interaction, button: Button):
        current_status = self.config.get("ai_enabled", True)
        new_status = not current_status
        await self.cog.update_config(self.guild_id, "ai_enabled", new_status)
        self.config["ai_enabled"] = new_status # Päivitetään paikallinen tila
        
        status_text = "päällä" if new_status else "pois päältä"
        await interaction.response.send_message(f"🤖 AI on nyt {status_text}.", ephemeral=True)

class AdminConfig(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Käytetään bottiin liitettyä tietokantaa
        self.config_col = bot.db["server_config"]

    async def get_config(self, guild_id):
        config = await self.config_col.find_one({"guild_id": guild_id})
        if not config:
            return {"guild_id": guild_id, "welcome_channel": None, "log_channel": None, "ai_enabled": True}
        return config

    async def update_config(self, guild_id, key, value):
        await self.config_col.update_one(
            {"guild_id": guild_id},
            {"$set": {key: value}},
            upsert=True
        )

    @app_commands.command(name="setup", description="Avaa TeräsBotin asetuspaneeli")
    @app_commands.default_permissions(administrator=True)
    async def setup(self, interaction: discord.Interaction):
        config = await self.get_config(interaction.guild_id)
        
        embed = discord.Embed(
            title="⚙️ TeräsBot Hallintapaneeli",
            description="Määritä palvelimen asetukset alla olevilla valikoilla.",
            color=discord.Color.from_rgb(46, 204, 113) # Tyylikäs vihreä
        )
        
        welcome = f"<#{config['welcome_channel']}>" if config['welcome_channel'] else "❌ Ei asetettu"
        logs = f"<#{config['log_channel']}>" if config['log_channel'] else "❌ Ei asetettu"
        ai = "✅ Käytössä" if config.get("ai_enabled", True) else "🚫 Poistettu käytöstä"

        embed.add_field(name="👋 Tervetuloviestit", value=welcome, inline=True)
        embed.add_field(name="📜 Audit-lokit", value=logs, inline=True)
        embed.add_field(name="🧠 AI-analyysi", value=ai, inline=True)
        embed.set_footer(text="Vain järjestelmänvalvojat näkevät tämän paneelin.")

        view = ConfigView(self, interaction.guild_id, config)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

async def setup(bot):
    await bot.add_cog(AdminConfig(bot))