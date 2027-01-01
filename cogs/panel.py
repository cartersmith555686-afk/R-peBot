from __future__ import annotations

import discord
from discord.ext import commands

import config
from checks import owner_only


class GrantModal(discord.ui.Modal, title="give access"):
    uid: discord.ui.TextInput = discord.ui.TextInput(
        label="user id", placeholder="123456789012345678", max_length=20
    )

    def __init__(self, view: "Panel") -> None:
        super().__init__()
        self.panel = view

    async def on_submit(self, interaction: discord.Interaction) -> None:
        try:
            user_id = int(str(self.uid.value).strip())
        except ValueError:
            return await interaction.response.send_message("that's not an id", ephemeral=True)

        user = interaction.client.get_user(user_id)
        if user is None:
            try:
                user = await interaction.client.fetch_user(user_id)
            except discord.NotFound:
                return await interaction.response.send_message("no such user", ephemeral=True)

        await interaction.client.store.grant(user_id, self.panel.command, interaction.user.id)
        try:
            await user.send(f"you've been given access to `{config.PREFIX}{self.panel.command}`")
        except discord.HTTPException:
            pass

        self.panel.selected = user_id
        await self.panel.refresh(interaction)


class Panel(discord.ui.View):
    def __init__(self, bot: commands.Bot) -> None:
        super().__init__(timeout=420)
        self.bot = bot
        self.command: str | None = None
        self.selected: int | None = None
        self.build()

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != config.OWNER_ID:
            await interaction.response.send_message("not yours", ephemeral=True)
            return False
        return True

    # -- layout --------------------------------------------------------
    def build(self) -> None:
        self.clear_items()

        picker = discord.ui.Select(
            placeholder="pick a command",
            options=[
                discord.SelectOption(
                    label=cmd,
                    value=cmd,
                    description=f"{self.bot.store.count(cmd)} user(s)",
                    default=cmd == self.command,
                )
                for cmd in config.COMMANDS
            ],
            row=0,
        )
        picker.callback = self.on_pick
        self.add_item(picker)

        if self.command:
            users = self.bot.store.users_for(self.command)[:25]
            if users:
                user_select = discord.ui.Select(
                    placeholder="granted users",
                    options=[
                        discord.SelectOption(
                            label=(str(self.bot.get_user(uid)) if self.bot.get_user(uid) else str(uid)),
                            value=str(uid),
                            description=str(uid),
                            default=uid == self.selected,
                        )
                        for uid in users
                    ],
                    row=1,
                )
                user_select.callback = self.on_select_user
                self.add_item(user_select)

        add = discord.ui.Button(label="grant", style=discord.ButtonStyle.green, row=2, disabled=self.command is None)
        add.callback = self.on_add
        self.add_item(add)

        remove = discord.ui.Button(
            label="revoke",
            style=discord.ButtonStyle.red,
            row=2,
            disabled=not (self.command and self.selected),
        )
        remove.callback = self.on_remove
        self.add_item(remove)

        wipe = discord.ui.Button(label="revoke all", style=discord.ButtonStyle.grey, row=2, disabled=self.command is None)
        wipe.callback = self.on_wipe
        self.add_item(wipe)

        close = discord.ui.Button(label="close", style=discord.ButtonStyle.grey, row=2)
        close.callback = self.on_close
        self.add_item(close)

    def render(self) -> discord.Embed:
        embed = discord.Embed(title="access panel", colour=0x2B2D31)
        embed.set_footer(text=f"owner {config.OWNER_ID} • grants are instant")
        for cmd in config.COMMANDS:
            users = self.bot.store.users_for(cmd)
            value = ", ".join(f"<@{uid}>" for uid in users[:8]) or "—"
            if len(users) > 8:
                value += f" +{len(users) - 8}"
            embed.add_field(name=f"{config.PREFIX}{cmd}", value=value, inline=False)
        if self.command:
            embed.description = f"selected: `{config.PREFIX}{self.command}`"
        return embed

    async def refresh(self, interaction: discord.Interaction) -> None:
        self.build()
        if interaction.response.is_done():
            await interaction.edit_original_response(embed=self.render(), view=self)
        else:
            await interaction.response.edit_message(embed=self.render(), view=self)

    # -- callbacks -----------------------------------------------------
    async def on_pick(self, interaction: discord.Interaction) -> None:
        self.command = interaction.data["values"][0]
        self.selected = None
        await self.refresh(interaction)

    async def on_select_user(self, interaction: discord.Interaction) -> None:
        self.selected = int(interaction.data["values"][0])
        await self.refresh(interaction)

    async def on_add(self, interaction: discord.Interaction) -> None:
        if not self.command:
            return
        await interaction.response.send_modal(GrantModal(self))

    async def on_remove(self, interaction: discord.Interaction) -> None:
        if not (self.command and self.selected):
            return
        await self.bot.store.revoke(self.selected, self.command)
        self.selected = None
        await self.refresh(interaction)

    async def on_wipe(self, interaction: discord.Interaction) -> None:
        if not self.command:
            return
        removed = await self.bot.store.revoke_all(self.command)
        self.selected = None
        await self.refresh(interaction)
        await interaction.followup.send(f"revoked `{self.command}` from `{removed}` user(s)", ephemeral=True)

    async def on_close(self, interaction: discord.Interaction) -> None:
        self.stop()
        await interaction.response.edit_message(
            embed=discord.Embed(description="panel closed", colour=0x2B2D31), view=None
        )


class PanelCog(commands.Cog, name="panel"):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.command(name="apnl", hidden=True)
    @owner_only()
    async def apnl(self, ctx: commands.Context) -> None:
        view = Panel(self.bot)
        await ctx.reply(embed=view.render(), view=view, mention_author=False)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(PanelCog(bot))
