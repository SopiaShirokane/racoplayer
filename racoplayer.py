import requests
import json
import ast
import sqlite3
import subprocess
import yt_dlp
import shlex
import os

API_KEY = os.getenv("API_KEY")

response = requests.get(
    "https://www.googleapis.com/youtube/v3/playlistItems?part=snippet&playlistId=PLWzEr1iWdJ1jQwJL0OXHS_Z1AgLR5rAa7&maxResults=50",
    params={"key": API_KEY})

con = sqlite3.connect("music.db")
cur = con.cursor()

cur.execute("DROP TABLE IF EXISTS music")
cur.execute(
    """CREATE TABLE IF NOT EXISTS music (
    title TEXT NOT NULL,
    url TEXT NOT NULL
)""")

original = ["ルミナス / 音ノ瀬らこ (Official MV)", "MklYo2c3QmM"]
cur.execute("INSERT INTO music (title, url) VALUES (?, ?)", (original[0], original[1]))

for item in response.json()["items"]:
    title = item["snippet"]["title"]
    url = item['snippet']['resourceId']['videoId']
    cur.execute("INSERT INTO music (title, url) VALUES (?, ?)", (title, url))

con.commit()

YDL_OPTIONS = {
    "format": "bestaudio/best",
    "quiet": True,
    "no_warnings": True,
    "noplaylist": True,
}

def get_random_song():
    with sqlite3.connect("music.db") as connection:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT title, url FROM music ORDER BY RANDOM() LIMIT 1"
        )

        return cursor.fetchone()

def extract_audio(video_id):
    url = f"https://www.youtube.com/watch?v={video_id}"
    with yt_dlp.YoutubeDL(YDL_OPTIONS) as ydl:

        info = ydl.extract_info(
            url,
            download=False
        )

        return {
            "title": info["title"],
            "url": info["url"],
            "http_headers": info.get("http_headers", {})
        }

audio_info = extract_audio(get_random_song()[1])
    
try:
    headers = "".join(
        f"{key}: {value}\r\n"
    for key, value in audio_info["http_headers"].items()
    )

    if headers:
        headers += "\r\n"
except Exception as error:
    print(f"Error creating headers: {error}")

print(f"Now playing: 🎵 {audio_info['title']}")

subprocess.run([
    "ffplay",
    "-reconnect", "1",
    "-reconnect_streamed", "1",
    "-reconnect_delay_max", "10",
    "-hide_banner",
    "-loglevel", "error",
    "-i", audio_info["url"],
    "-vn",
    "-af", "volume=0.5",
    "-autoexit",
    "-nodisp",
    "-fflags", "nobuffer",
    "-flags", "low_delay",
])
