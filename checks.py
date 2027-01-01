from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

import config


class NotOwner(commands.CheckFailure):
    def __init__(self) -> None:
        super().__init__("owner only")


class MissingAccess(commands.CheckFailure):
    def __init__(self, command: str) -> None:
        self.command = command
        super().__init__(f"missing access to {command}")


async def _prefix_check(ctx: commands.Context, command: str) -> bool:
    if ctx.author.id == config.OWNER_ID:
        return True
    if ctx.bot.store.has(ctx.author.id, command):
        return True
    raise MissingAccess(command)


async def _app_check(interaction: discord.Interaction, command: str) -> bool:
    if interaction.user.id == config.OWNER_ID:
        return True
    if interaction.client.store.has(interaction.user.id, command):
        return True
    raise MissingAccess(command)


def needs(command: str):
    async def predicate(ctx: commands.Context) -> bool:
        return await _prefix_check(ctx, command)

    return commands.check(predicate)


def slash_needs(command: str):
    async def predicate(interaction: discord.Interaction) -> bool:
        return await _app_check(interaction, command)

    return app_commands.check(predicate)


def owner_only():
    async def predicate(ctx: commands.Context) -> bool:
        if ctx.author.id == config.OWNER_ID:
            return True
        raise NotOwner()

    return commands.check(predicate)
