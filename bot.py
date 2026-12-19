"""Discord bot that removes messages older than the configured retention period."""

from __future__ import annotations

import asyncio
import datetime as dt
import logging
import os
import random
import re
from dataclasses import dataclass
from pathlib import Path

import discord
from discord.ext import tasks

LOG = logging.getLogger("discord-autodelete")
RETENTION_DAYS = 7
MAX_SNOWFLAKE = (1 << 64) - 1
GUILD_IDS_ENV = "DISCORD_ALLOWED_GUILD_IDS"
CHANNEL_IDS_ENV = "DISCORD_ALLOWED_CHANNEL_IDS"


@dataclass(frozen=True)
class DeletionScope:
    guild_ids: frozenset[int]
    channel_ids: frozenset[int]

    def includes(self, channel: discord.TextChannel) -> bool:
        return channel.guild.id in self.guild_ids and channel.id in self.channel_ids


deletion_scope: DeletionScope | None = None


def parse_snowflakes(environment_name: str) -> frozenset[int]:
    """Accept only a nonempty comma-separated list of valid unsigned IDs."""
    raw = os.getenv(environment_name, "")
    values = raw.split(",")
    ids = set()
    for value in values:
        value = value.strip()
        if not re.fullmatch(r"[1-9][0-9]{0,19}", value):
            raise SystemExit(f"{environment_name} must contain comma-separated positive Discord IDs")
        identifier = int(value)
        if identifier > MAX_SNOWFLAKE:
            raise SystemExit(f"{environment_name} contains an out-of-range Discord ID")
        ids.add(identifier)
    return frozenset(ids)


def load_deletion_scope() -> DeletionScope:
    return DeletionScope(parse_snowflakes(GUILD_IDS_ENV), parse_snowflakes(CHANNEL_IDS_ENV))

intents = discord.Intents.default()
# A plain client is enough: the bot exposes no commands, so no prefix parser is registered.
bot = discord.Client(intents=intents)


def utcnow() -> dt.datetime:
    """Return an aware UTC timestamp compatible with discord.py 2.x."""

    return dt.datetime.now(dt.UTC)


async def delete_old_messages_in_channel(channel: discord.TextChannel) -> int:
    """Delete non-bot messages older than the retention period from one channel."""

    # Enforce the scope at the destructive operation, not just during discovery.
    if deletion_scope is None or not deletion_scope.includes(channel):
        return 0

    deleted = 0
    cutoff = utcnow() - dt.timedelta(days=RETENTION_DAYS)
    LOG.info("fetching expired messages", extra={"channel_id": channel.id})

    try:
        async for message in channel.history(limit=None, before=cutoff):
            if message.author == bot.user:
                continue

            await message.delete()
            deleted += 1
            # Message content and author details are intentionally not logged.
            LOG.info(
                "deleted expired message",
                extra={"channel_id": channel.id, "message_id": message.id},
            )
            await asyncio.sleep(1)
    except discord.Forbidden:
        LOG.warning("missing permission to delete messages", extra={"channel_id": channel.id})
    except discord.HTTPException:
        LOG.exception("Discord API error while deleting messages", extra={"channel_id": channel.id})

    return deleted


@tasks.loop(minutes=5)
async def delete_old_messages() -> None:
    """Process text channels in randomized order to avoid persistent starvation."""

    if deletion_scope is None:
        return
    channels = list(bot.get_all_channels())
    random.SystemRandom().shuffle(channels)
    for channel in channels:
        if isinstance(channel, discord.TextChannel):
            await delete_old_messages_in_channel(channel)


@delete_old_messages.before_loop
async def before_delete_loop() -> None:
    await bot.wait_until_ready()


@bot.event
async def on_ready() -> None:
    LOG.info("bot connected", extra={"bot_user_id": getattr(bot.user, "id", None)})
    if deletion_scope is not None and not delete_old_messages.is_running():
        delete_old_messages.start()


def load_token() -> str:
    """Read the bot token from DISCORD_TOKEN_FILE (e.g. a Docker secret) or DISCORD_TOKEN."""

    token_file = os.getenv("DISCORD_TOKEN_FILE")
    if token_file:
        try:
            token = Path(token_file).read_text(encoding="utf-8").strip()
        except OSError as exc:
            raise SystemExit(f"cannot read DISCORD_TOKEN_FILE: {exc.strerror}") from None
        if not token:
            raise SystemExit("DISCORD_TOKEN_FILE is empty")
        return token

    token = os.getenv("DISCORD_TOKEN")
    if not token:
        raise SystemExit("DISCORD_TOKEN or DISCORD_TOKEN_FILE is required")
    return token


def main() -> None:
    global deletion_scope

    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    token = load_token()
    deletion_scope = load_deletion_scope()
    bot.run(token, log_handler=None)


if __name__ == "__main__":
    main()
