import discord
from discord.ext import commands, tasks
import os
from flask import Flask
import threading

# --- ASETUKSET ---
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
TARGET_ROLE_NAME = "Striimaajat"  # Rooli, jota botti vahtii
PING_ROLE_NAME = "jäsen"          # Rooli, jota botti pingaa ilmoituksessa
TARGET_CHANNEL_NAME = "livessä"    # Kanava, jonne ilmoitukset lähetetään

# Botin alustus - Muista kytkeä Developer Portalista: Presence ja Members Intent!
intents = discord.Intents.default()
intents.message_content = True
intents.members = True      
intents.presences = True    
bot = commands.Bot(command_prefix="!", intents=intents)

# Sanakirja, joka muistaa lähetyt viestit: { "user_id": viesti_id }
active_streams = {}

# Flask-palvelin pitämään botti käynnissä (Render/Uptime-keepalive)
app = Flask(__name__)
@app.route('/')
def home(): return "Striimivahti thumbnail-tuella ja jäsen-pingillä on päällä!"

def run_flask():
    app.run(host='0.0.0.0', port=int(os.getenv("PORT", 8080)))

# --- KOMENNOT ---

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

    if bot.user.avatar:
        embed.set_thumbnail(url=bot.user.avatar.url)
    embed.set_footer(text="TeräsBot – Automaattinen striimivahti")
    
    await ctx.send(embed=embed)

@bot.command()
async def lista(ctx):
    """Näyttää listan parhaillaan livenä olevista Striimaajat-roolilaisista."""
    if not active_streams:
        return await ctx.send("⚪ Tällä hetkellä kukaan ei ole livenä.")
    
    teksti = ""
    for user_id in active_streams:
        member = ctx.guild.get_member(user_id)
        if member:
            teksti += f"🟣 {member.mention} on livenä!\n"
    
    embed = discord.Embed(title="Nyt livenä", description=teksti, color=discord.Color.purple())
    await ctx.send(embed=embed)

# --- AUTOMAATIO-LOGIIKKA ---

@tasks.loop(seconds=30)
async def stream_check_loop():
    for guild in bot.guilds:
        # Haetaan tarvittavat roolit ja kanava
        watch_role = discord.utils.get(guild.roles, name=TARGET_ROLE_NAME)
        ping_role = discord.utils.get(guild.roles, name=PING_ROLE_NAME)
        channel = discord.utils.get(guild.text_channels, name=TARGET_CHANNEL_NAME)

        if not watch_role or not channel:
            continue

        # Käydään läpi kaikki, joilla on seurattava rooli (Striimaajat)
        for member in watch_role.members:
            stream_activity = None
            for activity in member.activities:
                if isinstance(activity, discord.Streaming):
                    stream_activity = activity
                    break
            
            user_key = member.id

            # 1. JOS KÄYTTÄJÄ ALOITTI STRIIMIN
            if stream_activity and user_key not in active_streams:
                embed = discord.Embed(
                    title=stream_activity.name,
                    url=stream_activity.url,
                    color=discord.Color.purple()
                )
                embed.set_author(name=f"{member.display_name} on nyt livenä!", icon_url=member.display_avatar.url)
                embed.add_field(name="Peli", value=stream_activity.game or "Ei määritelty", inline=True)
                
                # --- THUMBNAIL LOGIIKKA ---
                if stream_activity.assets:
                    large_image = stream_activity.assets.get('large_image')
                    if large_image:
                        if large_image.startswith("twitch:"):
                            twitch_user = large_image.replace("twitch:", "")
                            thumb_url = f"https://static-cdn.jtvnw.net/previews-ttv/live_user_{twitch_user}-1280x720.jpg"
                            embed.set_image(url=thumb_url)
                        else:
                            embed.set_image(url=large_image)

                embed.set_footer(text="Ilmoitus poistetaan automaattisesti striimin päätyttyä.")
                
                try:
                    # Määritetään pingattava sisältö
                    content_ping = ping_role.mention if ping_role else "@everyone"
                    
                    sent_msg = await channel.send(content=f"{content_ping} – {member.mention} aloitti striimin!", embed=embed)
                    active_streams[user_key] = sent_msg.id
                    print(f"✅ Ilmoitus lähetetty: {member.display_name} (Ping: {PING_ROLE_NAME})")
                except Exception as e:
                    print(f"❌ Virhe viestin lähetyksessä: {e}")

            # 2. JOS KÄYTTÄJÄ LOPETTI STRIIMIN
            elif not stream_activity and user_key in active_streams:
                try:
                    msg_id = active_streams.pop(user_key)
                    old_msg = await channel.fetch_message(msg_id)
                    await old_msg.delete()
                    print(f"🧹 Ilmoitus poistettu: {member.display_name} lopetti.")
                except Exception as e:
                    # Viesti saattaa olla jo poistettu manuaalisesti
                    if user_key in active_streams: 
                        active_streams.pop(user_key, None)
                    print(f"ℹ️ Viestiä ei voitu poistaa (ehkä jo poistettu): {e}")

# --- TAPAHTUMAT ---

@bot.event
async def on_ready():
    print(f"---")
    print(f"✅ Botti: {bot.user.name}")
    print(f"⚙️ Seurataan roolia: {TARGET_ROLE_NAME}")
    print(f"⚙️ Pingataan roolia: {PING_ROLE_NAME}")
    print(f"⚙️ Kanava: {TARGET_CHANNEL_NAME}")
    print(f"---")
    if not stream_check_loop.is_running():
        stream_check_loop.start()

# --- KÄYNNISTYS ---
if __name__ == "__main__":
    threading.Thread(target=run_flask, daemon=True).start()
    bot.run(DISCORD_TOKEN)
