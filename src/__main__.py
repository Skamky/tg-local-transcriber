"""Точка входа для запуска через: python -m src"""

from src.main import main

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())