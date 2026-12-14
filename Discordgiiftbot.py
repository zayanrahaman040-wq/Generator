import os
import random
import string
import requests
import discord
import asyncio
import json
import datetime
from discord.ext import commands, tasks
from dotenv import load_dotenv
import aiohttp

# Load environment variables
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

# Bot configuration
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix=['!', '/'], intents=intents)

# Bot data storage (in production, use a proper database)
user_data = {}
server_configs = {}

class Colors:
    """Color constants for embeds"""
    PRIMARY = 0x7289da
    SUCCESS = 0x43b581
    WARNING = 0xfaa61a
    ERROR = 0xf04747
    INFO = 0x17a2b8

# Utility functions
def generate_fake_gift_code():
    """Generate a fake Discord gift code for entertainment"""
    return f"https://discord.gift/{''.join(random.choices(string.ascii_letters + string.digits, k=16))}"

async def get_meme():
    """Fetch a safe meme from Reddit"""
    try:
        async with aiohttp.ClientSession() as session:
            # Using safe subreddits only
            subreddits = ['memes', 'dankmemes', 'wholesomememes', 'programmerhumor', 'funny']
            subreddit = random.choice(subreddits)
            url = f"https://meme-api.com/gimme/{subreddit}"
            
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    if not data.get('nsfw', True):  # Only return non-NSFW content
                        return data.get('url'), data.get('title', 'Meme'), data.get('subreddit', subreddit)
        return None, None, None
    except Exception as e:
        print(f"Error fetching meme: {e}")
        return None, None, None

async def get_joke():
    """Fetch a clean joke"""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get("https://official-joke-api.appspot.com/random_joke") as response:
                if response.status == 200:
                    data = await response.json()
                    return f"{data['setup']}\n\n{data['punchline']}"
    except:
        pass
    return "Why don't scientists trust atoms? Because they make up everything!"

async def get_quote():
    """Fetch an inspirational quote"""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get("https://api.quotable.io/random") as response:
                if response.status == 200:
                    data = await response.json()
                    return f'"{data["content"]}" - {data["author"]}'
    except:
        pass
    return '"The only way to do great work is to love what you do." - Steve Jobs'

# Event handlers
@bot.event
async def on_ready():
    print(f'🚀 {bot.user} has landed and is ready!')
    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.watching, 
            name="over the server | /help"
        )
    )
    # Start background tasks
    status_changer.start()

@bot.event
async def on_member_join(member):
    """Welcome new members"""
    guild_config = server_configs.get(member.guild.id, {})
    welcome_channel_id = guild_config.get('welcome_channel')
    
    if welcome_channel_id:
        channel = bot.get_channel(welcome_channel_id)
        if channel:
            embed = discord.Embed(
                title="🎉 Welcome!",
                description=f"Welcome to **{member.guild.name}**, {member.mention}!",
                color=Colors.SUCCESS
            )
            embed.set_thumbnail(url=member.display_avatar.url)
            embed.add_field(name="Member Count", value=f"{member.guild.member_count}", inline=True)
            embed.set_footer(text=f"Joined • {datetime.datetime.now().strftime('%B %d, %Y')}")
            await channel.send(embed=embed)

@bot.event
async def on_command_error(ctx, error):
    """Global error handler"""
    if isinstance(error, commands.CommandNotFound):
        return
    elif isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ You don't have permission to use this command!")
    elif isinstance(error, commands.CommandOnCooldown):
        await ctx.send(f"⏰ Command is on cooldown. Try again in {error.retry_after:.2f} seconds.")
    else:
        print(f"Error: {error}")

# Background tasks
@tasks.loop(minutes=30)
async def status_changer():
    """Change bot status periodically"""
    activities = [
        discord.Game(name="with code"),
        discord.Activity(type=discord.ActivityType.watching, name="the server"),
        discord.Activity(type=discord.ActivityType.listening, name="/help"),
        discord.Game(name="Discord Bot Games")
    ]
    await bot.change_presence(activity=random.choice(activities))

# Slash Commands
@bot.slash_command(name="help", description="Show all available commands")
async def help_command(ctx):
    embed = discord.Embed(
        title="🤖 Bot Commands",
        description="Here are all the commands you can use:",
        color=Colors.PRIMARY
    )
    
    commands_list = [
        ("🎭 Fun Commands", "`/meme` - Get a random meme\n`/joke` - Get a random joke\n`/quote` - Get an inspirational quote\n`/8ball` - Ask the magic 8-ball\n`/coinflip` - Flip a coin"),
        ("🎮 Games & Utils", "`/roll` - Roll dice\n`/choose` - Choose from options\n`/poll` - Create a poll\n`/remind` - Set a reminder"),
        ("ℹ️ Info Commands", "`/userinfo` - Get user information\n`/serverinfo` - Get server information\n`/botinfo` - Get bot information"),
        ("🔧 Utility", "`/clear` - Clear messages\n`/code` - Generate fake gift codes (for fun)"),
        ("⚙️ Admin", "`/setwelcome` - Set welcome channel")
    ]
    
    for category, commands in commands_list:
        embed.add_field(name=category, value=commands, inline=False)
    
    embed.set_footer(text="Made with ❤️ using discord.py")
    await ctx.respond(embed=embed)

@bot.slash_command(name="meme", description="Get a random meme")
@commands.cooldown(1, 5, commands.BucketType.user)
async def meme_command(ctx):
    await ctx.defer()
    
    url, title, subreddit = await get_meme()
    if url:
        embed = discord.Embed(title=title, color=Colors.PRIMARY)
        embed.set_image(url=url)
        embed.set_footer(text=f"From r/{subreddit} • reddit.com")
        await ctx.followup.send(embed=embed)
    else:
        await ctx.followup.send("😅 Couldn't fetch a meme right now. Try again later!")

@bot.slash_command(name="joke", description="Get a random joke")
@commands.cooldown(1, 3, commands.BucketType.user)
async def joke_command(ctx):
    joke = await get_joke()
    embed = discord.Embed(
        title="😂 Here's a joke for you!",
        description=joke,
        color=Colors.WARNING
    )
    await ctx.respond(embed=embed)

@bot.slash_command(name="quote", description="Get an inspirational quote")
async def quote_command(ctx):
    quote = await get_quote()
    embed = discord.Embed(
        title="💭 Inspirational Quote",
        description=quote,
        color=Colors.INFO
    )
    await ctx.respond(embed=embed)

@bot.slash_command(name="8ball", description="Ask the magic 8-ball a question")
async def eightball_command(ctx, question: str):
    responses = [
        "It is certain", "Reply hazy, try again", "Don't count on it",
        "It is decidedly so", "Ask again later", "My reply is no",
        "Without a doubt", "Better not tell you now", "My sources say no",
        "Yes definitely", "Cannot predict now", "Outlook not so good",
        "You may rely on it", "Concentrate and ask again", "Very doubtful",
        "As I see it, yes", "Most likely", "Outlook good", "Yes", "Signs point to yes"
    ]
    
    embed = discord.Embed(
        title="🎱 Magic 8-Ball",
        color=Colors.PRIMARY
    )
    embed.add_field(name="Question:", value=question, inline=False)
    embed.add_field(name="Answer:", value=random.choice(responses), inline=False)
    await ctx.respond(embed=embed)

@bot.slash_command(name="coinflip", description="Flip a coin")
async def coinflip_command(ctx):
    result = random.choice(["Heads", "Tails"])
    emoji = "🪙" if result == "Heads" else "🥇"
    
    embed = discord.Embed(
        title="🪙 Coin Flip",
        description=f"{emoji} **{result}**!",
        color=Colors.WARNING
    )
    await ctx.respond(embed=embed)

@bot.slash_command(name="roll", description="Roll dice (e.g., 2d6 for two 6-sided dice)")
async def roll_command(ctx, dice: str = "1d6"):
    try:
        if 'd' not in dice:
            dice = f"1d{dice}"
        
        num_dice, num_sides = map(int, dice.split('d'))
        
        if num_dice > 10 or num_sides > 100:
            await ctx.respond("❌ Please use reasonable numbers (max 10 dice, max 100 sides)")
            return
            
        results = [random.randint(1, num_sides) for _ in range(num_dice)]
        total = sum(results)
        
        embed = discord.Embed(title="🎲 Dice Roll", color=Colors.PRIMARY)
        embed.add_field(name="Dice", value=f"{num_dice}d{num_sides}", inline=True)
        embed.add_field(name="Results", value=str(results), inline=True)
        embed.add_field(name="Total", value=str(total), inline=True)
        
        await ctx.respond(embed=embed)
    except:
        await ctx.respond("❌ Invalid dice format! Use format like `2d6` or just `20`")

@bot.slash_command(name="choose", description="Choose randomly from options (separate with commas)")
async def choose_command(ctx, options: str):
    choices = [choice.strip() for choice in options.split(',')]
    if len(choices) < 2:
        await ctx.respond("❌ Please provide at least 2 options separated by commas!")
        return
    
    chosen = random.choice(choices)
    embed = discord.Embed(
        title="🤔 Choice Made!",
        description=f"I choose: **{chosen}**",
        color=Colors.SUCCESS
    )
    embed.add_field(name="Options were:", value=", ".join(choices), inline=False)
    await ctx.respond(embed=embed)

@bot.slash_command(name="poll", description="Create a simple yes/no poll")
async def poll_command(ctx, question: str):
    embed = discord.Embed(
        title="📊 Poll",
        description=question,
        color=Colors.INFO
    )
    embed.set_footer(text=f"Poll created by {ctx.author.display_name}")
    
    message = await ctx.respond(embed=embed)
    message = await message.original_response()
    
    await message.add_reaction("✅")
    await message.add_reaction("❌")

@bot.slash_command(name="remind", description="Set a reminder (e.g., '10m' for 10 minutes)")
async def remind_command(ctx, time: str, *, reminder: str):
    try:
        # Parse time
        time_units = {'s': 1, 'm': 60, 'h': 3600, 'd': 86400}
        unit = time[-1].lower()
        amount = int(time[:-1])
        
        if unit not in time_units:
            await ctx.respond("❌ Invalid time format! Use s/m/h/d (e.g., 10m, 2h, 1d)")
            return
        
        seconds = amount * time_units[unit]
        if seconds > 604800:  # 1 week max
            await ctx.respond("❌ Maximum reminder time is 1 week!")
            return
        
        await ctx.respond(f"⏰ Reminder set! I'll remind you about '{reminder}' in {time}")
        
        await asyncio.sleep(seconds)
        
        embed = discord.Embed(
            title="⏰ Reminder!",
            description=reminder,
            color=Colors.WARNING
        )
        await ctx.followup.send(f"{ctx.author.mention}", embed=embed)
        
    except ValueError:
        await ctx.respond("❌ Invalid time format! Use numbers followed by s/m/h/d")

@bot.slash_command(name="userinfo", description="Get information about a user")
async def userinfo_command(ctx, user: discord.Member = None):
    if user is None:
        user = ctx.author
    
    embed = discord.Embed(title=f"User Info: {user.display_name}", color=Colors.INFO)
    embed.set_thumbnail(url=user.display_avatar.url)
    
    embed.add_field(name="Username", value=str(user), inline=True)
    embed.add_field(name="ID", value=user.id, inline=True)
    embed.add_field(name="Status", value=str(user.status).title(), inline=True)
    
    embed.add_field(name="Account Created", value=user.created_at.strftime("%B %d, %Y"), inline=True)
    embed.add_field(name="Joined Server", value=user.joined_at.strftime("%B %d, %Y"), inline=True)
    
    if user.premium_since:
        embed.add_field(name="Nitro Booster Since", value=user.premium_since.strftime("%B %d, %Y"), inline=True)
    
    roles = [role.mention for role in user.roles[1:]]  # Exclude @everyone
    if roles:
        embed.add_field(name=f"Roles ({len(roles)})", value=", ".join(roles), inline=False)
    
    await ctx.respond(embed=embed)

@bot.slash_command(name="serverinfo", description="Get information about the server")
async def serverinfo_command(ctx):
    guild = ctx.guild
    embed = discord.Embed(title=f"Server Info: {guild.name}", color=Colors.PRIMARY)
    
    if guild.icon:
        embed.set_thumbnail(url=guild.icon.url)
    
    embed.add_field(name="Owner", value=guild.owner.mention, inline=True)
    embed.add_field(name="Created", value=guild.created_at.strftime("%B %d, %Y"), inline=True)
    embed.add_field(name="Members", value=guild.member_count, inline=True)
    
    embed.add_field(name="Text Channels", value=len(guild.text_channels), inline=True)
    embed.add_field(name="Voice Channels", value=len(guild.voice_channels), inline=True)
    embed.add_field(name="Roles", value=len(guild.roles), inline=True)
    
    embed.add_field(name="Boost Level", value=guild.premium_tier, inline=True)
    embed.add_field(name="Boost Count", value=guild.premium_subscription_count, inline=True)
    embed.add_field(name="Server ID", value=guild.id, inline=True)
    
    await ctx.respond(embed=embed)

@bot.slash_command(name="botinfo", description="Get information about the bot")
async def botinfo_command(ctx):
    embed = discord.Embed(title="🤖 Bot Information", color=Colors.PRIMARY)
    embed.set_thumbnail(url=bot.user.display_avatar.url)
    
    embed.add_field(name="Bot Name", value=bot.user.name, inline=True)
    embed.add_field(name="Bot ID", value=bot.user.id, inline=True)
    embed.add_field(name="Created", value=bot.user.created_at.strftime("%B %d, %Y"), inline=True)
    
    embed.add_field(name="Servers", value=len(bot.guilds), inline=True)
    embed.add_field(name="Users", value=len(bot.users), inline=True)
    embed.add_field(name="Commands", value=len(bot.slash_commands), inline=True)
    
    embed.add_field(name="Python Version", value="3.8+", inline=True)
    embed.add_field(name="discord.py Version", value=discord.__version__, inline=True)
    embed.add_field(name="Latency", value=f"{round(bot.latency * 1000)}ms", inline=True)
    
    embed.set_footer(text="Made with ❤️ using discord.py")
    await ctx.respond(embed=embed)

@bot.slash_command(name="clear", description="Clear messages from the channel")
@commands.has_permissions(manage_messages=True)
async def clear_command(ctx, amount: int = 10):
    if amount > 100:
        await ctx.respond("❌ Cannot clear more than 100 messages at once!")
        return
    
    deleted = await ctx.channel.purge(limit=amount)
    embed = discord.Embed(
        title="🧹 Messages Cleared",
        description=f"Deleted {len(deleted)} messages",
        color=Colors.SUCCESS
    )
    await ctx.respond(embed=embed, ephemeral=True)

@bot.slash_command(name="code", description="Generate fake Discord gift codes (for entertainment)")
async def generate_codes_command(ctx, quantity: int = 1):
    if quantity > 10:
        await ctx.respond("❌ Maximum 10 codes per command!")
        return
    
    codes = [generate_fake_gift_code() for _ in range(quantity)]
    
    embed = discord.Embed(
        title="🎁 Fake Gift Codes Generated",
        description="⚠️ **These are FAKE codes for entertainment only!**\n\n" + "\n".join(codes),
        color=Colors.WARNING
    )
    embed.set_footer(text="These codes are not real and will not work!")
    
    await ctx.respond(embed=embed)

@bot.slash_command(name="setwelcome", description="Set the welcome channel for new members")
@commands.has_permissions(administrator=True)
async def setwelcome_command(ctx, channel: discord.TextChannel):
    server_configs[ctx.guild.id] = server_configs.get(ctx.guild.id, {})
    server_configs[ctx.guild.id]['welcome_channel'] = channel.id
    
    embed = discord.Embed(
        title="✅ Welcome Channel Set",
        description=f"Welcome messages will now be sent to {channel.mention}",
        color=Colors.SUCCESS
    )
    await ctx.respond(embed=embed)

# Run the bot
if __name__ == "__main__":
    if not TOKEN:
        print("❌ No bot token found! Please set DISCORD_TOKEN in your .env file")
    else:
        bot.run(TOKEN)
