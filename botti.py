import discord
from discord.ext import commands, tasks
import os
from flask import Flask
import threading

# --- ASETUKSET ---
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
TARGET_ROLE_NAME = "jäsen"
TARGET_CHANNEL_NAME = "livessä"

# Botin alustus - Muista kytkeä Developer Portalista: Presence ja Members Intent!
intents = discord.Intents.default()
intents.message_content = True
intents.members = True      
intents.presences = True    
bot = commands.Bot(command_prefix="!", intents=intents)

# Sanakirja, joka muistaa lähetyt viestit: { "user_id": viesti_id }
active_streams = {}

# Flask-palvelin pitämään botti käynnissä
app = Flask(__name__)
@app.route('/')
def home(): return "Striimivahti thumbnail-tuella on päällä!"

def run_flask():
    app.run(host='0.0.0.0', port=int(os.getenv("PORT", 8080)))

# --- AUTOMAATIO-LOGIIKKA ---

@tasks.loop(seconds=30)
async def stream_check_loop():
    for guild in bot.guilds:
        role = discord.utils.get(guild.roles, name=TARGET_ROLE_NAME)
        channel = discord.utils.get(guild.text_channels, name=TARGET_CHANNEL_NAME)

        if not role or not channel:
            continue

        # Käydään läpi kaikki, joilla on rooli
        for member in role.members:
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
                
                # --- THUMBNAIL LOGIIKKA ALKAA ---
                # Yritetään hakea striimin kuva (thumbnail)
                if stream_activity.assets:
                    large_image = stream_activity.assets.get('large_image')
                    if large_image:
                        # Jos kuva tulee Twitchistä, se on muodossa 'twitch:käyttäjänimi'
                        if large_image.startswith("twitch:"):
                            twitch_user = large_image.replace("twitch:", "")
                            # Muunnetaan Twitch-tunnus toimivaksi kuvalinkiksi
                            thumb_url = f"https://static-cdn.jtvnw.net/previews-ttv/live_user_{twitch_user}-1280x720.jpg"
                            embed.set_image(url=thumb_url)
                        else:
                            # Muut alustat (esim. YouTube)
                            embed.set_image(url=large_image)
                # --- THUMBNAIL LOGIIKKA LOPPUU ---

                embed.set_footer(text="Ilmoitus poistetaan automaattisesti striimin päätyttyä.")
                
                try:
                    sent_msg = await channel.send(content=f"{role.mention} – {member.mention} aloitti striimin!", embed=embed)
                    active_streams[user_key] = sent_msg.id
                    print(f"✅ Ilmoitus lähetetty kuvalla: {member.display_name}")
                except Exception as e:
                    print(f"❌ Virhe viestin lähetyksessä: {e}")

            # 2. JOS KÄYTTÄJÄ LOPETTI STRIIMIN
            elif not stream_activity and user_key in active_streams:
                try:
                    msg_id = active_streams.pop(user_key)
                    old_msg = await channel.fetch_message(msg_id)
                    await old_msg.delete()
                    print(f"🧹 Ilmoitus poistettu: {member.display_name} lopetti striimin.")
                except Exception as e:
                    print(f"❌ Virhe viestin poistossa (ehkä poistettu jo käsin): {e}")

# --- TAPAHTUMAT ---

@bot.event
async def on_ready():
    print(f"---")
    print(f"✅ Botti: {bot.user.name}")
    print(f"⚙️ Seurataan roolia: {TARGET_ROLE_NAME}")
    print(f"⚙️ Kanava: {TARGET_CHANNEL_NAME}")
    print(f"---")
    if not stream_check_loop.is_running():
        stream_check_loop.start()

# --- KÄYNNISTYS ---
if __name__ == "__main__":
    threading.Thread(target=run_flask, daemon=True).start()
    bot.run(DISCORD_TOKEN)
