import discord
from discord.ext import commands
import logging

logger = logging.getLogger('terasbot')

class WelcomeView(discord.ui.View):
    def __init__(self):
        # timeout=None on tärkeä, jotta napit kuuntelevat painalluksia ikuisesti
        super().__init__(timeout=None)

    @discord.ui.button(label="Ota Jäsen-rooli ✨", style=discord.ButtonStyle.green, custom_id="role_member")
    async def member_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Haetaan rooli tietokannasta VASTA kun nappia painetaan
        conf = await interaction.client.config_col.find_one({"guild_id": interaction.guild.id})
        if not conf or not conf.get("member_role_id"):
            return await interaction.response.send_message("❌ Jäsen-roolia ei ole määritetty (/aseta_jasenrooli).", ephemeral=True)
        
        role = interaction.guild.get_role(conf["member_role_id"])
        if not role: return await interaction.response.send_message("❌ Roolia ei löydy palvelimelta.", ephemeral=True)
        
        if role in interaction.user.roles:
            await interaction.user.remove_roles(role)
            await interaction.response.send_message(f"✅ Rooli **{role.name}** poistettu.", ephemeral=True)
        else:
            await interaction.user.add_roles(role)
            await interaction.response.send_message(f"✅ Sinulle on annettu rooli: **{role.name}**!", ephemeral=True)

    @discord.ui.button(label="Ota Striimaaja-rooli 🎥", style=discord.ButtonStyle.blurple, custom_id="role_streamer")
    async def streamer_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        conf = await interaction.client.config_col.find_one({"guild_id": interaction.guild.id})
        if not conf or not conf.get("streamer_role_id"):
            return await interaction.response.send_message("❌ Striimaaja-roolia ei ole määritetty (/aseta_striimaajarooli).", ephemeral=True)
        
        role = interaction.guild.get_role(conf["streamer_role_id"])
        if not role: return await interaction.response.send_message("❌ Roolia ei löydy palvelimelta.", ephemeral=True)
        
        if role in interaction.user.roles:
            await interaction.user.remove_roles(role)
            await interaction.response.send_message(f"✅ Rooli **{role.name}** poistettu.", ephemeral=True)
        else:
            await interaction.user.add_roles(role)
            await interaction.response.send_message(f"✅ Sinulle on annettu rooli: **{role.name}**!", ephemeral=True)


class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Tämä rivi varmistaa, että napit jatkavat toimintaansa botin sammutuksen/päivityksen jälkeen
        self.bot.add_view(WelcomeView())

    @commands.Cog.listener()
    async def on_member_join(self, member):
        conf = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        if conf and conf.get("welcome_channel_id"):
            chan = member.guild.get_channel(conf["welcome_channel_id"])
            if chan:
                embed = discord.Embed(
                    title=f"👋 Tervetuloa, {member.name}!",
                    description=f"Kiva saada sinut mukaan **{member.guild.name}** -palvelimelle! ✨\n\nOlet palvelimen **{member.guild.member_count}.** jäsen.",
                    color=0x3498db,
                    timestamp=discord.utils.utcnow()
                )
                if member.display_avatar:
                    embed.set_thumbnail(url=member.display_avatar.url)
                
                view = WelcomeView()
                try: 
                    await chan.send(content=member.mention, embed=embed, view=view)
                except Exception as e: 
                    logger.error(f"Virhe tervetuloviestin lähetyksessä: {e}")

async def setup(bot):
    await bot.add_cog(Welcome(bot))