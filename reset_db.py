import sys
sys.path.append('deadline-bot')
from app import init_db

init_db()
print("Database reset successfully.")
