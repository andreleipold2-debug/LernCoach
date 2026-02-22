import streamlit as st
import google.generativeai as genai
import os
import base64
import asyncio
from datetime import datetime
from dotenv import load_dotenv
from streamlit_mic_recorder import speech_to_text
import edge_tts
from streamlit_confetti import confetti

# --- 1. SETUP ---
load_dotenv(override=True)
gemini_key = os.getenv("GEMINI_API_KEY")

if gemini_key:
    genai.configure(api_key=gemini_key)
    model = genai.GenerativeModel('models/gemini-flash-latest')

# --- 2. WER-IST-WER PROFIL-DATEN ---
PROFILE = {
    "luca": {
        "name": "Luca (1. Klasse)",
        "prompt": "Du bist ein lieber Lehrer für Luca (1. Klasse). Erkläre einfach, nutze Bilder im Kopf, lobe viel.",
        "voice": "de-DE-KatjaNeural",
        "emojis": ["⭐", "🦁", "🎨", "🍎"],
        "file": "tagebuch_luca.txt"
    },
    "lenny": {
        "name": "Lenny (4. Klasse)",
        "prompt": "Du bist ein motivierender Förderlehrer für Lenny (4. Klasse). Kurze Sätze, kleine Schritte.",
        "voice": "de-DE-AmalaNeural",
        "emojis": ["🌟", "📚", "🚀", "💡"],
        "file": "tagebuch_lenny.txt"
    },
    "andre": {
        "name": "André (Pflegefachkraft)",
        "prompt": "Du bist ein medizinischer Fachdozent für André. Nutze Fachterminologie und Fallbeispiele.",
        "voice": "de-DE-ConradNeural",
        "emojis": ["🏥", "🩺", "💪", "✅"],
        "file": "tagebuch_andre.txt"
    }
}

# --- 3. APP DESIGN ---
st.set_page_config(page_title="LernCoach", page_icon="🎓", layout="centered")

st.markdown("""
    <style>
    .stButton>button { width: 100%; height: 3.5em; font-size: 20px !important; border-radius: 20px; background-color: #4CAF50; color: white; border: none; }
    .stApp { background-color: #f0f2f6; }
    .stChatMessage { border-radius: 20px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
    .active-user { background-color: #e1f5fe; padding: 10px; border-radius: 10px; border-left: 5px solid #03a9f4; margin-bottom: 20px; }
    </style>
    """, unsafe_allow_html=True)

# --- 4. FUNKTIONEN ---
def schreibe_tagebuch(name, eintrag, datei):
    zeit = datetime.now().strftime("%d.%m.%Y %H:%M")
    with open(datei, "a", encoding="utf-8") as f:
        f.write(f"{zeit}: {eintrag}\n")

def lese_tagebuch(datei):
    if os.path.exists(datei):
        with open(datei, "r", encoding="utf-8") as f:
            zeilen = f.readlines()
            return zeilen[-5:] 
    return ["Noch keine Einträge vorhanden."]

async def generate_edge_tts(text, voice):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save("output.mp3")

def speak_free(text, voice):
    try:
        asyncio.run(generate_edge_tts(text, voice))
        with open("output.mp3", "rb") as f:
            data = f.read()
            b64 = base64.b64encode(data).decode()
            st.markdown(f'<audio autoplay="true"><source src="data:audio/mp3;base64,{b64}" type="audio/mp3"></audio>', unsafe_allow_html=True)
    except Exception as e:
        st.error(f"Sprachfehler: {e}")

# --- 5. INITIALISIERUNG GEDÄCHTNIS ---
if "active_user" not in st.session_state:
    st.session_state.active_user = None # Noch niemand angemeldet
if "messages" not in st.session_state:
    st.session_state.messages = []

# --- 6. SEITENLEISTE ---
with st.sidebar:
    st.header("📖 Schlau-Bücher")
    for key, info in PROFILE.items():
        with st.expander(f"Erfolge von {info['name']}"):
            eintraege = lese_tagebuch(info['file'])
            for e in eintraege:
                st.markdown(f"<p style='font-size:12px;'>{e}</p>", unsafe_allow_html=True)
    
    st.markdown("---")
    if st.session_state.active_user:
        st.write("Aktuell lernt:")
        st.info(PROFILE[st.session_state.active_user]["name"])
        if st.button("Nutzer wechseln"):
            st.session_state.active_user = None
            st.rerun()

# --- 7. HAUPTBEREICH ---
st.title("🎓 Mein Lerncoach")

# WENN NOCH NIEMAND ANGEMELDET IST
if not st.session_state.active_user:
    st.subheader("Hallo! Wer möchte heute lernen?")
    st.write("Sag einfach deinen Namen (Luca, Lenny oder André) oder schreib ihn auf.")
    
    login_input = speech_to_text(language='de', start_prompt="🎙️ SAG DEINEN NAMEN", stop_prompt="✅ FERTIG", key='login_mic')
    login_text = st.chat_input("Oder tipp deinen Namen hier...")
    login_final = login_input if login_input else login_text

    if login_final:
        # Kurze Analyse, wer es ist
        test = login_final.lower()
        if "luca" in test: st.session_state.active_user = "luca"
        elif "lenny" in test: st.session_state.active_user = "lenny"
        elif "andre" in test or "andré" in test: st.session_state.active_user = "andre"
        
        if st.session_state.active_user:
            st.rerun()
        else:
            st.warning("Entschuldigung, ich habe den Namen nicht erkannt. Sag bitte Luca, Lenny oder André.")
    st.stop() # App stoppt hier, bis jemand angemeldet ist

# WENN JEMAND ANGEMELDET IST
aktives_profil = PROFILE[st.session_state.active_user]

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Eingabe für den aktiven Nutzer
st.write("---")
sprach_input = speech_to_text(language='de', start_prompt=f"🎙️ FRAGE STELLEN ({aktives_profil['name']})", stop_prompt="✅ ABSENDEN", key='mic')
user_text = st.chat_input("Schreib hier...")
final_input = sprach_input if sprach_input else user_text

if final_input:
    confetti(emojis=aktives_profil["emojis"]) 
    schreibe_tagebuch(aktives_profil['name'], final_input[:50], aktives_profil['file'])
    
    st.session_state.messages.append({"role": "user", "content": final_input})
    with st.chat_message("user"):
        st.markdown(final_input)

    with st.chat_message("assistant"):
        try:
            response = model.generate_content(f"{aktives_profil['prompt']}\n\nFrage: {final_input}")
            ki_text = response.text
            st.markdown(ki_text)
            st.session_state.messages.append({"role": "assistant", "content": ki_text})
            speak_free(ki_text, aktives_profil["voice"])
        except Exception as e:
            st.error(f"Fehler: {e}")