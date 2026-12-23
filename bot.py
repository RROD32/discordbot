import os
import discord
from discord.ext import commands
import yfinance as yf

TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)


def get_prices():
    spx = yf.Ticker("^GSPC")
    spy = yf.Ticker("SPY")

    spx_price = spx.fast_info["last_price"]
    spy_price = spy.fast_info["last_price"]

    return float(spx_price), float(spy_price)


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")


@bot.command()
async def spy(ctx, *levels):
    if not levels:
        await ctx.send("Usage: `!spy 7750`")
        return

    try:
        targets = [
            float(level.replace(",", ""))
            for level in levels
        ]
    except ValueError:
        await ctx.send("Invalid SPX level.")
        return

    try:
        current_spx, current_spy = get_prices()
    except Exception as e:
        print(f"Price error: {e}")
        await ctx.send("Could not retrieve market prices.")
        return

    lines = []

    for target in targets:
        spy_target = current_spy * (target / current_spx)

        lines.append(
            f"**SPX {target:,.0f} → SPY {spy_target:.2f}**"
        )

    await ctx.send("\n".join(lines))


bot.run(TOKEN)
