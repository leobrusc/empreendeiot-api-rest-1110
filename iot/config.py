import os


MAX_ATTEMPTS = int(os.getenv("MAX_ATTEMPTS", "3"))
RETRY_DELAY_MS = int(os.getenv("RETRY_DELAY_MS", "5000"))

if MAX_ATTEMPTS < 1:
    raise ValueError("MAX_ATTEMPTS deve ser maior que zero")

if RETRY_DELAY_MS < 1:
    raise ValueError("RETRY_DELAY_MS deve ser maior que zero")
