@app_commands.command(name="ohje", description="📖 Näytä TeräsBotin kaikki 47 komentoa")
    async def help_command(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot — Ohjekirja",
            description="Kaikki järjestelmät ovat toiminnassa. Tässä on listaus komennoista kategorioittain.",
            color=0x2d55ff
        )
        
        # Lisätään kategoriat (yhteensä 47 komentoa)
        embed.add_field(name="🛡️ Moderointi (7)", value="`/vankila` `/wanted` `/tyhjenna` `/jaahy` `/banni` `/unban` `/potki`", inline=False)
        
        embed.add_field(name="🎵 Musiikki (8)", value="`/soita` `/pysäytä` `/jono` `/ohita` `/tauko` `/jatka` `/tyhjenna_jono` `/voimakkuus`", inline=False)
        
        embed.add_field(name="📺 Striimit (8)", value="**Twitch:** `/massatwitch` `/twitch_lisaa` `/twitch_lista` `/twitch_tyhjenna` \n**Kick:** `/kick_lisaa` `/kick_lista` `/kick_poista` `/kick_tyhjenna`", inline=False)
        
        embed.add_field(name="🎲 Viihde & Fun (11)", value="`/noppa` `/kolikko` `/rakkausmittari` `/lause` `/läpsäise` `/kasipallo` `/kps` `/siteeraa` `/palvelin_info` `/sää` `/uutiset`", inline=False)
        
        embed.add_field(name="⚙️ Järjestelmä & AI (9)", value="`/force_sync` `/bot_restart` `/tikettipaneeli` `/tunnustus` `/kysely` `/tiivistä` `/kysy` `/bot_info` `/lokit_tila`", inline=False)
        
        embed.add_field(name="🛠️ Asetukset (4)", value="`/aseta_kysymyskanava` `/aseta_tervetulokanava` `/aseta_lokikanava` `/aseta_twitchkanava`", inline=False)

        embed.set_footer(text="TeräsBot 2026 • Synkronoituja komentoja: 47")
        await interaction.response.send_message(embed=embed)
