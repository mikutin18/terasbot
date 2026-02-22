@bot.command()
async def ohje(ctx):
    embed = discord.Embed(
        title="📢 TeräsBot – Striimivahdin Ohjeet", 
        description="Botti seuraa automaattisesti palvelimen striimaajia ja ilmoittaa heistä tällä kanavalla.",
        color=discord.Color.blue()
    )

    embed.add_field(
        name="🎮 Striimaajille", 
        value="1️⃣ **Yhdistä tilit:** Varmista, että Twitch/YouTube on yhdistetty Discordiin (Asetukset -> Yhteydet).\n"
              "2️⃣ **Status päälle:** Pidä 'Streaming'-tila näkyvissä Discord-profiilissasi.\n"
              "3️⃣ **Rooli:** Kun sinulla on **Striimaajat**-rooli, botti hoitaa ilmoitukset puolestasi.", 
        inline=False
    )

    embed.add_field(
        name="🔔 Ilmoitukset", 
        value="Botti pingaa **@jäsen** -roolin aina, kun uusi striimi alkaa.\n"
              "🗑️ **Automaattinen siivous:** Ilmoitusviesti poistetaan kanavalta heti, kun striimi päättyy.", 
        inline=False
    )

    embed.add_field(
        name="⚙️ Komennot", 
        value="`!lista` - Näyttää ketkä ovat tällä hetkellä livenä.\n"
              "`!ohje`  - Näyttää tämän ohjeen.", 
        inline=False
    )

    embed.set_thumbnail(url=bot.user.avatar.url if bot.user.avatar else None)
    embed.set_footer(text="TeräsBot – Automaattinen striimivahti")
    
    await ctx.send(embed=embed)
