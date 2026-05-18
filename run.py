# run.py
import os
from dotenv import load_dotenv
from src import create_app

# Load local environment variable scopes early
load_dotenv()

app = create_app()

if __name__ == "__main__":
    # Host on 0.0.0.0 if deploying to an internal laboratory or staging server
    app.run(host="127.0.0.1", port=5000)
