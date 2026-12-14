# -*- coding: utf-8 -*-
import discord
from discord import app_commands
from discord.ext import commands
from PIL import Image, ImageDraw, ImageFont
import io
import aiohttp

class Tervetuloa(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.config_col = self.bot.db["configs"] if hasattr(self.bot, 'db') else None

    def luo_tervetulokuva(self, avatar_bytes, nimi, jasen_nro):
        tausta = Image.new('RGB', (800, 250), color=(43, 45, 49))
        draw = ImageDraw.Draw(tausta)

        try:
            fontti_iso = ImageFont.truetype("arial.ttf", 45)
            fontti_pieni = ImageFont.truetype("arial.ttf", 30)
        except IOError:
            try:
                fontti_iso = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 45)
                fontti_pieni = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 30)
            except IOError:
                fontti_iso = ImageFont.load_default()
                fontti_pieni = ImageFont.load_default()

        avatar = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA")
        avatar = avatar.resize((150, 150))
        
        mask = Image.new('L', (150, 150), 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.ellipse((0, 0, 150, 150), fill=255)
        avatar.putalpha(mask)

        tausta.paste(avatar, (50, 50), avatar)

        draw.text((230, 60), "TERVETULOA,", fill=(255, 255, 255), font=fontti_iso)
        draw.text((230, 115), f"{nimi}!", fill=(46, 204, 113), font=fontti_iso)
        draw.text((230, 175), f"Olet palvelimen {jasen_nro}. jäsen.", fill=(180, 180, 180), font=fontti_pieni)

        buffer = io.BytesIO()
        tausta.save(buffer, format="PNG")
        buffer.seek(0)
        return buffer

    @commands.Cog.listener()
    async def on_interaction(self, interaction: discord.Interaction):
        if interaction.type != discord.InteractionType.component:
            return
            
        custom_id = interaction.data.get("custom_id", "")
        if not custom_id.startswith("role_btn:"):
            return

        await interaction.response.defer(ephemeral=True)

        try:
            role_id = int(custom_id.split(":")[1])
            if not interaction.guild: return

            role = interaction.guild.get_role(role_id)
            if not role:
                return await interaction.followup.send("❌ Tätä roolia ei enää löydy palvelimelta.", ephemeral=True)

            member = interaction.user
            if not isinstance(member, discord.Member): return

            if role in member.roles:
                await member.remove_roles(role)
                await interaction.followup.send(f"🗑️ Rooli **{role.name}** poistettu!", ephemeral=True)
            else:
                await member.add_roles(role)
                await interaction.followup.send(f"✅ Rooli **{role.name}** annettu!", ephemeral=True)
                
        except Exception as e:
            print(f"Virhe roolinapin käsittelyssä: {e}")
            await interaction.followup.send("❌ Tapahtui virhe roolin antamisessa.", ephemeral=True)

    async def laheta_tervetuloa(self, member):
        if self.config_col is None: return
        guild = member.guild
        config = await self.config_col.find_one({"guild_id": str(guild.id)})

        if not config or "tervetuloa_kanava" not in config:
            return

        channel = guild.get_channel(int(config["tervetuloa_kanava"]))
        if not isinstance(channel, discord.TextChannel):
            return

        roles_data = config.get("tervetuloa_roolit", {})
        view = discord.ui.View(timeout=None)
        
        if roles_data:
            styles = [discord.ButtonStyle.success, discord.ButtonStyle.primary, discord.ButtonStyle.secondary, discord.ButtonStyle.danger]
            for i, (role_id_key, data) in enumerate(list(roles_data.items())[:25]):
                button = discord.ui.Button(
                    label=f"Ota {data.get('name', 'Rooli')}",
                    style=styles[i % len(styles)],
                    custom_id=f"role_btn:{role_id_key}",
                    emoji=data.get("emoji", "✨")
                )
                view.add_item(button)

        avatar_url = member.display_avatar.with_format("png").with_size(256).url
        
        session = getattr(self.bot, "aiohttp_session", None)
        ctx_managed = False
        if not session:
            session = aiohttp.ClientSession()
            ctx_managed = True

        try:
            async with session.get(avatar_url) as resp:
                if resp.status == 200:
                    avatar_bytes = await resp.read()
                else:
                    return
        finally:
            if ctx_managed and session:
                await session.close()

        buffer = await self.bot.loop.run_in_executor(
            None, self.luo_tervetulokuva, avatar_bytes, member.name, guild.member_count
        )
        tiedosto = discord.File(fp=buffer, filename="tervetuloa.png")

        embed = discord.Embed(
            description=f"👋 Tervehdys, {member.mention}!\nHienoa saada sinut mukaan **{guild.name}**-yhteisöön! ✨\n\nNappaa alta itsellesi sopivat roolit.",
            color=0x0055ff
        )
        embed.set_image(url="attachment://tervetuloa.png")

        await channel.send(
            embed=embed, 
            file=tiedosto, 
            view=view if len(view.children) > 0 else None
        )

    @commands.Cog.listener()
    async def on_member_join(self, member):
        await self.laheta_tervetuloa(member)

    @app_commands.command(name="aseta_tervetuloa_kanava", description="Valitse kanava tervetuloviestille")
    @app_commands.checks.has_permissions(manage_channels=True)
    async def set_channel(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        if not interaction.guild or self.config_col is None: return
        await self.config_col.update_one(
            {"guild_id": str(interaction.guild.id)},
            {"$set": {"tervetuloa_kanava": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Tervetulokanava asetettu: {kanava.mention}", ephemeral=True)

    @app_commands.command(name="lisaa_roolinappi", description="Lisää uusi roolinappi tervetuloviestiin")
    @app_commands.checks.has_permissions(manage_roles=True)
    async def add_role(self, interaction: discord.Interaction, rooli: discord.Role, emoji: str = "✨"):
        if not interaction.guild or self.config_col is None: return
        
        await self.config_col.update_one(
            {"guild_id": str(interaction.guild.id)},
            {"$set": {f"tervetuloa_roolit.{rooli.id}": {"name": rooli.name, "emoji": emoji}}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Rooli **{rooli.name}** lisätty tervetuloviestin nappeihin!", ephemeral=True)

    @app_commands.command(name="poista_roolinappi", description="Poista olemassa oleva roolinappi tervetuloviestistä")
    @app_commands.checks.has_permissions(manage_roles=True)
    async def remove_role(self, interaction: discord.Interaction, rooli: discord.Role):
        if not interaction.guild or self.config_col is None: return
        
        await self.config_col.update_one(
            {"guild_id": str(interaction.guild.id)},
            {"$unset": {f"tervetuloa_roolit.{rooli.id}": ""}}
        )
        await interaction.response.send_message(f"🗑️ Rooli **{rooli.name}** poistettu tervetuloviestin napeista!", ephemeral=True)

    @app_commands.command(name="testaa_tervetuloa", description="Testaa miltä tervetuloviesti näyttää asetuksillasi.")
    @app_commands.checks.has_permissions(administrator=True)
    async def test_welcome(self, interaction: discord.Interaction):
        if not interaction.guild or self.config_col is None: return
        
        config = await self.config_col.find_one({"guild_id": str(interaction.guild.id)})
        if not config or "tervetuloa_kanava" not in config:
            return await interaction.response.send_message("❌ Aseta ensin tervetulokanava komennolla `/aseta_tervetuloa_kanava`!", ephemeral=True)
            
        await interaction.response.send_message("⏳ Luodaan testiviestiä...", ephemeral=True)
        
        try:
            await self.laheta_tervetuloa(interaction.user)
            await interaction.edit_original_response(content="✅ Tervetuloviesti testattu! Käy katsomassa asettamaasi kanavaa.")
        except Exception as e:
            await interaction.edit_original_response(content=f"❌ Tapahtui virhe: {e}")

async def setup(bot):
    await bot.add_cog(Tervetuloa(bot))