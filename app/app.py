from flask import Flask
import os

app = Flask(__name__)

APP_ENV = os.getenv("APP_ENV", "development")
APP_VERSION = os.getenv("APP_VERSION", "2.0")
APP_MESSAGE = os.getenv("APP_MESSAGE", "Hello from Kubernetes!")

@app.route("/")
def home():
    return {
        "message": APP_MESSAGE,
        "environment": APP_ENV,
        "version": APP_VERSION
    }

@app.route("/health")
def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
