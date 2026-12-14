import discord
from discord import app_commands
from discord.ext import commands
import asyncio
import io
import datetime
import pytz

class TicketControlView(discord.ui.View):
    def __init__(self, bot):
        self.bot = bot
        super().__init__(timeout=None)

    @discord.ui.button(label="Sulje tiketti 🔒", style=discord.ButtonStyle.danger, custom_id="close_ticket_btn")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.guild or not isinstance(interaction.channel, discord.TextChannel):
            return

        await interaction.response.send_message("🛡️ Tiketti suljetaan 5 sekunnin kuluttua...", ephemeral=False)
        channel = interaction.channel
        await asyncio.sleep(5)
        
        tz = pytz.timezone('Europe/Helsinki')
        nyt = datetime.datetime.now(tz).strftime('%d.%m.%Y %H:%M')
        log_text = f"TIKETTI-LOKI: {channel.name}\nSuljettu: {nyt}\nSulkija: {interaction.user.name}\n" + "="*30 + "\n\n"
        
        try:
            async for m in channel.history(limit=None, oldest_first=True):
                aika = m.created_at.astimezone(tz).strftime('%H:%M:%S')
                log_text += f"[{aika}] {m.author.name}: {m.clean_content}\n"
            
            buffer = io.BytesIO(log_text.encode('utf-8'))
            file = discord.File(fp=buffer, filename=f"loki-{channel.name}.txt")
            
            conf = await self.bot.db["configs"].find_one({"guild_id": str(interaction.guild.id)})
            log_ch_id = conf.get("ticket_log_channel_id") if conf else None
            
            if log_ch_id:
                log_ch = interaction.guild.get_channel(int(log_ch_id))
                if isinstance(log_ch, discord.TextChannel):
                    await log_ch.send(content=f"📄 Tiketti `{channel.name}` suljettu.", file=file)
        except Exception as e:
            print(f"Virhe tikettilokin luonnissa: {e}")

        try:
            await channel.delete()
        except discord.NotFound:
            pass

class TicketLaunchView(discord.ui.View):
    def __init__(self, bot):
        self.bot = bot
        super().__init__(timeout=None)

    @discord.ui.button(label="Avaa uusi tiketti 🎫", style=discord.ButtonStyle.primary, custom_id="launcher_ticket_btn")
    async def create_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.guild:
            return await interaction.response.send_message("❌ Tikettejä voi avata vain palvelimilla.", ephemeral=True)

        conf = await self.bot.db["configs"].find_one({"guild_id": str(interaction.guild.id)})
        if not conf or "ticket_category_id" not in conf:
            return await interaction.response.send_message("❌ Tikettijärjestelmää ei ole konfiguroitu.", ephemeral=True)

        guild = interaction.guild
        raw_category = guild.get_channel(int(conf["ticket_category_id"]))
        category = raw_category if isinstance(raw_category, discord.CategoryChannel) else None
        
        staff_role = guild.get_role(int(conf["staff_role_id"]))
        
        puhdas_nimi = "".join(c for c in interaction.user.name.lower() if c.isalnum() or c in "-_")
        ticket_name = f"tiketti-{puhdas_nimi}-{str(interaction.user.id)[-4:]}"
        
        if discord.utils.get(guild.text_channels, name=ticket_name):
            return await interaction.response.send_message("❌ Sinulla on jo avoin tiketti.", ephemeral=True)

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }
        if staff_role:
            overwrites[staff_role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)

        ticket_channel = await guild.create_text_channel(
            name=ticket_name, category=category, overwrites=overwrites
        )

        embed = discord.Embed(title="🎫 Tukipyyntö avattu", description="Hei! Kerro asiasi, ylläpito auttaa pian.", color=discord.Color.blue())
        await ticket_channel.send(embed=embed, view=TicketControlView(self.bot))
        await interaction.response.send_message(f"✅ Tiketti avattu: {ticket_channel.mention}", ephemeral=True)

class Tikettijarjestelma(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.bot.add_view(TicketLaunchView(self.bot))
        self.bot.add_view(TicketControlView(self.bot))

    @app_commands.command(name="aseta_tiketit", description="Konfiguroi tiketit")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tiketit(self, interaction: discord.Interaction, kategoria: discord.CategoryChannel, rooli: discord.Role, lokikanava: discord.TextChannel):
        if not interaction.guild: return
        await self.bot.db["configs"].update_one(
            {"guild_id": str(interaction.guild.id)},
            {"$set": {
                "ticket_category_id": str(kategoria.id), 
                "staff_role_id": str(rooli.id), 
                "ticket_log_channel_id": str(lokikanava.id)
            }},
            upsert=True
        )
        await interaction.response.send_message("✅ Tiketit konfiguroitu!", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Tikettijarjestelma(bot))