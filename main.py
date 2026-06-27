import discord
import os
import alive
import asyncio
import datetime
import time
import logging
from discord.ext import tasks

# ══════════════════════════════════════════════════════════════
#  CONFIGURATION — edit these values to customise your status
# ══════════════════════════════════════════════════════════════

APPLICATION_ID = 1519964848467873812        # Discord Developer App ID

ACTIVITY_TYPE  = "streaming"                # streaming | playing | watching | listening
STREAM_URL     = "https://twitch.tv/termux" # Required for the purple Live badge
STATUS_NAME    = "Termux"                   # Bold title on the status card

DETAILS        = "Coding in terminal"       # Line 1
STATE          = "Termux - Terminal Emulator"  # Line 2

LARGE_TEXT     = "Eyad is modifying the code"             # Tooltip shown on image hover
SMALL_IMAGE    = ""                         # Leave blank if no small icon
SMALL_TEXT     = ""

CHECK_INTERVAL = 60                         # Seconds between presence refreshes

# ══════════════════════════════════════════════════════════════

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

# Recorded once at startup — drives the green elapsed timer
_START_DT = datetime.datetime.fromtimestamp(int(time.time()), tz=datetime.timezone.utc)

TYPE_MAP = {
    "streaming": discord.ActivityType.streaming,
    "playing":   discord.ActivityType.playing,
    "watching":  discord.ActivityType.watching,
    "listening": discord.ActivityType.listening,
}

# Filled at runtime after Discord proxies the image; falls back to asset key
_large_image_url: str = "1000029619yo"


def build_activity() -> discord.Activity:
    return discord.Activity(
        application_id = APPLICATION_ID,
        type           = TYPE_MAP[ACTIVITY_TYPE],
        name           = STATUS_NAME,
        url            = STREAM_URL if ACTIVITY_TYPE == "streaming" else None,
        details        = DETAILS,
        state          = STATE,
        timestamps     = discord.ActivityTimestamps(start=_START_DT),
        assets         = discord.ActivityAssets(
            large_image = _large_image_url,
            large_text  = LARGE_TEXT,
            small_image = SMALL_IMAGE or None,
            small_text  = SMALL_TEXT or None,
        ),
    )


client = discord.Client()


@client.event
async def on_ready():
    global _large_image_url

    log.info(f"Logged in as : {client.user}")
    log.info(f"Application  : {APPLICATION_ID}")

    # Proxy the hosted image through Discord's CDN so it displays in rich presence
    domain = os.environ.get("APP_DOMAIN") or os.environ.get("REPLIT_DEV_DOMAIN", "")
    if domain:
        external_url = f"https://{domain}/static/termux_logo.png"
        try:
            proxied = await client.proxy_external_application_assets(
                APPLICATION_ID, external_url
            )
            if proxied:
                _large_image_url = proxied[0]
                log.info(f"Image CDN URL : {_large_image_url}")
        except Exception as exc:
            log.warning(f"Image proxy failed ({exc}) — using asset key fallback.")

    await client.change_presence(activity=build_activity())
    log.info("Presence applied:")
    log.info(f"  details : {DETAILS}")
    log.info(f"  state   : {STATE}")
    log.info(f"  image   : {_large_image_url}")
    log.info(f"  timer   : {_START_DT.isoformat()}")

    if not health_check.is_running():
        health_check.start()


@client.event
async def on_resumed():
    log.info("Session resumed — re-applying presence...")
    await client.change_presence(activity=build_activity())


@client.event
async def on_disconnect():
    log.warning("Disconnected from Discord.")


@tasks.loop(seconds=CHECK_INTERVAL)
async def health_check():
    if client.is_closed() or not client.is_ready():
        log.warning("Health check: client not ready, skipping.")
        return
    try:
        await client.change_presence(activity=build_activity())
        elapsed = int(time.time()) - int(_START_DT.timestamp())
        log.info(f"Health check OK — uptime {elapsed}s")
    except Exception as exc:
        log.error(f"Health check failed: {exc}")


@health_check.before_loop
async def before_health_check():
    await client.wait_until_ready()


# ── Keep-alive web server (port 5000) ──────────────────────────
alive.alive()

token = os.getenv("TOKEN")
if not token:
    raise RuntimeError("TOKEN environment variable is not set. Add it in the Secrets panel.")


async def main():
    async with client:
        await client.start(token)


log.info("Starting Termux rich presence bot...")
asyncio.run(main())
