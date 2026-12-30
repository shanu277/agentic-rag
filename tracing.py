import logging
import os

from dotenv import load_dotenv

load_dotenv(".env")

tracing_is_on = False
if os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"):
    tracing_is_on = True
else:
    os.environ["LANGFUSE_TRACING_ENABLED"] = "false"

from langfuse import get_client, observe

if not tracing_is_on:
    logging.getLogger("langfuse").setLevel(logging.CRITICAL)

if __name__ == "__main__":
    if not tracing_is_on:
        print("Tracing is OFF (no keys in .env). Nothing is sent.")
    elif get_client().auth_check():
        print("Tracing is ON and the keys work.")
    else:
        print("The keys do not work. Please check the .env file.")
