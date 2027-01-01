from __future__ import annotations

import logging

import discord
from discord.ext import commands

import config
from checks import MissingAccess, NotOwner
from storage import Store

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("bot")

EXTENSIONS = ("cogs.casual", "cogs.tools", "cogs.panel")


class Bot(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        super().__init__(
            command_prefix=commands.when_mentioned_or(config.PREFIX),
            intents=intents,
            case_insensitive=True,
            help_command=commands.DefaultHelpCommand(no_category="commands"),
            allowed_mentions=discord.AllowedMentions(everyone=False, roles=False, replied_user=False),
        )
        self.store = Store(config.DATA_DIR / "perms.json")

    async def setup_hook(self) -> None:
        for extension in EXTENSIONS:
            await self.load_extension(extension)
        if config.GUILD_ID:
            guild = discord.Object(config.GUILD_ID)
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
        else:
            await self.tree.sync()

    async def on_ready(self) -> None:
        await self.change_presence(
            status=discord.Status.online,
            activity=discord.Activity(type=discord.ActivityType.watching, name="the chat"),
        )
        log.info("logged in as %s (%s)", self.user, self.user.id)


bot = Bot()


@bot.event
async def on_command(ctx: commands.Context) -> None:
    # keep channels tidy: hidden commands delete their own invocation
    if ctx.command and ctx.command.hidden:
        try:
            await ctx.message.delete()
        except discord.HTTPException:
            pass


@bot.event
async def on_command_error(ctx: commands.Context, error: commands.CommandError) -> None:
    if isinstance(error, commands.CommandNotFound):
        return
    if isinstance(error, NotOwner):
        return await ctx.reply("owner only", mention_author=False, delete_after=8)
    if isinstance(error, MissingAccess):
        return await ctx.reply(
            f"no access to `{config.PREFIX}{error.command}` — ask the owner",
            mention_author=False,
            delete_after=8,
        )
    if isinstance(error, commands.MissingRequiredArgument):
        return await ctx.reply(
            f"missing `{error.param.name}`", mention_author=False, delete_after=8
        )
    if isinstance(error, commands.BadArgument):
        return await ctx.reply("bad argument", mention_author=False, delete_after=8)
    if isinstance(error, commands.BotMissingPermissions):
        return await ctx.reply(
            f"i need: `{', '.join(error.missing_permissions)}`", mention_author=False, delete_after=8
        )
    if isinstance(error, commands.CommandOnCooldown):
        return await ctx.reply(f"`{error.retry_after:.1f}s`", mention_author=False, delete_after=5)

    log.exception("command error", exc_info=error)
    await ctx.reply("something broke", mention_author=False, delete_after=8)


@bot.tree.error
async def on_app_error(interaction: discord.Interaction, error: Exception) -> None:
    if isinstance(error, MissingAccess):
        message = f"no access to `/{error.command}`"
    elif isinstance(error, discord.app_commands.CommandOnCooldown):
        message = f"`{error.retry_after:.1f}s`"
    else:
        log.exception("app command error", exc_info=error)
        message = "something broke"

    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True)
    else:
        await interaction.response.send_message(message, ephemeral=True)


if __name__ == "__main__":
    bot.run(config.TOKEN)
