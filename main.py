
import os
import requests
import subprocess
import tempfile
import threading
from flask import Flask, request

app = Flask(__name__)

TOKEN = os.environ["BOT_TOKEN"]
API = f"https://api.telegram.org/bot{TOKEN}"

def send_message(chat_id, text):
    requests.post(f"{API}/sendMessage", json={
        "chat_id": chat_id,
        "text": text
    })

def process_video(chat_id, file_id):
    with tempfile.TemporaryDirectory() as folder:
        source = f"{folder}/input.mp4"
        output = f"{folder}/output.mp4"

        info = requests.get(
            f"{API}/getFile",
            params={"file_id": file_id}
        ).json()

        if not info.get("ok"):
            send_message(chat_id, "Maaf, tak dapat membaca video.")
            return

        file_path = info["result"]["file_path"]
        url = f"https://api.telegram.org/file/bot{TOKEN}/{file_path}"

        video = requests.get(url)
        with open(source, "wb") as f:
            f.write(video.content)

        subprocess.run([
            "ffmpeg", "-y", "-i", source,
            "-vf", "scale=1080:1920:force_original_aspect_ratio=decrease",
            "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart",
            output
        ], check=True)

        with open(output, "rb") as f:
            result = requests.post(
                f"{API}/sendVideo",
                data={"chat_id": chat_id},
                files={"video": f}
            )

        if not result.ok:
            send_message(chat_id, "Video siap diproses tetapi gagal dihantar.")

def handle_update(update):
    message = update.get("message", {})
    chat_id = message.get("chat", {}).get("id")

    if not chat_id:
        return

    video = message.get("video")

    if video:
        if video.get("file_size", 0) > 20 * 1024 * 1024:
            send_message(chat_id, "Video terlalu besar. Had sementara ialah 20MB.")
            return

        send_message(chat_id, "Video diterima! Sedang proses HD... 🎬")
        threading.Thread(
            target=process_video,
            args=(chat_id, video["file_id"]),
            daemon=True
        ).start()
    else:
        send_message(chat_id, "Hantar video kepada saya untuk diproses.")

@app.route("/", methods=["GET"])
def home():
    return "WhatsApp HD Bot is running!"

@app.route("/webhook", methods=["POST"])
def webhook():
    update = request.get_json(silent=True) or {}
    threading.Thread(
        target=handle_update,
        args=(update,),
        daemon=True
    ).start()
    return "OK", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
