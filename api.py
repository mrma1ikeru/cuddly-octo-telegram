import aiohttp
from deep_translator import GoogleTranslator

API_URL = "https://v2.jokeapi.dev/joke/Any"


async def get_api_anecdote():
    async with aiohttp.ClientSession() as session:
        async with session.get(API_URL) as resp:
            data = await resp.json()

            if data.get("type") == "single":
                text = data.get("joke")
            else:
                text = f"{data.get('setup')}\n{data.get('delivery')}"

            # перевод
            try:
                text = GoogleTranslator(source='auto', target='ru').translate(text)
            except Exception:
                pass

            return text

