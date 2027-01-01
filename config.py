from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN", "")
PREFIX = os.getenv("PREFIX", ",")
OWNER_ID = int(os.getenv("OWNER_ID", "1326731803071090782"))
GUILD_ID = int(os.getenv("GUILD_ID") or 0)

DATA_DIR = Path(os.getenv("DATA_DIR", "data"))

# every command that can be granted through the panel
COMMANDS: tuple[str, ...] = (
    "nuke",
    "raid",
    "amsdm",
    "purge",
    "lockdown",
    "slowmode",
    "say",
    "embed",
    "massrole",
    "ghostping",
)

# safety caps
MAX_DM = 250
MAX_SPAM = 100
MAX_CHANNELS = 50
DM_DELAY = 1.15
SPAM_DELAY = 0.35
