import os
from flask import Flask, render_template, request, jsonify, url_for
from werkzeug.utils import secure_filename
from gtts import gTTS
from dotenv import load_dotenv
import random
import string
load_dotenv()
from groq import Groq
from flask_cors import CORS



print("THIS app.py IS RUNNING")

app = Flask(__name__)
CORS(app)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['ALLOWED_EXTENSIONS'] = {'webm', 'wav', 'mp3', 'm4a'}

groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


def transcribe_audio_groq(filepath):
    with open(filepath, "rb") as f:
        response = groq_client.audio.transcriptions.create(
            model="whisper-large-v3-turbo",
            file=f,
        )
        return response.text


def get_answer_groq(question):
    response = groq_client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
           {"role": "system", "content": "You are a helpful agriculture chatbot for Indian farmers."},
            {"role": "user", "content": "Give a Brief Of Agriculture Seasons in India"},
            {"role": "system", "content":
             "In India, the agricultural season consists of three major seasons: the Kharif (monsoon), the Rabi (winter), and the Zaid (summer)..."},
            {"role": "user", "content": question}
        ],
    )
    return response.choices[0].message.content


def text_to_audio(text, filename):
    tts = gTTS(text)
    audio_path = os.path.join("static/audio", f"{filename}.mp3")
    tts.save(audio_path)
    return audio_path


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/chat', methods=['POST'])
def chat():
    if 'audio' in request.files:
        audio = request.files['audio']
        if audio and allowed_file(audio.filename):
            filename = secure_filename(audio.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            audio.save(filepath)
            transcription = transcribe_audio_groq(filepath)
            answer = get_answer_groq(transcription)
            voice_filename = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
            text_to_audio(answer, voice_filename)
            return jsonify({
                'text': f"🎤 Transcribed: {transcription}\n\n🤖 Answer: {answer}",
                'voice': url_for('static', filename='audio/' + voice_filename + '.mp3')
            })

    elif 'text' in request.form:
        question = request.form['text']
        answer = get_answer_groq(question)
        voice_filename = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        text_to_audio(answer, voice_filename)
        return jsonify({
            'text': answer,
            'voice': url_for('static', filename='audio/' + voice_filename + '.mp3')
        })

    return jsonify({'text': 'No valid input found'}), 400


@app.route('/ai/assistant', methods=["POST"])
def ai_assistant():
    question = None

    # CASE 1: Audio input
    if "audio" in request.files:
        audio = request.files["audio"]
        if audio and allowed_file(audio.filename):
            filename = secure_filename(audio.filename)
            filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            audio.save(filepath)
            question = transcribe_audio_groq(filepath)

    # CASE 2: Text input
    elif "text" in request.form:
        question = request.form["text"]

    if not question:
        return jsonify({"error": "No input provided"}), 400

    # Get AI answer
    answer = get_answer_groq(question)

    # Convert answer to speech ONLY if audio was provided
    audio_url = None
    if "audio" in request.files:
        voice_filename = ''.join(
            random.choices(string.ascii_uppercase + string.digits, k=8)
        )
        audio_path = text_to_audio(answer, voice_filename)
        audio_url = f"http://127.0.0.1:5055/static/audio/{voice_filename}.mp3"

    return jsonify({
        "question": question,
        "answer": answer,
        "audio_url": audio_url
    })

@app.route("/ping")
def ping():
    return "pong"


if __name__ == '__main__':
    os.makedirs("uploads", exist_ok=True)
    os.makedirs("static/audio", exist_ok=True)
    app.run(host="0.0.0.0", port=5055, debug=True)
