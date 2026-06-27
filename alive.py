from flask import Flask, send_from_directory
from threading import Thread
import os

app = Flask('')

@app.route('/')
def main():
    return "Dont Forget To Subscribe"

@app.route('/static/<path:filename>')
def static_files(filename):
    return send_from_directory(
        os.path.join(os.path.dirname(__file__), 'static'), filename
    )

def run():
    app.run(host="0.0.0.0", port=5000)

def alive():
    server = Thread(target=run)
    server.start()
