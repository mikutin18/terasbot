@app_commands.command(name="bot_ohje", description="📖 Näytä listaus kaikista 44 komennosta")
    async def help_command(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 TeräsBot — Täydellinen Ohjekirja",
            description="Tässä on listaus kaikista aktiivisista komennoista ja niiden toiminnoista.\nTeräsBot 2026 • Kaikki järjestelmät OK",
            color=0x2d55ff
        )

        embed.add_field(
            name="🛡️ Moderointi", 
            value="`/tyhjenna` `/jaahy` `/potki` `/banni` `/unban` `/vankila` `/wanted`", 
            inline=False
        )
        
        embed.add_field(
            name="🎵 Musiikki", 
            value="`/soita` `/pysäytä` `/jono` `/ohita` `/tauko` `/jatka` `/tyhjenna_jono` `/voimakkuus`", 
            inline=False
        )
        
        embed.add_field(
            name="📺 Striimit (Twitch & Kick)", 
            value="`/massatwitch` `/twitch_lisaa` `/twitch_lista` `/twitch_tyhjenna` `/kick_lisaa` `/kick_lista` `/kick_poista` `/kick_tyhjenna`", 
            inline=False
        )
        
        embed.add_field(
            name="🎲 Viihde & Fun", 
            value="`/noppa` `/kolikko` `/rakkausmittari` `/lause` `/läpsäise` `/kasipallo` `/kps` `/siteeraa` `/palvelin_info` `/sää` `/uutiset`", 
            inline=False
        )
        
        embed.add_field(
            name="⚙️ Järjestelmä & Hallinta", 
            value="`/bot_ohje` `/force_sync` `/bot_restart` `/tikettipaneeli` `/tunnustus` `/kysely` `/tiivistä` (AI)", 
            inline=False
        )

        embed.add_field(
            name="🛠️ Asetukset (Vain Admin)", 
            value="`/aseta_kysymyskanava` `/aseta_tervetulokanava` `/aseta_lokikanava` `/aseta_twitchkanava` `/kick_lisaa` `/kick_poista` `/kick_lista`", 
            inline=False
        )

        embed.set_footer(text="Kaikki 44 komentoa ovat rekisteröity ja käyttövalmiina!")
        
        await interaction.response.send_message(embed=embed)
