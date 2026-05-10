import aiohttp, asyncio

async def test():
    try:
        async with aiohttp.ClientSession() as s:
            async with s.get("https://api.telegram.org/bot8715387097:AAHU4NBz1P-2nrSvaNtQex3fM96Oc_zqPus/getMe") as r:
                data = await r.json()
                print("SUCCESS:", data)
    except Exception as e:
        print("ERROR:", type(e).__name__, e)

asyncio.run(test())
