import asyncio
import math
import os

import discord
from discord import app_commands
import yfinance as yf


class ConverterBot(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.default())
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        synced = await self.tree.sync()
        print(f"Synced {len(synced)} slash command(s).")

    async def on_ready(self):
        print(f"Logged in as {self.user}")


bot = ConverterBot()


def get_prices():
    spx = yf.Ticker("^GSPC")
    spy = yf.Ticker("SPY")
    return float(spx.fast_info["last_price"]), float(spy.fast_info["last_price"])


@bot.tree.command(name="spy", description="Convert SPX levels to SPY levels.")
@app_commands.describe(levels="Space-separated SPX levels, e.g. 7750 7775 7800")
async def spy(interaction: discord.Interaction, levels: str):
    try:
        targets = [float(level.replace(",", "")) for level in levels.split()]
        if not targets or any(not math.isfinite(level) or level <= 0 for level in targets):
            raise ValueError
    except ValueError:
        await interaction.response.send_message("Invalid SPX level.", ephemeral=True)
        return

    await interaction.response.defer()
    try:
        current_spx, current_spy = await asyncio.to_thread(get_prices)
        if any(not math.isfinite(price) or price <= 0 for price in (current_spx, current_spy)):
            raise ValueError("Market prices must be finite and positive.")
    except Exception as exc:
        print(f"Price error: {exc}")
        await interaction.followup.send("Could not retrieve market prices.")
        return

    quotes = f"Yahoo Finance quotes · SPX {current_spx:,.2f} · SPY ${current_spy:,.2f}"
    message = ""
    for target in targets:
        spy_target = current_spy * (target / current_spx)
        line = f"**SPX {target:,.0f} → SPY ${spy_target:.2f}**"
        if len(message) + len(line) + len(quotes) + 2 > 2000:
            await interaction.followup.send(f"{message}\n{quotes}")
            message = ""
        message = f"{message}\n{line}" if message else line
    await interaction.followup.send(f"{message}\n{quotes}")


if __name__ == "__main__":
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        raise SystemExit("Set DISCORD_TOKEN before starting the bot.")
    bot.run(token)
