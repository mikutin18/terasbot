import discord
from discord.ext import commands
from discord import app_commands
import os
import aiohttp

# --- NÄKYMÄ: DYNAAMISET ROOLINAPIT ---
class DynamicRoleView(discord.ui.View):
    def __init__(self, roles_data):
        super().__init__(timeout=None) # Timeout=None tekee näkymästä pysyvän
        for role_name, role_id in roles_data.items():
            self.add_item(RoleButton(role_name, role_id))

class RoleButton(discord.ui.Button):
    def __init__(self, role_name, role_id):
        # custom_id on kriittinen, jotta nappi toimii restartin jälkeen
        super().__init__(
            label=f"{role_name}", 
            style=discord.ButtonStyle.primary, 
            custom_id=f"role_btn_{role_id}"
        )
        self.role_id = int(role_id)

    async def callback(self, interaction: discord.Interaction):
        role = interaction.guild.get_role(self.role_id)
        if not role: 
            return await interaction.response.send_message("❌ Roolia ei löydy palvelimelta.", ephemeral=True)
        
        if role in interaction.user.roles:
            await interaction.user.remove_roles(role)
            await interaction.response.send_message(f"✅ Rooli **{role.name}** poistettu.", ephemeral=True)
        else:
            await interaction.user.add_roles(role)
            await interaction.response.send_message(f"✅ Sinulle annettiin rooli **{role.name}**!", ephemeral=True)

# --- COG: TERVETULOA-JÄRJESTELMÄ ---
class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def hae_ai_tervehdys(self, member):
        """Hakee personoidun viestin Groq AI:lta."""
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            return f"Tervetuloa {member.mention} palvelimelle {member.guild.name}!"

        prompt = f"Kirjoita erittäin lyhyt, ystävällinen ja rento tervetuloviesti käyttäjälle {member.name} palvelimelle {member.guild.name}. Max 2 lausetta."
        headers = {"Authorization": f"Bearer {api_key.strip()}", "Content-Type": "application/json"}
        payload = {
            "model": "llama-3.1-8b-instant",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.8
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data['choices'][0]['message']['content'].strip()
        except:
            pass
        return f"Tervetuloa joukkoon, {member.mention}!"

    @commands.Cog.listener()
    async def on_member_join(self, member):
        config = await self.bot.config_col.find_one({"guild_id": member.guild.id})
        if not config or "tervetuloa_kanava" not in config:
            return

        channel = self.bot.get_channel(int(config["tervetuloa_kanava"]))
        if not channel:
            return

        # Haetaan AI-viesti tai käytetään oletusta
        tervehdys = await self.hae_ai_tervehdys(member)

        # Rakennetaan napit
        roles_data = config.get("tervetuloa_roolit", {})
        view = DynamicRoleView(roles_data) if roles_data else None
        
        embed = discord.Embed(
            title="Uusi jäsen saapui! ✨", 
            description=tervehdys, 
            color=0x2ecc71
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_footer(text=f"Jäsen nro: {member.guild.member_count}")
        
        await channel.send(content=member.mention, embed=embed, view=view)

    # --- KOMENNOT ---

    @app_commands.command(name="aseta_tervetuloa_kanava", description="Aseta kanava tervetuloviesteille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {"tervetuloa_kanava": kanava.id}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="lisaa_tervetuloa_rooli", description="Lisää roolinappi tervetuloviestiin")
    @app_commands.checks.has_permissions(administrator=True)
    async def add_role(self, interaction: discord.Interaction, rooli: discord.Role):
        # Käytetään piste-notaatiota tietokannassa dynaamisiin kenttiin
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$set": {f"tervetuloa_roolit.{rooli.name}": rooli.id}}, 
            upsert=True
        )
        await interaction.response.send_message(f"✅ Rooli **{rooli.name}** lisätty nappeihin.", ephemeral=True)

    @app_commands.command(name="poista_tervetuloa_rooli", description="Poista roolinappi")
    @app_commands.checks.has_permissions(administrator=True)
    async def remove_role(self, interaction: discord.Interaction, roolin_nimi: str):
        result = await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id}, 
            {"$unset": {f"tervetuloa_roolit.{roolin_nimi}": ""}}
        )
        
        if result.modified_count > 0:
            await interaction.response.send_message(f"✅ Nappi **{roolin_nimi}** poistettu.", ephemeral=True)
        else:
            await interaction.response.send_message(f"❌ Nappia ei löytynyt.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Welcome(bot))
    # uusissa viesteissä automaattisesti.
