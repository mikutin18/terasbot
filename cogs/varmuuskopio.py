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
        
        # Estetään tuplaklikkaus
        button.disabled = True
        await interaction.edit_original_response(view=self)
        
        channel = interaction.channel
        await interaction.followup.send("📑 Luodaan keskustelulokia ja suljetaan kanava...")

        # Kerätään viestit lokia varten
        logi_teksti = f"TIKETTI-LOKI: {channel.name}\nSuljettu: {datetime.datetime.now().strftime('%d.%m.%Y %H:%M')}\n---\n\n"
        async for message in channel.history(limit=None, oldest_first=True):
            aika = message.created_at.strftime("%H:%M:%S")
            sisalto = message.clean_content if message.content else "[Liite/Embed/Kuva]"
            logi_teksti += f"[{aika}] {message.author.display_name}: {sisalto}\n"

        # Luodaan tiedosto muistiin
        buffer = io.BytesIO(logi_teksti.encode('utf-8'))
        buffer.seek(0) # Varmistetaan että lukupää on alussa
        tiedosto = discord.File(fp=buffer, filename=f"loki-{channel.name}.txt")

        # Haetaan lokiasetukset
        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        loki_id = config.get("ticket_log_channel_id") if config else None
        loki_kanava = interaction.guild.get_channel(int(loki_id)) if loki_id else None

        if loki_kanava:
            await loki_kanava.send(
                content=f"🔒 **Tiketti suljettu:** `{channel.name}`\nSulkija: {interaction.user.mention}", 
                file=tiedosto
            )
        else:
            try:
                await interaction.user.send(content=f"Tässä suljetun tiketin `{channel.name}` loki:", file=tiedosto)
            except:
                pass

        await asyncio.sleep(5)
        try:
            await channel.delete()
        except Exception as e:
            print(f"Virhe kanavan poistossa: {e}")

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

        prompt = f"Toimi TeräsBotin tuki-apulaisena. Käyttäjä {nimi} avasi tiketin. Tervehdi häntä ja pyydä kuvailemaan ongelma lyhyesti. Max 2 lausetta."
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
        config = await self.bot.config_col.find_one({"guild_id": guild.id})
        if not config or "ticket_category_id" not in config:
            return await interaction.response.send_message("❌ Tikettijärjestelmää ei ole vielä määritetty ylläpidon toimesta.", ephemeral=True)

        staff_id = config.get("staff_role_id")
        cat_id = config.get("ticket_category_id")

        # Oikeudet
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user: discord.PermissionOverwrite(read_messages=True, send_messages=True, attach_files=True, embed_links=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, manage_channels=True, send_messages=True)
        }
        
        staff_role = guild.get_role(int(staff_id)) if staff_id else None
        if staff_role:
            overwrites[staff_role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)

        # Kanavan luonti
        category = guild.get_channel(int(cat_id)) if cat_id else None
        channel = await guild.create_text_channel(
            name=f"🎫-{user.name}",
            category=category,
            overwrites=overwrites,
            topic=f"Käyttäjän {user.name} tukipyyntö."
        )
        
        await interaction.response.send_message(f"✅ Tiketti avattu: {channel.mention}", ephemeral=True)

        # AI-tervehdys
        ai_viesti = await self.generoi_ai_tervehdys(user.display_name)

        embed = discord.Embed(
            title="Uusi tukipyyntö 🎫", 
            description=f"Hei {user.mention}!\n\n**Botti-apulainen:**\n{ai_viesti}", 
            color=0x3498db
        )
        embed.set_footer(text="Ylläpito on ilmoitettu. Voit sulkea tiketin painamalla nappia.")
        
        staff_tag = f"{staff_role.mention}" if staff_role else ""
        await channel.send(content=f"{user.mention} {staff_tag}", embed=embed, view=TicketControlView(self.bot))

# --- 3. COG JA PÄÄKOMENNOT ---
class Tiketit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="aseta_tiketit", description="⚙️ Määritä tikettien kategoria, rooli ja lokikanava")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_tiketit(self, interaction: discord.Interaction, kategoria: discord.CategoryChannel, rooli: discord.Role, lokikanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {
                "ticket_category_id": kategoria.id,
                "staff_role_id": rooli.id,
                "ticket_log_channel_id": lokikanava.id
            }},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Asetukset tallennettu! Lokit ohjattu kanavalle {lokikanava.mention}", ephemeral=True)

    @app_commands.command(name="tikettipaneeli", description="Luo paneeli tikettien avaamista varten")
    @app_commands.checks.has_permissions(administrator=True)
    async def paneeli(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="Terästupa — Tuki & Asiakaspalvelu",
            description=(
                "Tarvitsetko apua tai haluatko ilmoittaa häiriöstä?\n\n"
                "Paina alla olevaa **Avaa Tiketti** -nappia luodaksesi yksityisen keskustelun ylläpidon kanssa."
            ),
            color=0x2ecc71
        )
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        
        await interaction.channel.send(embed=embed, view=TicketView(self.bot))
        await interaction.response.send_message("✅ Tikettipaneeli luotu.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Tiketit(bot))
    # Pysyvät näkymät (Toimivat botin restartin jälkeen)
    bot.add_view(TicketView(bot))
    bot.add_view(TicketControlView(bot))
