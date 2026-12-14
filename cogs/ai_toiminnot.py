# -*- coding: utf-8 -*-
import os
import asyncio
import aiohttp
import discord
from discord import app_commands
from discord.ext import commands
try:
    from groq import Groq
except ImportError:
    Groq = None
from dotenv import load_dotenv

load_dotenv()

# ==========================================
# LOMAKKEET (MODAALIT)
# ==========================================

class AIKysymysLomake(discord.ui.Modal, title='Kysy Tekoälyltä'):
    kysymys = discord.ui.TextInput(
        label='Kysymyksesi',
        style=discord.TextStyle.paragraph,
        placeholder='Kirjoita kysymys TeräsBotille...',
        required=True
    )

    def __init__(self, cog):
        super().__init__()
        self.cog = cog

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        system_ohje = "Olet TeräsBot, asiantunteva ja hieman sarkastinen suomenkielinen apulainen."
        vastaus = await self.cog.hanki_ai_vastaus(system_ohje, self.kysymys.value)
        
        embed = discord.Embed(title="TeräsBot AI", description=vastaus, color=discord.Color.blue())
        await interaction.followup.send(content=f"**Kysyjä:** {interaction.user.mention}\n**Kysymys:** {self.kysymys.value}", embed=embed)


class RaporttiLomake(discord.ui.Modal, title='Raportoi käyttäjä'):
    syy = discord.ui.TextInput(
        label='Syy raportointiin',
        style=discord.TextStyle.paragraph,
        placeholder='Mitä sääntöä rikottiin ja miten?',
        required=True
    )

    def __init__(self, kayttaja, cog):
        super().__init__()
        self.kayttaja = kayttaja
        self.cog = cog

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        if not self.cog.config_col:
            return await interaction.followup.send("❌ Tietokantayhteyttä ei ole alustettu.", ephemeral=True)
            
        config = await self.cog.config_col.find_one({"guild_id": str(interaction.guild.id)})
        raportti_kanava = self.cog.bot.get_channel(int(config["report_channel_id"])) if config and "report_channel_id" in config else None
        
        if not raportti_kanava:
            return await interaction.followup.send("❌ Raportointikanavaa ei ole asetettu tai se on poistettu.", ephemeral=True)

        system_ohje = "Olet moderoinnin apulainen. Analysoi raportti objektiivisesti. Arvioi kiireellisyys 1-5."
        prompt = f"Käyttäjä {self.kayttaja.name} raportoitu syystä: '{self.syy.value}'. Anna lyhyt analyysi."
        analyysi = await self.cog.hanki_ai_vastaus(system_ohje, prompt, temperature=0.3)

        embed = discord.Embed(title="🔍 AI-analysoitu raportti", color=discord.Color.red())
        embed.add_field(name="Kohde", value=self.kayttaja.mention, inline=True)
        embed.add_field(name="Ilmoittaja", value=interaction.user.mention, inline=True)
        embed.add_field(name="Syy", value=self.syy.value, inline=False)
        embed.add_field(name="AI-arvio", value=analyysi, inline=False)

        if isinstance(raportti_kanava, discord.TextChannel):
            await raportti_kanava.send(embed=embed)
            
        await interaction.followup.send("✅ Raportti lähetetty ylläpidolle.", ephemeral=True)


# ==========================================
# PÄÄLUOKKA (COG)
# ==========================================

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        if Groq is None:
            print("❌ Virhe: Groq-kirjastoa ei ole asennettu. Aja 'pip install groq'.")
            self.groq_client = None
        else:
            api_key = os.getenv("GROQ_API_KEY")
            self.groq_client = Groq(api_key=api_key) if api_key else None
        
        self.config_col = self.bot.db["configs"] if hasattr(self.bot, 'db') else None

    async def hanki_ai_vastaus(self, system_ohje, kayttajan_viesti, temperature=0.7):
        if not self.groq_client:
            return "AI-palvelua ei ole määritetty (API-avain tai kirjasto puuttuu)."

        try:
            vastaus = await asyncio.to_thread(
                self.groq_client.chat.completions.create,
                messages=[
                    {"role": "system", "content": system_ohje},
                    {"role": "user", "content": kayttajan_viesti}
                ],
                model="openai/gpt-oss-120b",
                temperature=temperature,
                max_tokens=300
            )
            if vastaus and vastaus.choices and vastaus.choices[0].message and vastaus.choices[0].message.content:
                return vastaus.choices[0].message.content.strip()
            return "Ei vastausta."
        except Exception as e:
            print(f"❌ Groq-virhe: {e}")
            return f"AI-palveluun ei saatu yhteyttä juuri nyt."

    async def generoi_live_ilmoitus(self, pelin_nimi: str, otsikko: str) -> str:
        """Generoi Groqilla uniikin ja hauskan live-ilmoituksen pelin ja otsikon perusteella."""
        system_ohje = (
            "Olet energinen, hauska ja hieman sarkastinen pelistriimin vetäjä. "
            "Kirjoita lyhyt, mukaansatempaava ja uniikki Discord-ilmoitus liven alkamisesta. "
            "Vastaa suomeksi ilman ylimääräisiä lainausmerkkejä."
        )
        prompt = f"Peli: {pelin_nimi}, Striimin otsikko: {otsikko}. Kirjoita tästä räväkkä ilmoitus katsojille!"
        return await self.hanki_ai_vastaus(system_ohje, prompt, temperature=0.85)

    @app_commands.command(name="ai_kysy", description="Kysy jotain TeräsBotin tekoälyltä")
    async def kysy_ai(self, interaction: discord.Interaction):
        # Avaa kyselylomakkeen käyttäjän ruudulle
        await interaction.response.send_modal(AIKysymysLomake(self))

    @app_commands.command(name="raportoi", description="Raportoi sääntörikkomus AI-analyysia varten")
    async def raportoi(self, interaction: discord.Interaction, kayttaja: discord.Member):
        if not interaction.guild:
            return await interaction.response.send_message("Tämä komento toimii vain palvelimilla.", ephemeral=True)
        # Avaa raporttilomakkeen käyttäjän ruudulle kohdekäyttäjän kanssa
        await interaction.response.send_modal(RaporttiLomake(kayttaja, self))

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))