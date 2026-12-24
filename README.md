# Discord Autodelete Bot

This is a simple Discord bot designed to automatically delete messages older than 7 days only from explicitly allowlisted text channels in explicitly allowlisted Discord servers. This helps in maintaining server hygiene and managing message clutter.

## Features

-   **Automatic Message Deletion**: Deletes messages older than 7 days without logging message contents.
-   **Channel Iteration**: Shuffles channels to ensure fair processing.
-   **Docker Support**: Easy deployment using Docker and Docker Compose.

## Prerequisites

-   Python 3.14+
-   `discord.py` 2.x
-   A Discord Bot Token

## Setup

### 1. Create a Discord Bot and Get a Token

Follow the official Discord guide to create a bot application and obtain your bot token:
[Discord Bot Documentation](https://discord.com/developers/docs/intro)

### 2. Installation

Clone this repository:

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
set DISCORD_TOKEN="YOUR_BOT_TOKEN_HERE"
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

### Using Docker Compose (Recommended)

Ensure you have Docker and Docker Compose installed.

1.  Create a `.env` file in the project root with your token and the two allowlists (replace the example IDs):
    ```
      DISCORD_TOKEN=YOUR_BOT_TOKEN_HERE
      DISCORD_ALLOWED_GUILD_IDS=YOUR_SERVER_ID
      DISCORD_ALLOWED_CHANNEL_IDS=YOUR_FIRST_CHANNEL_ID,YOUR_SECOND_CHANNEL_ID
    ```
2.  Run the bot using Docker Compose:
    ```bash
    docker-compose up --build -d
    ```
    This will build the Docker image and start the bot in detached mode.

#### Using a Docker secret instead of an environment variable

Environment variables are visible to anyone who can run `docker inspect` on the host. To pass
the token as a file instead, store it in `./secrets/discord_token` (ignored by git) and replace
the `environment` block in `docker-compose.yaml` with:

```yaml
services:
  discord_bot_worker1:
    environment:
      DISCORD_TOKEN_FILE: /run/secrets/discord_token
      DISCORD_ALLOWED_GUILD_IDS: ${DISCORD_ALLOWED_GUILD_IDS:?set the allowed Discord guild IDs}
      DISCORD_ALLOWED_CHANNEL_IDS: ${DISCORD_ALLOWED_CHANNEL_IDS:?set the allowed Discord channel IDs}
    secrets:
      - discord_token

secrets:
  discord_token:
    file: ./secrets/discord_token
```

The file must be readable by UID 10001 inside the container.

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
