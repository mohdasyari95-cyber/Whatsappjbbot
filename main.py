
import os
import shutil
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
        return "Please select a video.", 400

    folder = tempfile.mkdtemp()
    source = os.path.join(folder, "input_video")
    output = os.path.join(folder, "WhatsApp_HD.mp4")

    try:
        video.save(source)

        command = [
            "ffmpeg", "-y", "-i", source,
            "-map", "0:v:0", "-map", "0:a?",
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-crf", "20",
            "-threads", "1",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart",
            output
        ]

        result = subprocess.run(
            command,
            capture_output=True,
            timeout=3600
        )

        if result.returncode != 0:
            shutil.rmtree(folder, ignore_errors=True)
            return "Video processing failed.", 500

        response = send_file(
            output,
            as_attachment=True,
            download_name="WhatsApp_HD.mp4"
        )

        response.call_on_close(
            lambda: shutil.rmtree(folder, ignore_errors=True)
        )

        return response

    except subprocess.TimeoutExpired:
        shutil.rmtree(folder, ignore_errors=True)
        return "Processing took too long.", 500

    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        return "An error occurred while processing.", 500

@app.errorhandler(413)
def too_large(error):
    return "Video exceeds the 100MB limit.", 413

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
