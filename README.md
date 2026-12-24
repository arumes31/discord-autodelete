<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/banner-dark.svg">
    <img src=".github/assets/banner-light.svg" alt="Discord Autodelete — Remove expired Discord messages from selected channels." width="100%">
  </picture>
</div>

# Discord Autodelete Bot

**Delete non-bot messages older than seven days only in the Discord channels you explicitly allowlist.** The bot can clean channels only where its required Discord permissions are granted. Start with the [published GHCR image](#quick-start-published-ghcr-image).

## Features

-   **Automatic Message Deletion**: Deletes messages older than 7 days without logging message contents.
-   **Channel Iteration**: Shuffles channels to ensure fair processing.
-   **Docker Support**: Easy deployment using Docker and Docker Compose.

## Prerequisites

- Docker and Compose v2 for the published image, or Python 3.14+ and `discord.py` 2.x for local execution.
- A Discord bot token and channel-scoped permissions.

## Setup

### 1. Create a Discord Bot and Get a Token

Follow the official Discord guide to create a bot application and obtain your bot token:
[Discord Bot Documentation](https://discord.com/developers/docs/intro)

### 2. Local source checkout (optional)

Clone this repository only for the local-build or manual path:

```bash
git clone https://github.com/arumes31/discord-autodelete.git
cd discord-autodelete
```

### 3. Configuration

Set your Discord bot token as an environment variable.

**Linux/macOS:**
```bash
export DISCORD_TOKEN="YOUR_BOT_TOKEN_HERE"
```

**Windows (Command Prompt):**
```bash
set "DISCORD_TOKEN=YOUR_BOT_TOKEN_HERE"
```

**Windows (PowerShell):**
```powershell
$env:DISCORD_TOKEN="YOUR_BOT_TOKEN_HERE"
```

Replace `YOUR_BOT_TOKEN_HERE` with your actual bot token.

Set both `DISCORD_ALLOWED_GUILD_IDS` and `DISCORD_ALLOWED_CHANNEL_IDS` to comma-separated numeric Discord IDs. A channel can be cleaned only when **both** its server ID and its channel ID are listed. Use Discord Developer Mode to copy the server and channel IDs. There is no wildcard and no default deletion scope; if either list is empty or invalid, the bot exits before connecting. Existing installations must set both lists before upgrading and restarting.

Additionally, you can optionally configure `LOG_LEVEL` to control logging verbosity (e.g. `DEBUG`, `INFO`, `WARNING`, `ERROR`; default: `INFO`):
```bash
export LOG_LEVEL="INFO"
```

Alternatively, set `DISCORD_TOKEN_FILE` to the path of a file containing the token. When it is
set it takes precedence over `DISCORD_TOKEN`. This works with Docker secrets and keeps the token
out of `docker inspect` output (see below).

### 4. Bot Permissions

The bot does not use any commands. Invite it with only the permissions it needs, and grant them
only in the channels that should be cleaned up:

-   **View Channel**
-   **Read Message History**
-   **Manage Messages**

## Running the Bot

### Quick start: published GHCR image

Use a test server or a single disposable channel first. As soon as this bot starts, it can delete qualifying messages in any channel where it has **Manage Messages**. Do not grant the permission server-wide for a test.

Save this as `docker-compose.yaml` and use an ignored local token file readable by container UID `10001`. Keep it outside version control and grant only the needed read permission. Set `DISCORD_ALLOWED_GUILD_IDS` and `DISCORD_ALLOWED_CHANNEL_IDS` (see [Configuration](#3-configuration)); the bot exits before connecting if either is missing.

```yaml
services:
  discord_bot_worker1:
    image: ghcr.io/arumes31/discord-autodelete:latest
    environment:
      DISCORD_TOKEN_FILE: /run/secrets/discord_token
      DISCORD_ALLOWED_GUILD_IDS: ${DISCORD_ALLOWED_GUILD_IDS:?set the allowed Discord guild IDs}
      DISCORD_ALLOWED_CHANNEL_IDS: ${DISCORD_ALLOWED_CHANNEL_IDS:?set the allowed Discord channel IDs}
    secrets:
      - discord_token
    read_only: true
    tmpfs:
      - /tmp:size=16m,mode=1777
    cap_drop: [ALL]
    security_opt: [no-new-privileges:true]
    restart: unless-stopped

secrets:
  discord_token:
    file: ./secrets/discord_token
```

```sh
docker compose pull
docker compose up -d
docker compose logs --tail=80 discord_bot_worker1
```

The public `latest` alias was verified for Linux AMD64. Pin a checked image digest for reproducibility; do not assume there is a `main` alias or native ARM64 build.

<details>
<summary>Docker run without Compose</summary>

With the same token file and Discord permissions:

```sh
docker run -d --name discord-autodelete --restart unless-stopped \
  --read-only --tmpfs /tmp:size=16m,mode=1777 --cap-drop ALL \
  --security-opt no-new-privileges:true \
  --mount "type=bind,src=$PWD/secrets/discord_token,dst=/run/secrets/discord_token,readonly" \
  -e DISCORD_TOKEN_FILE=/run/secrets/discord_token \
  -e DISCORD_ALLOWED_GUILD_IDS=YOUR_SERVER_ID \
  -e DISCORD_ALLOWED_CHANNEL_IDS=YOUR_CHANNEL_ID \
  ghcr.io/arumes31/discord-autodelete:latest
```

</details>

To build the source rather than use GHCR, clone this repository and use the tracked [local-build Compose file](docker-compose.yaml). It expects the `DISCORD_TOKEN` environment variable; do not run the local-build and registry copies concurrently for the same bot. If using the token environment variable, anyone with access to `docker inspect` can see it. Prefer the file-based examples above.

### Manually

1.  Install the required dependencies:
    ```bash
    pip install -r requirements.txt
    ```
2.  Run the bot:
    ```bash
    python bot.py
    ```

The container runs as a numeric non-root user with a read-only root filesystem and no
Linux capabilities. Rotate the Discord token immediately if it is ever printed, committed,
or exposed through container configuration output.

## Contributing

Feel free to fork the repository, make improvements, and submit pull requests.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
