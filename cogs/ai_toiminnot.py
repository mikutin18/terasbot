import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
import os
import json

class AIToiminnot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.groq_api_key = os.getenv("GROQ_API_KEY")

    async def hanki_ai_vastaus(self, prompt):
        """Yleinen funktio Groq AI:n kutsumiseen."""
        if not self.groq_api_key:
            return "AI ei ole käytössä (API-avain puuttuu)."

        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.groq_api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": "llama-3.1-8b-instant",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.7
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, headers=headers) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data['choices'][0]['message']['content']
                    return f"AI-virhe: Status {resp.status}"
        except Exception as e:
            return f"Yhteysvirhe AI-palveluun: {e}"

    @app_commands.command(name="ai_kysy", description="Kysy jotain TeräsBotin tekoälyltä")
    async def kysy_ai(self, interaction: discord.Interaction, kysymys: str):
        await interaction.response.defer()
        vastaus = await self.hanki_ai_vastaus(kysymys)
        
        embed = discord.Embed(title="TeräsBot AI", description=vastaus, color=discord.Color.blue())
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="aseta_raportit", description="Aseta kanava AI-analysoiduille raporteille")
    @app_commands.checks.has_permissions(administrator=True)
    async def aseta_raportit(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        if not self.bot.db:
            return await interaction.response.send_message("❌ Tietokanta ei ole valmis.", ephemeral=True)

        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild.id},
            {"$set": {"report_channel_id": kanava.id}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Raportit ohjattu kanavalle {kanava.mention}", ephemeral=True)

    @app_commands.command(name="raportoi", description="Raportoi sääntörikkomus AI-analyysia varten")
    async def raportoi(self, interaction: discord.Interaction, kayttaja: discord.Member, syy: str):
        await interaction.response.defer(ephemeral=True)
        
        # TURVATARKISTUS: Onko tietokanta ja config olemassa?
        if not self.bot.db:
            return await interaction.followup.send("❌ Tietokanta ei ole valmis.")

        config = await self.bot.config_col.find_one({"guild_id": interaction.guild.id})
        
        # TÄMÄ KORJAA 'NoneType' VIRHEEN
        if not config or "report_channel_id" not in config:
            return await interaction.followup.send("❌ Ylläpito ei ole vielä asettanut raportointikanavaa komennolla `/aseta_raportit`.")

        raportti_kanava = self.bot.get_channel(config["report_channel_id"])
        if not raportti_kanava:
            return await interaction.followup.send("❌ Raportointikanavaa ei löydy. Pyydä ylläpitoa asettamaan se uudelleen.")

        # AI-analyysi raportille
        prompt = f"Analysoi seuraava Discord-raportti: Käyttäjä {kayttaja.name} raportoitu syystä: '{syy}'. Arvioi kiireellisyys asteikolla 1-5 ja anna lyhyt suositus ylläpidolle."
        analyysi = await self.hanki_ai_vastaus(prompt)

        embed = discord.Embed(title="Uusi Raportti (AI Analysoitu)", color=discord.Color.red())
        embed.add_field(name="Raportoitu", value=kayttaja.mention, inline=True)
        embed.add_field(name="Ilmoittaja", value=interaction.user.mention, inline=True)
        embed.add_field(name="Alkuperäinen syy", value=syy, inline=False)
        embed.add_field(name="AI-analyysi & Kiireellisyys", value=analyysi, inline=False)

        await raportti_kanava.send(embed=embed)
        await interaction.followup.send("✅ Raportti lähetetty ja analysoitu ylläpitoa varten.")

async def setup(bot):
    await bot.add_cog(AIToiminnot(bot))
