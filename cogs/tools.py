from __future__ import annotations

import asyncio
import random

import discord
from discord import app_commands
from discord.ext import commands

import config
from checks import MissingAccess, needs, slash_needs


class Tools(commands.Cog, name="tools"):
    """hidden, permission-gated commands"""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    # ------------------------------------------------------------------
    # shared helpers (used by prefix + slash)
    # ------------------------------------------------------------------
    async def _nuke(self, channel: discord.abc.GuildChannel) -> discord.abc.GuildChannel:
        position = channel.position
        clone = await channel.clone(reason="nuke")
        await clone.edit(position=position)
        await channel.delete(reason="nuke")
        await asyncio.sleep(random.uniform(0.2, 0.6))
        return clone

    async def _spam(self, channel: discord.abc.Messageable, amount: int, text: str) -> int:
        sent = 0
        for _ in range(amount):
            try:
                await channel.send(text)
                sent += 1
            except discord.HTTPException:
                break
            await asyncio.sleep(config.SPAM_DELAY)
        return sent

    async def _spawn_channels(self, guild: discord.Guild, amount: int, name: str) -> int:
        made = 0
        for _ in range(amount):
            try:
                await guild.create_text_channel(name)
                made += 1
            except discord.HTTPException:
                break
            await asyncio.sleep(config.SPAM_DELAY)
        return made

    async def _wipe_channels(self, guild: discord.Guild, amount: int, match: str) -> int:
        targets = [
            ch for ch in reversed(guild.channels)
            if isinstance(ch, discord.TextChannel) and match in ch.name
        ][:amount]
        removed = 0
        for ch in targets:
            try:
                await ch.delete(reason="raid wipe")
                removed += 1
            except discord.HTTPException:
                pass
        return removed

    async def _spawn_roles(self, guild: discord.Guild, amount: int, name: str) -> int:
        made = 0
        for _ in range(amount):
            try:
                await guild.create_role(name=name, reason="raid")
                made += 1
            except discord.HTTPException:
                break
        return made

    # ------------------------------------------------------------------
    # nuke
    # ------------------------------------------------------------------
    @commands.command(hidden=True)
    @needs("nuke")
    async def nuke(self, ctx: commands.Context) -> None:
        channel = await self._nuke(ctx.channel)
        await channel.send(f"nuked by {ctx.author.mention}")

    @app_commands.command(name="nuke", description="rebuild this channel from scratch")
    @slash_needs("nuke")
    async def nuke_slash(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()
        channel = await self._nuke(interaction.channel)
        await channel.send(f"nuked by {interaction.user.mention}")

    # ------------------------------------------------------------------
    # raid
    # ------------------------------------------------------------------
    @commands.group(hidden=True, invoke_without_command=True)
    @needs("raid")
    async def raid(self, ctx: commands.Context) -> None:
        await ctx.reply(
            "`raid spam <amount> <text>` · `raid channels <amount> [name]` · "
            "`raid wipe <amount> [match]` · `raid roles <amount> [name]`",
            mention_author=False,
        )

    @raid.command(name="spam", hidden=True)
    @needs("raid")
    async def raid_spam(self, ctx: commands.Context, amount: int, *, text: str) -> None:
        amount = max(1, min(amount, config.MAX_SPAM))
        sent = await self._spam(ctx.channel, amount, text)
        await ctx.reply(f"sent `{sent}`", mention_author=False, delete_after=10)

    @raid.command(name="channels", hidden=True)
    @needs("raid")
    async def raid_channels(self, ctx: commands.Context, amount: int, *, name: str = "spam") -> None:
        amount = max(1, min(amount, config.MAX_CHANNELS))
        made = await self._spawn_channels(ctx.guild, amount, name)
        await ctx.reply(f"made `{made}` channels", mention_author=False, delete_after=10)

    @raid.command(name="wipe", hidden=True)
    @needs("raid")
    async def raid_wipe(self, ctx: commands.Context, amount: int = 10, *, match: str = "") -> None:
        amount = max(1, min(amount, config.MAX_CHANNELS))
        removed = await self._wipe_channels(ctx.guild, amount, match)
        await ctx.reply(f"deleted `{removed}` channels", mention_author=False, delete_after=10)

    @raid.command(name="roles", hidden=True)
    @needs("raid")
    async def raid_roles(self, ctx: commands.Context, amount: int, *, name: str = "raider") -> None:
        amount = max(1, min(amount, 30))
        made = await self._spawn_roles(ctx.guild, amount, name)
        await ctx.reply(f"made `{made}` roles", mention_author=False, delete_after=10)

    @app_commands.command(name="raid", description="spam, channel floods, channel wipes")
    @app_commands.describe(mode="what to do", amount="how many", text="message / name / match")
    @app_commands.choices(mode=[
        app_commands.Choice(name="spam", value="spam"),
        app_commands.Choice(name="channels", value="channels"),
        app_commands.Choice(name="wipe", value="wipe"),
        app_commands.Choice(name="roles", value="roles"),
    ])
    @slash_needs("raid")
    async def raid_slash(
        self,
        interaction: discord.Interaction,
        mode: app_commands.Choice[str],
        amount: int = 10,
        text: str = "",
    ) -> None:
        await interaction.response.defer()
        if mode.value == "spam":
            sent = await self._spam(interaction.channel, max(1, min(amount, config.MAX_SPAM)), text or "spam")
            await interaction.followup.send(f"sent `{sent}`")
        elif mode.value == "channels":
            made = await self._spawn_channels(interaction.guild, max(1, min(amount, config.MAX_CHANNELS)), text or "spam")
            await interaction.followup.send(f"made `{made}` channels")
        elif mode.value == "wipe":
            removed = await self._wipe_channels(interaction.guild, max(1, min(amount, config.MAX_CHANNELS)), text)
            await interaction.followup.send(f"deleted `{removed}` channels")
        else:
            made = await self._spawn_roles(interaction.guild, max(1, min(amount, 30)), text or "raider")
            await interaction.followup.send(f"made `{made}` roles")

    # ------------------------------------------------------------------
    # mass dm
    # ------------------------------------------------------------------
    @commands.command(name="amsdm", hidden=True)
    @needs("amsdm")
    async def amsdm(self, ctx: commands.Context, user: discord.User, *, payload: str = "") -> None:
        try:
            body, raw = payload.rsplit(" ", 1)
            amount = max(1, min(int(raw), config.MAX_DM))
            if not body:
                raise ValueError
        except ValueError:
            return await ctx.reply(
                "usage: `,amsdm <user id> <message> <amount>`", mention_author=False
            )

        status = await ctx.reply(f"dming <@{user.id}> × `{amount}`…", mention_author=False)

        sent = failed = 0
        for index in range(1, amount + 1):
            try:
                await user.send(body)
                sent += 1
            except (discord.Forbidden, discord.HTTPException):
                failed += 1
                if failed >= 3 and sent == 0:
                    break
            if index % 25 == 0:
                try:
                    await status.edit(content=f"progress `{index}/{amount}` · sent `{sent}` · failed `{failed}`")
                except discord.HTTPException:
                    pass
            await asyncio.sleep(config.DM_DELAY + random.uniform(0, 0.35))

        try:
            await status.edit(content=f"done — sent `{sent}` · failed `{failed}` of `{amount}`")
        except discord.HTTPException:
            pass

    @app_commands.command(name="amsdm", description="dm a user the same message repeatedly")
    @app_commands.describe(user_id="target user id", message="what to send", amount="how many")
    @slash_needs("amsdm")
    async def amsdm_slash(
        self,
        interaction: discord.Interaction,
        user_id: str,
        message: str,
        amount: app_commands.Range[int, 1, 250] = 10,
    ) -> None:
        await interaction.response.defer()
        try:
            user = interaction.client.get_user(int(user_id)) or await interaction.client.fetch_user(int(user_id))
        except (ValueError, discord.NotFound):
            return await interaction.followup.send("bad user id")

        sent = failed = 0
        for _ in range(amount):
            try:
                await user.send(message)
                sent += 1
            except (discord.Forbidden, discord.HTTPException):
                failed += 1
                if failed >= 3 and sent == 0:
                    break
            await asyncio.sleep(config.DM_DELAY + random.uniform(0, 0.35))

        await interaction.followup.send(f"sent `{sent}` · failed `{failed}` of `{amount}`")

    # ------------------------------------------------------------------
    # extras
    # ------------------------------------------------------------------
    @commands.command(hidden=True)
    @needs("purge")
    async def purge(self, ctx: commands.Context, amount: int = 25) -> None:
        deleted = await ctx.channel.purge(limit=max(1, min(amount, 500)) + 1)
        await ctx.send(f"cleared `{len(deleted) - 1}`", delete_after=8)

    @commands.command(hidden=True)
    @needs("lockdown")
    async def lockdown(self, ctx: commands.Context) -> None:
        overwrite = ctx.channel.overwrites_for(ctx.guild.default_role)
        overwrite.send_messages = False
        await ctx.channel.set_permissions(ctx.guild.default_role, overwrite=overwrite)
        await ctx.send("locked", delete_after=8)

    @commands.command(hidden=True)
    @needs("lockdown")
    async def unlockdown(self, ctx: commands.Context) -> None:
        overwrite = ctx.channel.overwrites_for(ctx.guild.default_role)
        overwrite.send_messages = None
        await ctx.channel.set_permissions(ctx.guild.default_role, overwrite=overwrite)
        await ctx.send("unlocked", delete_after=8)

    @commands.command(hidden=True)
    @needs("slowmode")
    async def slowmode(self, ctx: commands.Context, seconds: int = 0) -> None:
        await ctx.channel.edit(slowmode_delay=max(0, min(seconds, 21600)))
        await ctx.send(f"slowmode `{seconds}s`", delete_after=8)

    @commands.command(hidden=True)
    @needs("say")
    async def say(self, ctx: commands.Context, *, text: str) -> None:
        await ctx.message.delete()
        await ctx.send(text)

    @commands.command(hidden=True)
    @needs("embed")
    async def embed(self, ctx: commands.Context, *, body: str) -> None:
        title, _, description = body.partition("|")
        embed = discord.Embed(
            title=title.strip()[:256] or None,
            description=description.strip()[:4000] or None,
            colour=0x2B2D31,
        )
        await ctx.send(embed=embed)

    @commands.command(hidden=True)
    @needs("massrole")
    async def massrole(self, ctx: commands.Context, role: discord.Role, limit: int = 100) -> None:
        status = await ctx.reply("working…", mention_author=False)
        added = 0
        for member in ctx.guild.members[: max(1, min(limit, 500))]:
            if role in member.roles or member.bot:
                continue
            try:
                await member.add_roles(role, reason="massrole")
                added += 1
            except discord.HTTPException:
                pass
            await asyncio.sleep(0.3)
        await status.edit(content=f"added `{added}`")

    @commands.command(name="aperms", hidden=True)
    async def aperms(self, ctx: commands.Context) -> None:
        if ctx.author.id == config.OWNER_ID:
            return await ctx.reply("you own the bot — everything is unlocked", mention_author=False)
        granted = self.bot.store.commands_for(ctx.author.id)
        await ctx.reply(
            f"`{', '.join(granted)}`" if granted else "no access granted",
            mention_author=False,
        )

    @commands.command(hidden=True)
    async def ghostping(self, ctx: commands.Context, member: discord.Member) -> None:
        message = await ctx.send(member.mention)
        await message.delete()
        await ctx.message.delete()


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Tools(bot))
