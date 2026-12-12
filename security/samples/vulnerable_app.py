# Deliberately unsafe demo code for testing the security task force. Do not deploy.
import os
import pickle
import sqlite3
import subprocess

from flask import Flask, request, send_file

app = Flask(__name__)
API_KEY = "sk-live-1234567890abcdef"
DB = sqlite3.connect("users.db", check_same_thread=False)


@app.route("/user")
def get_user():
    name = request.args.get("name", "")
    rows = DB.execute(f"SELECT id, email FROM users WHERE name = '{name}'").fetchall()
    return {"rows": rows}


@app.route("/ping")
def ping():
    host = request.args.get("host", "127.0.0.1")
    out = subprocess.check_output("ping -c 1 " + host, shell=True)
    return out


@app.route("/download")
def download():
    filename = request.args.get("file")
    return send_file(os.path.join("/srv/uploads", filename))


@app.route("/session", methods=["POST"])
def load_session():
    return {"session": str(pickle.loads(request.data))}


@app.route("/health")
def health():
    return {"ok": True}
