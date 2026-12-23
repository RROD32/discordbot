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


def get_quote(symbol):
    bars = yf.Ticker(symbol).history(
        period="5d", interval="1m", prepost=False, auto_adjust=False
    )
    closes = bars["Close"].dropna().sort_index()
    if closes.empty or closes.index.tz is None:
        raise ValueError(f"No timestamped price available for {symbol}.")

    price = float(closes.iloc[-1])
    if not math.isfinite(price) or price <= 0:
        raise ValueError(f"Invalid price for {symbol}.")

    bar_time = closes.index[-1].tz_convert("America/New_York")
    return price, bar_time.strftime("%b %d, %Y %I:%M %p %Z")


@bot.tree.command(name="spy", description="Convert SPX levels to SPY levels.")
@app_commands.describe(levels="Space-separated SPX levels, e.g. 7300 7350")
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
        (spx_price, spx_time), (spy_price, spy_time) = await asyncio.gather(
            asyncio.to_thread(get_quote, "^GSPC"),
            asyncio.to_thread(get_quote, "SPY"),
        )
    except Exception as exc:
        print(f"Price error: {exc}")
        await interaction.followup.send("Could not retrieve timestamped market prices.")
        return

    quotes = (
        "Yahoo Finance regular-session 1-minute closes (bar start)\n"
        f"SPX {spx_price:,.2f} · {spx_time}\n"
        f"SPY ${spy_price:,.2f} · {spy_time}"
    )

    message = ""
    for target in targets:
        spy_target = spy_price * (target / spx_price)
        line = f"**SPX {target:,.0f} → SPY ${spy_target:,.2f}**"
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
