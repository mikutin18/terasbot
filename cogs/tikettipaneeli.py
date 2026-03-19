import discord
from discord import app_commands
from discord.ext import commands
import asyncio
import io
import os
import aiohttp
import datetime

# --- 1. TIKETIN HALLINTA (Sulkeminen ja Loki) ---
class TicketControlView(discord.ui.View):
    def __init__(self, bot):
        self.bot = bot
        super().__init__(timeout=None)

    @discord.ui.button(label="Sulje tiketti 🔒", style=discord.ButtonStyle.danger, custom_id="close_ticket_btn")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        button.disabled = True
        await interaction.edit_original_response(view=self)
        
        channel = interaction.channel
        await interaction.followup.send("📑 Luodaan keskustelulokia ja suljetaan kanava...")

        # Kerätään viestit lokia varten
        logi_teksti = f"TIKETTI-LOKI: {channel.name}\nSuljettu: {datetime.datetime.now()}\n---\n\n"
        async for message in channel.history(limit=None, oldest_first=True):
            aika = message.created_at.strftime("%d.%m. %H:%M:%S")
            sisalto = message.clean_content if message.content else "[Liite/Embed/Kuva]"
            logi_teksti += f"[{aika}] {message.author.display_name}: {sisalto}\n"

        # Luodaan tiedosto muistiin
        buffer = io.BytesIO(logi_teksti.encode('utf-8'))
        tiedosto = discord.File(fp=buffer, filename=f"loki-{channel.name}.txt")

        # Haetaan asetukset
        config = await self.bot.config_col.find_one({"guild_id": str(interaction.guild.id)})
        loki_id = config.get("ticket_log_channel_id") if config else None
        loki_kanava = interaction.guild.get_channel(int(loki_id)) if loki_id else None

        if loki_kanava:
            await loki_kanava.send(content=f"🔒 Tiketti `{channel.name}` suljettu käyttäjän **{interaction.user.name}** toimesta.", file=tiedosto)
        else:
            try:
                await interaction.user.send(content=f"Tässä suljetun tiketin `{channel.name}` loki:", file=tiedosto)
            except:
                pass

        await asyncio.sleep(5)
        await channel.delete()

# --- 2. TIKETIN AVAAMINEN ---
class TicketView(discord.ui.View):
    def __init__(self, bot):
        self.bot = bot
        super().__init__(timeout=None)

    async def generoi_ai_tervehdys(self, nimi):
        """Käyttää Groqia luomaan lyhyen tervetuloviestin tikettiin."""
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            return "Hei! Kerro asiasi, niin ylläpito auttaa pian."

        prompt = f"Kirjoita yksi erittäin lyhyt ja asiallinen tervetuloviesti käyttäjälle {nimi}, joka avasi juuri tukitiketin. Kerro että apua on tulossa."
        headers = {"Authorization": f"Bearer {api_key.strip()}", "Content-Type": "application/json"}
        payload = {
            "model": "llama-3.1-8b-instant",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.7
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data['choices'][0]['message']['content'].strip()
        except:
            pass
        return "Hei! Kerro asiasi, niin ylläpito auttaa pian."

    @discord.ui.button(label="Avaa Tiketti 🎫", style=discord.ButtonStyle.primary, custom_id="open_ticket_btn")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        user = interaction.user
        
        # Haetaan konfiguraatio
        config = await self.bot.config_col.find_one({"guild_id": str(guild.id)})
        if not config:
            return await interaction.response.send_message("❌ Tikettijärjestelmää ei ole vielä määritetty ylläpidon toimesta.", ephemeral=True)

        staff_id = config.get("staff_role_id")
        cat_id = config.get("ticket_category_id")

        # Oikeudet: Vain käyttäjä, staff ja botti näkevät
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user: discord.PermissionOverwrite(read_messages=True, send_messages=True, attach_files=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, manage_channels=True)
        }
        
        staff_role = guild.get_role(int(staff_id)) if staff_id else None
        if staff_role:
            overwrites[staff_role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)

        # Luodaan kanava kategoriaan
        category = guild.get_channel(int(cat_id)) if cat_id else None
        channel = await guild.create_text_channel(
            name=f"🎫-{user.name}",
            category=category,
            overwrites=overwrites
        )
        
        await interaction.response.send_message(f"✅ Tiketti avattu: {channel.mention}", ephemeral=True)

        # Haetaan AI-viesti
        ai_viesti = await self.generoi_ai_tervehdys(user.display_name)

        embed = discord.Embed(
            title="Tukipyyntö", 
            description=f"### {ai_viesti}\n\nVoit sulkea tiketin painamalla alla olevaa nappia.", 
            color=0x3498db
        )
        embed.set_footer(text="TeräsBot Tikettijärjestelmä")
        
        await channel.send(
            content=f"{user.mention} {staff_role.mention if staff_role else ''}", 
            embed=embed, 
            view=TicketControlView(self.bot)
        )

# --- 3. COG JA ASETUKSET ---
class Tiketit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="aseta_tiketit", description="⚙️ Määritä kategoria, staff-rooli ja lokikanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tiketit(self, interaction: discord.Interaction, kategoria: discord.CategoryChannel, rooli: discord.Role, lokikanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": str(interaction.guild.id)},
            {"$set": {
                "ticket_category_id": str(kategoria.id),
                "staff_role_id": str(rooli.id),
                "ticket_log_channel_id": str(lokikanava.id)
            }},
            upsert=True
        )
        await interaction.response.send_message("✅ Tiketti-asetukset päivitetty tietokantaan!", ephemeral=True)

    @app_commands.command(name="tikettipaneeli", description="Luo viesti, josta tikettejä avataan")
    @app_commands.checks.has_permissions(administrator=True)
    async def paneeli(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="📩 Tarvitsetko apua?",
            description="Paina alla olevaa nappia avataksesi yksityisen tiketin ylläpidon kanssa.",
            color=0x2ecc71
        )
        embed.add_field(name="Miten se toimii?", value="Botti luo sinulle oman kanavan, jossa voit keskustella rauhassa staffin kanssa.")
        
        await interaction.channel.send(embed=embed, view=TicketView(self.bot))
        await interaction.response.send_message("Paneeli lähetetty tälle kanavalle.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Tiketit(bot))
    # Tärkeää: lisätään näkymät botille, jotta ne toimivat restartin jälkeen
    bot.add_view(TicketView(bot))
    bot.add_view(TicketControlView(bot))
