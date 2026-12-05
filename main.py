
import os
import subprocess
import tempfile
from flask import Flask, request, send_file, render_template_string

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 110 * 1024 * 1024

PAGE = """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>WhatsApp HD Processor</title>
</head>
<body style="font-family:Arial;text-align:center;padding:25px">
<h2>WhatsApp HD Processor</h2>
<p>Select your video (maximum 100MB)</p>
<form action="/process" method="post" enctype="multipart/form-data">
<input type="file" name="video" accept="video/*" required>
<br><br>
<button type="submit">Upload & Process HD</button>
</form>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(PAGE)

@app.route("/process", methods=["POST"])
def process():
    video = request.files.get("video")
    if not video or not video.filename:
        return "Please select a video", 400

    with tempfile.TemporaryDirectory() as folder:
        source = os.path.join(folder, "input")
        output = os.path.join(folder, "WhatsApp_HD.mp4")
        video.save(source)

        command = [
            "ffmpeg", "-y", "-i", source,
            "-map", "0:v:0", "-map", "0:a?",
            "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart",
            output
        ]

        result = subprocess.run(command, capture_output=True)

        if result.returncode != 0:
            return "Video processing failed. Please try another video.", 500

        return send_file(
            output,
            as_attachment=True,
            download_name="WhatsApp_HD.mp4"
        )

@app.errorhandler(413)
def too_large(error):
    return "Video exceeds the 100MB limit.", 413

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
