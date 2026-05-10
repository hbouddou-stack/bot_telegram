"""
Entry point — lancez le bot avec :  python main.py
Le fichier .env est chargé automatiquement si présent.
"""
import asyncio
from dotenv import load_dotenv

load_dotenv()

from bot import main

if __name__ == "__main__":
    asyncio.run(main())
