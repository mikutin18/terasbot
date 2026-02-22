@bot.command()
async def ohje(ctx):
    embed = discord.Embed(
        title="📢 TeräsBot – Striimivahdin Ohjeet", 
        description="Botti seuraa automaattisesti palvelimen striimaajia ja ilmoittaa heistä tällä kanavalla.",
        color=discord.Color.blue()
    )

    embed.add_field(
        name="🎮 Striimaajille", 
        value="1. Varmista, että olet yhdistänyt Twitch-tilisi Discordiin.\n"
              "2. Pidä Discordissa 'Streaming'-tila päällä.\n"
              "3. Kun sinulla on **Striimaajat**-rooli, ilmoitus ilmestyy automaattisesti.", 
        inline=False
    )

    embed.add_field(
        name="🔔 Ilmoitukset", 
        value="Botti pingaa **@jäsen** -roolin aina, kun uusi striimi alkaa.\n"
              "Ilmoitusviesti poistetaan kanavalta automaattisesti, kun striimi päättyy.", 
        inline=False
    )

    embed.add_field(
        name="⚙️ Hallinta", 
        value="`!lista` - Näyttää ketkä ovat tällä hetkellä livenä.\n"
              "`!ohje` - Näyttää tämän viestin.", 
        inline=False
    )

    embed.set_footer(text="TeräsBot – Aina valppaana.")
    await ctx.send(embed=embed)
