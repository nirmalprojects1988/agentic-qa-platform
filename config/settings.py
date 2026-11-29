import os
from dotenv import load_dotenv

load_dotenv()


class Settings:

    BASE_URL = os.getenv("BASE_URL")

    if not BASE_URL:
        raise ValueError("BASE_URL is missing in .env")