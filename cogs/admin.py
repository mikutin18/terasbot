@app_commands.command(name="ohje", description="📖 Näytä TeräsBotin käyttöohjeet")
    async def ohje(self, interaction: discord.Interaction):
        """Tulostaa selkeän ohjeen botin kaikista toiminnoista."""
        embed = discord.Embed(
            title="🤖 TeräsBot — Käyttöohjeet",
            description="Tässä on kooste kaikista saatavilla olevista komennoista ja niiden tarkoituksista.",
            color=0x2d55ff
        )

        # Hallintaosio
        embed.add_field(
            name="⚙️ Ylläpito (Vain Adminit)",
            value=(
                "`/synkkaa` - Päivittää uudet komennot Discordiin.\n"
                "`/restart` - Käynnistää botin prosessin uudelleen.\n"
                "`/aseta_twitchkanava` - Valitsee kanavan live-ilmoituksille."
            ),
            inline=False
        )

        # Twitch-osio
        embed.add_field(
            name="💜 Twitch-seuranta",
            value=(
                "`/twitch_lisaa <nimi>` - Lisää yksittäisen striimaajan.\n"
                "`/massatwitch <rooli>` - Lisää koko roolin (antaa raportin virheistä).\n"
                "`/twitch_lista` - Näyttää kaikki seurattavat kanavat.\n"
                "`/twitch_poista <nimi>` - Poistaa yksittäisen seurannan.\n"
                "`/twitch_tyhjennä` - **Tyhjentää koko listan kerralla.**"
            ),
            inline=False
        )

        # Musiikki ja viihde
        embed.add_field(
            name="🎵 Musiikki & Viihde",
            value=(
                "`/soita <linkki/haku>` - Toistaa musiikkia äänikanavalla.\n"
                "`/kick_lista` - Näyttää seurattavat Kick-kanavat."
            ),
            inline=False
        )

        embed.set_footer(text="TeräsBot 2026 • Kaikki järjestelmät toiminnassa")
        await interaction.response.send_message(embed=embed)
