import discord
from discord import app_commands
from discord.ext import commands

class Yhteisö(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # --- ANONYYMIT TUNNUSTUKSET ---
    @app_commands.command(name="tunnustus", description="🕵️ Lähetä anonyymi tunnustus")
    @app_commands.describe(viesti="Mitä haluat tunnustaa anonyymisti?")
    async def confess(self, interaction: discord.Interaction, viesti: str):
        """Lähettää viestin ilman lähettäjän nimeä."""
        # Haetaan mahdollinen tunnustus-kanava tai käytetään nykyistä
        conf = await self.bot.config_col.find_one({"guild_id": interaction.guild_id})
        target_ch_id = conf.get("confession_channel") if conf else None
        target_ch = self.bot.get_channel(int(target_ch_id)) if target_ch_id else interaction.channel

        embed = discord.Embed(
            title="🕵️ Anonyymi tunnustus",
            description=viesti,
            color=0x34495e,
            timestamp=discord.utils.utcnow()
        )
        embed.set_footer(text="Käytä /tunnustus lähettääksesi omasi")
        
        try:
            await target_ch.send(embed=embed)
            await interaction.response.send_message("🕵️ Tunnustuksesi on lähetetty onnistuneesti.", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("❌ Minulla ei ole oikeuksia lähettää viestiä kyseiselle kanavalle.", ephemeral=True)

    # --- MONIPUOLINEN KYSELY ---
    @app_commands.command(name="kysely", description="📊 Luo kysely (erota vaihtoehdot pilkulla)")
    @app_commands.describe(kysymys="Kysymys tai aihe", vaihtoehdot="Erota vaihtoehdot pilkulla (esim. Kyllä, Ei, Ehkä)")
    async def poll(self, interaction: discord.Interaction, kysymys: str, vaihtoehdot: str = None):
        """Luo kyselyn joko Kyllä/Ei -pohjalla tai omilla vaihtoehdoilla."""
        
        if not vaihtoehdot:
            # Perinteinen Kyllä/Ei
            embed = discord.Embed(title="📊 Kysely", description=kysymys, color=0x9b59b6)
            embed.set_footer(text=f"Kyselyn aloitti: {interaction.user.display_name}")
            await interaction.response.send_message(embed=embed)
            
            viesti = await interaction.original_response()
            await viesti.add_reaction("✅")
            await viesti.add_reaction("❌")
        else:
            # Listapohjainen kysely
            v_lista = [v.strip() for v in vaihtoehdot.split(",")]
            if len(v_lista) > 10:
                return await interaction.response.send_message("❌ Voit asettaa enintään 10 vaihtoehtoa.", ephemeral=True)
            
            emojit = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
            kuvaus = ""
            for i, v in enumerate(v_lista):
                kuvaus += f"{emojit[i]} {v}\n"
            
            embed = discord.Embed(title=f"📊 {kysymys}", description=kuvaus, color=0x9b59b6)
            embed.set_footer(text=f"Kyselyn aloitti: {interaction.user.display_name}")
            
            await interaction.response.send_message(embed=embed)
            viesti = await interaction.original_response()
            
            for i in range(len(v_lista)):
                await viesti.add_reaction(emojit[i])

    # --- ASETUKSET ---
    @app_commands.command(name="aseta_tunnustus_kanava", description="📍 Aseta kanava tunnustuksille")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_confession_ch(self, interaction: discord.Interaction, kanava: discord.TextChannel):
        await self.bot.config_col.update_one(
            {"guild_id": interaction.guild_id},
            {"$set": {"confession_channel": str(kanava.id)}},
            upsert=True
        )
        await interaction.response.send_message(f"✅ Tunnustukset ohjattu kanavalle: {kanava.mention}")

async def setup(bot):
    await bot.add_cog(Yhteisö(bot))
