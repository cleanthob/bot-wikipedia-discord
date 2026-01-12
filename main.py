import os
import re
import discord
from discord.ext import commands
import wikipedia
from dotenv import load_dotenv
from pylatexenc.latex2text import LatexNodes2Text

load_dotenv()
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
if not DISCORD_TOKEN:
    raise ValueError("DISCORD_TOKEN not found. Check your .env file.")

wikipedia.set_lang("pt")

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)


def parse_latex_to_text(latex_str):
    parser = LatexNodes2Text()
    return parser.latex_to_text(latex_str)


def normalize_text(text):
    text = text.replace("\n", " ")
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s+([,.!?;:])", r"\1", text)
    text = re.sub(r"\|\s*\|", "|", text)
    return text.strip()


def get_wiki_image(page):
    valid_images = [
        img
        for img in page.images
        if img.lower().endswith((".jpg", ".jpeg", ".png"))
        and "icon" not in img.lower()
        and "logo" not in img.lower()
        and "svg" not in img.lower()
    ]
    return valid_images[-1] if valid_images else None


@bot.event
async def on_ready():
    print(f"Bot connected as {bot.user}")


@bot.command()
async def wiki(ctx, *, term):
    try:
        summary = wikipedia.summary(term, sentences=4)
        page = wikipedia.page(term)
        if re.search(r"\\[a-zA-Z]+|{\displaystyle}|↦", summary):
            summary = parse_latex_to_text(summary)
        summary = normalize_text(summary)

        embed = discord.Embed(
            title=f"📚 {page.title}",
            description=summary[:4000],
            color=discord.Color.blurple(),
        )

        image_url = get_wiki_image(page)
        if image_url:
            embed.set_image(url=image_url)

        embed.add_field(name="🔗 Read more", value=page.url, inline=False)
        await ctx.send(embed=embed)

    except wikipedia.exceptions.DisambiguationError as e:
        options = ", ".join(e.options[:5])
        await ctx.send(f"⚠️ The term **{term}** is ambiguous.\nDid you mean: {options}?")
    except wikipedia.exceptions.PageError:
        await ctx.send(f"❌ No information found for **{term}**.")
    except Exception as e:
        print(e)
        await ctx.send("❌ An unexpected error occurred.")


@bot.command()
@commands.has_permissions(manage_messages=True)
async def clear(ctx, amount: int):
    if amount <= 0:
        await ctx.send("❌ Please specify a number greater than 0.")
        return
    deleted = await ctx.channel.purge(limit=amount + 1)
    confirmation = await ctx.send(f"🧹 Deleted {len(deleted) - 1} messages.")
    await confirmation.delete(delay=3)


@clear.error
async def clear_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ You don't have permission to use this command.")
    elif isinstance(error, commands.BadArgument):
        await ctx.send("❌ Please provide a valid number. Example: !clear 10")


bot.run(DISCORD_TOKEN)
