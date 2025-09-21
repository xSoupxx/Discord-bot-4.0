import os
import discord
from discord.ext import commands, tasks
from discord.utils import get
from datetime import datetime

# === KONFIGURATION ===
GUILD_ID = 1369341782823014541   # Dein Server
CHANNEL_ID = 1369341782823014541 # Kanal für Ankündigungen
ROLE_ID = 1369335766802628628    # Mitgliederrolle

# === DISCORD INTENTS ===
intents = discord.Intents.default()
intents.members = True
intents.message_content = True
intents.reactions = True
intents.guilds = True
intents.messages = True

bot = commands.Bot(command_prefix="!", intents=intents)

announcement_message = None
reacted_users = {}

# === EVENTS ===
@bot.event
async def on_ready():
    print(f"✅ Bot {bot.user} ist online!")
    ct_announcement.start()
    ct_reminder.start()

# === BEFEHL: Testantwort ===
@bot.command()
async def hello(ctx):
    await ctx.send("Hello")

# === BEFEHL: Manuelles Ankündigen ===
@bot.command()
async def announce(ctx):
    now = datetime.now()
    weekday = now.strftime("%A")

    ct_days = {
        "Wednesday": {"hour": 20},
        "Friday": {"hour": 20},
        "Sunday": {"hour": 19}
    }

    if weekday not in ct_days:
        await ctx.send("Heute ist kein regulärer CT-Tag.")
        return

    time = ct_days[weekday]["hour"]
    weekday_de = {"Wednesday": "Mittwoch", "Friday": "Freitag", "Sunday": "Sonntag"}[weekday]
    ct_time = f"{time:02d}:00 Uhr"

    guild = ctx.guild
    channel = ctx.channel
    role = get(guild.roles, id=ROLE_ID)
    members = [m for m in role.members if not m.bot]

    global announcement_message, reacted_users
    reacted_users = {m.id: None for m in members}

    embed = create_ct_embed(weekday_de, ct_time, reacted_users, guild)

    announcement_message = await channel.send(f"{role.mention}", embed=embed)
    await announcement_message.add_reaction("✅")
    await announcement_message.add_reaction("❌")

# === GEPLANTE AUFGABEN ===
@tasks.loop(minutes=1)
async def ct_announcement():
    now = datetime.now()
    weekday = now.strftime("%A")

    ct_days = {
        "Wednesday": {"hour": 20},
        "Friday": {"hour": 20},
        "Sunday": {"hour": 19}
    }

    if weekday in ct_days and now.hour == 12 and now.minute == 0:
        time = ct_days[weekday]["hour"]
        weekday_de = {"Wednesday": "Mittwoch", "Friday": "Freitag", "Sunday": "Sonntag"}[weekday]
        ct_time = f"{time:02d}:00 Uhr"

        guild = bot.get_guild(GUILD_ID)
        channel = guild.get_channel(CHANNEL_ID)
        role = get(guild.roles, id=ROLE_ID)
        members = [m for m in role.members if not m.bot]

        global announcement_message, reacted_users
        reacted_users = {m.id: None for m in members}

        embed = create_ct_embed(weekday_de, ct_time, reacted_users, guild)

        announcement_message = await channel.send(f"{role.mention}", embed=embed)
        await announcement_message.add_reaction("✅")
        await announcement_message.add_reaction("❌")

@tasks.loop(minutes=1)
async def ct_reminder():
    now = datetime.now()
    weekday = now.strftime("%A")

    if weekday in ["Wednesday", "Friday", "Sunday"] and now.hour == 18 and now.minute == 0:
        channel = bot.get_channel(CHANNEL_ID)
        await channel.send("⏰ **Denkt daran euch für das heutige Clubtreffen an- oder abzumelden!**")

# === REAKTIONEN AUSWERTEN ===
@bot.event
async def on_reaction_add(reaction, user):
    global announcement_message, reacted_users
    if user.bot or announcement_message is None or reaction.message.id != announcement_message.id:
        return

    if str(reaction.emoji) in ["✅", "❌"]:
        reacted_users[user.id] = str(reaction.emoji)
        await update_ct_embed(reaction.message.guild)

@bot.event
async def on_reaction_remove(reaction, user):
    global announcement_message, reacted_users
    if user.bot or announcement_message is None or reaction.message.id != announcement_message.id:
        return

    if str(reaction.emoji) in ["✅", "❌"]:
        reacted_users[user.id] = None
        await update_ct_embed(reaction.message.guild)

# === EMBED ERSTELLEN ===
def create_ct_embed(tag, time, user_status, guild):
    def get_names(filter_fn):
        return "\\n".join([guild.get_member(uid).display_name for uid, status in user_status.items() if filter_fn(status)]) or "Niemand"

    angemeldet = get_names(lambda s: s == "✅")
    abgemeldet = get_names(lambda s: s == "❌")
    keine_rueckmeldung = get_names(lambda s: s is None)

    embed = discord.Embed(
        title="🌟 📢 Clubtreffen heute! 🌟",
        description=(
            f"🗓️ **Datum:** {tag}\\n"
            f"🕗 **Zeit:** {time}\\n"
            f"📍 **Treffpunkt:** Ingame – wir reiten gemeinsam los!\\n\\n"
            f"💬 **Was musst du tun?**\\n"
            f"Reagiere auf diese Nachricht:\\n"
            f"✅ Anmelden\\n"
            f"❌ Abmelden\\n\\n"
            f"⏰ **Wichtig:**\\n"
            f"Bitte bis spätestens 18:00 Uhr reagieren, damit wir besser planen können!\\n\\n"
            f"👥 **Teilnehmerliste:**\\n"
            f"✅ **Angemeldet:**\\n{angemeldet}\\n"
            f"❌ **Abgemeldet:**\\n{abgemeldet}\\n"
            f"❓ **Noch keine Rückmeldung:**\\n{keine_rueckmeldung}\\n\\n"
            f"🐎 Wir freuen uns auf ein tolles CT mit euch!\\n"
            f"– Dein Clubteam 💜"
        ),
        color=discord.Color.purple()
    )
    return embed

# === EMBED UPDATEN ===
async def update_ct_embed(guild):
    global announcement_message, reacted_users
    if announcement_message:
        weekday = datetime.now().strftime("%A")
        weekday_de = {"Wednesday": "Mittwoch", "Friday": "Freitag", "Sunday": "Sonntag"}[weekday]
        hour = 20 if weekday in ["Wednesday", "Friday"] else 19
        embed = create_ct_embed(weekday_de, f"{hour:02d}:00 Uhr", reacted_users, guild)
        await announcement_message.edit(embed=embed)

# === START ===
if __name__ == "__main__":
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        raise ValueError("⚠️ Kein DISCORD_TOKEN in den Umgebungsvariablen gefunden!")
    bot.run(token)
