from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import pytest

import bot


@pytest.fixture
def allow_channel(monkeypatch):
    guild = SimpleNamespace(id=20)
    monkeypatch.setattr(bot, "deletion_scope", bot.DeletionScope(frozenset({20}), frozenset({10})))
    return guild


class AsyncMessages:
    def __init__(self, messages):
        self._messages = messages

    def __aiter__(self):
        return self

    async def __anext__(self):
        if not self._messages:
            raise StopAsyncIteration
        return self._messages.pop(0)


@pytest.mark.asyncio
async def test_delete_old_messages_skips_bot_and_redacts_content(allow_channel):
    own_message = SimpleNamespace(author=bot.bot.user, delete=AsyncMock(), id=1)
    other_message = SimpleNamespace(
        author=object(), delete=AsyncMock(), id=2, content="must-not-be-logged"
    )
    channel = SimpleNamespace(
        id=10,
        guild=allow_channel,
        history=lambda **_: AsyncMessages([own_message, other_message]),
    )

    with patch.object(bot.asyncio, "sleep", new=AsyncMock()):
        deleted = await bot.delete_old_messages_in_channel(channel)

    assert deleted == 1
    own_message.delete.assert_not_awaited()
    other_message.delete.assert_awaited_once()


@pytest.mark.asyncio
async def test_delete_old_messages_handles_forbidden(allow_channel):
    response = SimpleNamespace(status=403, reason="Forbidden")
    forbidden = bot.discord.Forbidden(response, "denied")
    message = SimpleNamespace(
        author=object(), delete=AsyncMock(side_effect=forbidden), id=2
    )
    channel = SimpleNamespace(id=10, guild=allow_channel, history=lambda **_: AsyncMessages([message]))

    assert await bot.delete_old_messages_in_channel(channel) == 0


def test_main_requires_token(monkeypatch):
    monkeypatch.delenv("DISCORD_TOKEN", raising=False)
    monkeypatch.delenv("DISCORD_TOKEN_FILE", raising=False)
    with pytest.raises(SystemExit, match="DISCORD_TOKEN or DISCORD_TOKEN_FILE is required"):
        bot.main()


def test_load_token_prefers_file(monkeypatch, tmp_path):
    secret = tmp_path / "discord_token"
    secret.write_text("file-token\n", encoding="utf-8")
    monkeypatch.setenv("DISCORD_TOKEN", "env-token")
    monkeypatch.setenv("DISCORD_TOKEN_FILE", str(secret))

    assert bot.load_token() == "file-token"


def test_load_token_from_env(monkeypatch):
    monkeypatch.delenv("DISCORD_TOKEN_FILE", raising=False)
    monkeypatch.setenv("DISCORD_TOKEN", "env-token")

    assert bot.load_token() == "env-token"


@pytest.mark.parametrize("content", [None, "  \n"])
def test_load_token_rejects_missing_or_empty_file(monkeypatch, tmp_path, content):
    secret = tmp_path / "discord_token"
    if content is not None:
        secret.write_text(content, encoding="utf-8")
    monkeypatch.setenv("DISCORD_TOKEN", "env-token")
    monkeypatch.setenv("DISCORD_TOKEN_FILE", str(secret))

    with pytest.raises(SystemExit, match="DISCORD_TOKEN_FILE"):
        bot.load_token()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("scope", "guild_id", "channel_id"),
    [
        (None, 20, 10),
        (bot.DeletionScope(frozenset({20}), frozenset({10})), 21, 10),
        (bot.DeletionScope(frozenset({20}), frozenset({10})), 20, 11),
    ],
)
async def test_unlisted_channel_never_reads_or_deletes_history(monkeypatch, scope, guild_id, channel_id):
    monkeypatch.setattr(bot, "deletion_scope", scope)
    channel = SimpleNamespace(id=channel_id, guild=SimpleNamespace(id=guild_id), history=Mock())

    assert await bot.delete_old_messages_in_channel(channel) == 0
    channel.history.assert_not_called()


def test_load_deletion_scope_accepts_distinct_id_lists(monkeypatch):
    monkeypatch.setenv(bot.GUILD_IDS_ENV, " 20, 30 ")
    monkeypatch.setenv(bot.CHANNEL_IDS_ENV, "10,11,10")
    assert bot.load_deletion_scope() == bot.DeletionScope(frozenset({20, 30}), frozenset({10, 11}))


@pytest.mark.parametrize("invalid", [None, "", "0", "1,", "1,nope", "18446744073709551616", "１２"])
@pytest.mark.parametrize("environment_name", [bot.GUILD_IDS_ENV, bot.CHANNEL_IDS_ENV])
def test_main_invalid_or_missing_scope_does_not_connect(monkeypatch, invalid, environment_name):
    monkeypatch.delenv("DISCORD_TOKEN_FILE", raising=False)
    monkeypatch.setenv("DISCORD_TOKEN", "local-test-placeholder")
    monkeypatch.setenv(bot.GUILD_IDS_ENV, "20")
    monkeypatch.setenv(bot.CHANNEL_IDS_ENV, "10")
    if invalid is None:
        monkeypatch.delenv(environment_name)
    else:
        monkeypatch.setenv(environment_name, invalid)
    connect = Mock()
    monkeypatch.setattr(bot.bot, "run", connect)

    with pytest.raises(SystemExit, match=environment_name):
        bot.main()
    connect.assert_not_called()
