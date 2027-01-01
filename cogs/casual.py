from __future__ import annotations

import random
from collections import defaultdict

import discord
from discord.ext import commands

EIGHT_BALL = [
    "yeah", "nope", "maybe", "ask again later", "definitely",
    "not a chance", "looks like it", "hard to say",
]


class Casual(commands.Cog, name="general"):
    """the normal-looking half of the bot"""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.snipes: dict[int, discord.Message] = {}

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message) -> None:
        if message.author.bot or message.guild is None:
            return
        self.snipes[message.channel.id] = message

    @commands.command(brief="latency check")
    async def ping(self, ctx: commands.Context) -> None:
        await ctx.reply(f"`{round(self.bot.latency * 1000)}ms`", mention_author=False)

    @commands.command(brief="roll some dice")
    async def roll(self, ctx: commands.Context, dice: str = "1d6") -> None:
        try:
            count, sides = (int(part) for part in dice.lower().split("d"))
            count, sides = max(1, min(count, 20)), max(2, min(sides, 1000))
        except ValueError:
            return await ctx.reply("format like `2d20`", mention_author=False)
        rolls = [random.randint(1, sides) for _ in range(count)]
        await ctx.reply(f"{', '.join(map(str, rolls))} → **{sum(rolls)}**", mention_author=False)

    @commands.command(name="coinflip", aliases=["cf"], brief="heads or tails")
    async def coinflip(self, ctx: commands.Context) -> None:
        await ctx.reply(random.choice(["heads", "tails"]), mention_author=False)

    @commands.command(name="8ball", brief="ask the orb")
    async def eightball(self, ctx: commands.Context, *, question: str) -> None:
        await ctx.reply(random.choice(EIGHT_BALL), mention_author=False)

    @commands.command(brief="show an avatar")
    async def avatar(self, ctx: commands.Context, member: discord.Member | None = None) -> None:
        target = member or ctx.author
        embed = discord.Embed(colour=0x2B2D31)
        embed.set_image(url=target.display_avatar.with_size(1024).url)
        await ctx.reply(embed=embed, mention_author=False)

    @commands.command(brief="user info")
    async def userinfo(self, ctx: commands.Context, member: discord.Member | None = None) -> None:
        target = member or ctx.author
        embed = discord.Embed(colour=0x2B2D31, description=target.mention)
        embed.set_thumbnail(url=target.display_avatar.url)
        embed.add_field(name="id", value=f"`{target.id}`")
        embed.add_field(name="joined", value=discord.utils.format_dt(target.joined_at, "R"))
        embed.add_field(name="created", value=discord.utils.format_dt(target.created_at, "R"))
        await ctx.reply(embed=embed, mention_author=False)

    @commands.command(brief="server info")
    async def serverinfo(self, ctx: commands.Context) -> None:
        guild = ctx.guild
        embed = discord.Embed(title=guild.name, colour=0x2B2D31)
        embed.add_field(name="members", value=f"`{guild.member_count}`")
        embed.add_field(name="channels", value=f"`{len(guild.channels)}`")
        embed.add_field(name="created", value=discord.utils.format_dt(guild.created_at, "R"))
        await ctx.reply(embed=embed, mention_author=False)

    @commands.command(brief="bigger emoji")
    async def jumbo(self, ctx: commands.Context, emoji: discord.PartialEmoji) -> None:
        embed = discord.Embed(colour=0x2B2D31)
        embed.set_image(url=emoji.url)
        await ctx.reply(embed=embed, mention_author=False)

    @commands.command(brief="last deleted message")
    async def snipe(self, ctx: commands.Context) -> None:
        message = self.snipes.get(ctx.channel.id)
        if not message:
            return await ctx.reply("nothing to snipe", mention_author=False)
        embed = discord.Embed(
            description=message.content or "*no text*",
            colour=0x2B2D31,
            timestamp=message.created_at,
        )
        embed.set_author(name=str(message.author), icon_url=message.author.display_avatar.url)
        await ctx.reply(embed=embed, mention_author=False)

    @commands.command(brief="about the bot")
    async def about(self, ctx: commands.Context) -> None:
        embed = discord.Embed(
            description=f"a small utility bot • `{len(self.bot.commands)}` commands • `{self.bot.user.id}`",
            colour=0x2B2D31,
        )
        await ctx.reply(embed=embed, mention_author=False)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Casual(bot))
