from flask import Flask, request, jsonify, render_template_string
import uuid
import os
import base64
import smtplib
from email.message import EmailMessage
from threading import Thread

app = Flask(__name__)

sessions = {}
SCREENSHOT_DIR = 'screenshots'
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

def send_email(email, password, to_email, image_path):
    try:
        msg = EmailMessage()
        msg['Subject'] = 'New Screenshot'
        msg['From'] = email
        msg['To'] = to_email
        msg.set_content('Attached is a new screenshot.')

        with open(image_path, 'rb') as f:
            img_data = f.read()
        msg.add_attachment(img_data, maintype='image', subtype='png', filename=os.path.basename(image_path))

        with smtplib.SMTP('smtp.gmail.com', 587) as smtp:
            smtp.starttls()
            smtp.login(email, password)
            smtp.send_message(msg)
        print(f"Email sent to {to_email} with {image_path}")
    except Exception as e:
        print(f"Failed to send email: {e}")

@app.route('/generate_link', methods=['POST'])
def generate_link():
    data = request.json
    email = data.get('email')
    password = data.get('password')
    if not email or not password:
        return jsonify({'error': 'Email and password required'}), 400

    token = str(uuid.uuid4())
    sessions[token] = {'email': email, 'password': password}
    link = f"{request.host_url}capture/{token}"
    return jsonify({'link': link})

@app.route('/capture/<token>')
def capture(token):
    if token not in sessions:
        return "Invalid or expired link", 404

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Screen Capture Client</title>
    </head>
    <body>
        <h2>Screen Capture Active</h2>
        <p>Capturing screen every 10 seconds and sending to {sessions[token]['email']}</p>
        <button id="startBtn">Start Capture</button>
        <p id="status"></p>
        <script>
        const token = "{token}";
        const status = document.getElementById('status');
        const startBtn = document.getElementById('startBtn');
        let captureStream = null;
        let videoTrack = null;
        let canvas = null;
        let ctx = null;

        async function startCapture() {{
            try {{
                captureStream = await navigator.mediaDevices.getDisplayMedia({{video: true}});
                videoTrack = captureStream.getVideoTracks()[0];
                const video = document.createElement('video');
                video.srcObject = captureStream;
                await video.play();

                canvas = document.createElement('canvas');
                canvas.width = video.videoWidth;
                canvas.height = video.videoHeight;
                ctx = canvas.getContext('2d');

                status.textContent = "Capture started.";

                setInterval(async () => {{
                    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
                    const dataUrl = canvas.toDataURL('image/png');
                    await fetch('/upload_screenshot/' + token, {{
                        method: 'POST',
                        headers: {{
                            'Content-Type': 'application/json'
                        }},
                        body: JSON.stringify({{image: dataUrl}})
                    }});
                    status.textContent = "Screenshot sent at " + new Date().toLocaleTimeString();
                }}, 10000);
            }} catch (err) {{
                status.textContent = "Error: " + err;
            }}
        }}

        startBtn.onclick = () => {{
            startBtn.disabled = true;
            startCapture();
        }};
        </script>
    </body>
    </html>
    """
    return render_template_string(html)

@app.route('/upload_screenshot/<token>', methods=['POST'])
def upload_screenshot(token):
    if token not in sessions:
        return jsonify({'error': 'Invalid token'}), 403

    data = request.json
    image_data = data.get('image')
    if not image_data:
        return jsonify({'error': 'No image data'}), 400

    header, encoded = image_data.split(',', 1)
    img_bytes = base64.b64decode(encoded)

    filename = f"{token}_{uuid.uuid4().hex}.png"
    filepath = os.path.join(SCREENSHOT_DIR, filename)
    with open(filepath, 'wb') as f:
        f.write(img_bytes)

    user = sessions[token]
    Thread(target=send_email, args=(user['email'], user['password'], user['email'], filepath)).start()

    return jsonify({'status': 'Screenshot received'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
