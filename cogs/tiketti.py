import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import logging

logger = logging.getLogger('terasbot')

# --- 1. TIKETIN SISÄLLÄ OLEVAT NAPIT ---
class TikettiHallinta(discord.ui.View):
    def __init__(self):
        # timeout=None tekee näkymästä pysyvän
        super().__init__(timeout=None)

    @discord.ui.button(label="Sulje tiketti", style=discord.ButtonStyle.danger, custom_id="close_ticket_now", emoji="🔒")
    async def close_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("🔒 Tiketti suljetaan 5 sekunnin kuluttua...", ephemeral=False)
        await asyncio.sleep(5)
        try:
            await interaction.channel.delete()
        except discord.Forbidden:
            await interaction.followup.send("❌ Minulla ei ole oikeuksia poistaa tätä kanavaa!", ephemeral=True)
        except Exception as e:
            logger.error(f"Virhe tiketin sulkemisessa: {e}")

# --- 2. ALKUPERÄINEN TIKETIN AVAUSNAPPI ---
class TikettiAvaus(discord.ui.View):
    def __init__(self, bot):
        self.bot = bot
        super().__init__(timeout=None)

    @discord.ui.button(label="Avaa Tiketti", style=discord.ButtonStyle.primary, custom_id="open_ticket_pysyva", emoji="📩")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        user = interaction.user
        
        # Estetään useat tiketit samalle käyttäjälle (pienellä viiveellä tarkistus)
        existing = discord.utils.get(guild.text_channels, name=f"tiketti-{user.name.lower()}")
        if existing:
            return await interaction.response.send_message(f"❌ Sinulla on jo avoin tiketti: {existing.mention}", ephemeral=True)

        await interaction.response.defer(ephemeral=True)

        # Haetaan asetukset tietokannasta
        conf = await self.bot.config_col.find_one({"guild_id": guild.id})
        
        # Määritetään oikeudet
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user: discord.PermissionOverwrite(read_messages=True, send_messages=True, attach_files=True, embed_links=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True, manage_channels=True)
        }

        # --- KATEGORIAN ETSINTÄ / LUONTI ---
        kategoria = None
        if conf and conf.get("ticket_channel_id"):
            setup_kanava = guild.get_channel(conf["ticket_channel_id"])
            if setup_kanava and setup_kanava.category:
                kategoria = setup_kanava.category
        
        if not kategoria:
            kategoria = discord.utils.get(guild.categories, name="TUKI")
            if not kategoria:
                # Luodaan kategoria jos sitä ei ole
                try:
                    kategoria = await guild.create_category("TUKI")
                except:
                    kategoria = None

        try:
            # Luodaan kanava
            channel = await guild.create_text_channel(
                name=f"tiketti-{user.name}",
                overwrites=overwrites,
                category=kategoria,
                reason=f"Tiketti käyttäjälle {user.name}"
            )
            
            embed = discord.Embed(
                title="🎫 Tiketti Avattu",
                description=f"Moi {user.mention}! Kerro asiasi tässä, niin ylläpito vastaa mahdollisimman pian.\n\nVoit sulkea tiketin alla olevasta napista.",
                color=discord.Color.blue()
            )
            if self.bot.user.display_avatar:
                embed.set_thumbnail(url=self.bot.user.display_avatar.url)
            embed.set_footer(text=f"Käyttäjä-ID: {user.id}")
            
            # Lähetetään hallintanapit tikettiin
            await channel.send(embed=embed, view=TikettiHallinta())
            await interaction.followup.send(f"✅ Tiketti luotu: {channel.mention}")
            
        except Exception as e:
            await interaction.followup.send(f"❌ Virhe tiketin luonnissa: {e}")
            logger.error(f"Tiketti-error: {e}")

# --- 3. PÄÄMODUULI ---
class Tiketti(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="tikettipaneeli", description="📍 Luo viesti, josta voi avata tikettejä")
    @app_commands.checks.has_permissions(administrator=True)
    async def ticket_setup(self, interaction: discord.Interaction):
        # Päivitetään tietokantaan, että tämä on nykyinen tikettipiste
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"ticket_channel_id": interaction.channel.id}},
            upsert=True
        )

        embed = discord.Embed(
            title="Asiakaspalvelu & Tuki",
            description=(
                "Tarvitsetko apua tai haluatko ilmoittaa jostain?\n\n"
                "1️⃣ Paina alla olevaa **Avaa Tiketti** -nappia.\n"
                "2️⃣ Sinulle luodaan yksityinen kanava.\n"
                "3️⃣ Kirjoita asiasi kanavalle."
            ),
            color=discord.Color.green()
        )
        if self.bot.user.display_avatar:
            embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        
        # TÄRKEÄÄ: Käytetään TikettiAvaus-näkymää
        await interaction.channel.send(embed=embed, view=TikettiAvaus(self.bot))
        await interaction.response.send_message("✅ Tikettipaneeli luotu!", ephemeral=True)

    @app_commands.command(name="sulje_tiketti", description="🔒 Sulkee nykyisen tiketin")
    @app_commands.checks.has_permissions(manage_channels=True)
    async def close_ticket_cmd(self, interaction: discord.Interaction):
        if not interaction.channel.name.startswith("tiketti-"):
            return await interaction.response.send_message("❌ Tämä ei ole tiketti-kanava.", ephemeral=True)

        await interaction.response.send_message("🔒 Tiketti suljetaan 5 sekunnin kuluttua...")
        await asyncio.sleep(5)
        await interaction.channel.delete()

async def setup(bot):
    await bot.add_cog(Tiketti(bot))
    # Rekisteröidään näkymät botin globaaliin seurantaan
    bot.add_view(TikettiAvaus(bot))
    bot.add_view(TikettiHallinta())
