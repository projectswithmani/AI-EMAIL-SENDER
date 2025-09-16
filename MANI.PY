from dotenv import load_dotenv
import os
import requests
import json
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import traceback
import pyttsx3
import speech_recognition as sr
import time
from difflib import SequenceMatcher

# Initialize text-to-speech
engine = pyttsx3.init()
def speak(text):
    engine.say(text)
    engine.runAndWait()

# Function to check similarity
def is_similar(word1, word2, threshold=0.6):
    ratio = SequenceMatcher(None, word1, word2).ratio()
    return ratio >= threshold

# Load environment variables
load_dotenv()
from_email = os.getenv("EMAIL_ADDRESS")
app_password = os.getenv("EMAIL_PASSWORD")
gemini_api_key = os.getenv("GEMINI_API_KEY")
to_email = os.getenv("TO_email")

# Gemini API call with system prompt and HTML formatting
def get_gemini_response(query, api_key):
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
    headers = {
        'Content-Type': 'application/json',
        'X-goog-api-key': api_key
    }
    data = {
        "contents": [
            {
                "parts": [
                    {
                        "text": f"System: You are an assistant that provides well-structured, detailed information. Format the output as HTML with headings, paragraphs, and bullet points where needed. Avoid cutting off content. User asked: {query}. Provide complete info."
                    }
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 1000
        }
    }

    response = requests.post(url, headers=headers, json=data)
    if response.status_code == 200:
        result = response.json()
        text = result['candidates'][0]['content']['parts'][0]['text']
        return text
    else:
        print("Error:", response.status_code, response.text)
        return "<p>Sorry, I couldn't generate the content.</p>"

# Send email with HTML content
def send_email(subject, body, from_email, app_password, to_email):
    try:
        msg = MIMEMultipart()
        msg['From'] = from_email
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'html'))  # Send as HTML

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(from_email, app_password)
            server.sendmail(from_email, to_email, msg.as_string())
        print("Email sent successfully!")
        speak("Boss, email sent! Please check.")
    except Exception as e:
        print(f"Failed to send email: {e}")
        traceback.print_exc()
        speak("Failed to send email boss.")

# Listen to microphone input once
def listen_once(prompt=None, timeout=8, phrase_time_limit=15):
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        if prompt:
            print(prompt)
            speak(prompt)
        recognizer.adjust_for_ambient_noise(source, duration=2.5)  # better for noisy env
        try:
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
            text = recognizer.recognize_google(audio)
            print(f"You said: {text}")
            return text.lower()
        except sr.WaitTimeoutError:
            print("Listening timed out.")
            return ""
        except sr.UnknownValueError:
            print("Sorry, I did not understand.")
            return ""
        except sr.RequestError as e:
            print(f"Could not request results; {e}")
            speak("Could not process your request boss.")
            return ""

# Main function
def main():
    speak("Jarvis is now running. Say 'Jarvis' to activate.")
    while True:
        # IDLE MODE — wait for "jarvis"
        while True:
            print("Idle mode. Listening for activation...")
            text = listen_once(timeout=10, phrase_time_limit=5)
            if text == "":
                continue
            if "exit" in text or "quit" in text or "stop" in text:
                speak("Goodbye boss!")
                print("Exiting...")
                return
            if is_similar(text, "jarvis"):
                speak("Yes boss, tell me.")
                break

        # Listen for the query, retry up to 3 times
        query_text = ""
        for _ in range(3):
            query_text = listen_once("Yes boss, please tell me the query.", timeout=10, phrase_time_limit=20)
            if query_text != "":
                break
            else:
                print("Didn't catch that, retrying...")
                speak("Didn't catch that, boss. Please repeat.")

        if query_text == "":
            speak("Didn't catch that after multiple tries. Going back to idle mode.")
            print("Returning to idle mode.")
            continue
        if "exit" in query_text or "quit" in query_text or "stop" in query_text:
            speak("Goodbye boss!")
            print("Exiting...")
            return

        # Process and send email
        subject = f"Information about: {query_text}"
        body = get_gemini_response(query_text, gemini_api_key)
        send_email(subject, body, from_email, app_password, to_email)

        # Feedback & delay before returning to idle mode
        print("Email sent. Pausing before returning to idle mode.")
        speak("Boss, email sent! Please check.")
        time.sleep(4)

        speak("Waiting for the next command. Say 'Jarvis' to activate.")
        print("Idle mode. Say 'Jarvis' to activate again.")

if __name__ == "__main__":
    main()
