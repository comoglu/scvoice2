#!/usr/bin/env python3
# -*- coding: utf-8 -*-
############################################################################
# Sample TTS script for scvoice_multi
# This script receives messages in the configured language from scvoice_multi
# and speaks them using Google TTS with fallback to espeak
############################################################################

import os
import sys
from gtts import gTTS

# --- CONFIGURATION ---
# Language will be auto-detected from the message content
# Fallback language if detection fails
FALLBACK_LANG = 'en'

# Path to attention sound (optional)
ATTENTION_SOUND = "/opt/seiscomp/share/client/attention.wav"

# Fallback TTS voice for espeak (if gTTS fails)
ESPEAK_VOICE = {
    'en': 'en-us',
    'tr': 'tr',
    'de': 'de',
    'es': 'es',
    'id': 'id',
    'ar': 'ar',
    'fr': 'fr'
}

# Language detection keywords
LANGUAGE_KEYWORDS = {
    'en': ['earthquake', 'magnitude', 'depth', 'kilometers', 'minutes', 'hours', 'ago'],
    'tr': ['deprem', 'büyüklük', 'derinlik', 'kilometre', 'dakika', 'saat', 'önce'],
    'de': ['Erdbeben', 'Magnitude', 'Tiefe', 'Kilometer', 'Minuten', 'Stunden', 'vor'],
    'es': ['terremoto', 'magnitud', 'profundidad', 'kilómetros', 'minutos', 'horas', 'hace'],
    'id': ['gempa bumi', 'magnitudo', 'kedalaman', 'kilometer', 'menit', 'jam', 'yang lalu'],
    'ar': ['زلزال', 'القوة', 'العمق', 'كيلومتر', 'دقائق', 'ساعات', 'منذ'],
    'fr': ['séisme', 'magnitude', 'profondeur', 'kilomètres', 'minutes', 'heures', 'il y a']
}
# ---------------------

def detect_language(text):
    """Auto-detect language from message content."""
    text_lower = text.lower()

    # Count keyword matches for each language
    scores = {}
    for lang, keywords in LANGUAGE_KEYWORDS.items():
        score = sum(1 for keyword in keywords if keyword.lower() in text_lower)
        if score > 0:
            scores[lang] = score

    # Return language with highest score, or fallback
    if scores:
        return max(scores, key=scores.get)
    return FALLBACK_LANG

def main():
    if len(sys.argv) < 2:
        print("Usage: event_tts_multi.py <message> [new_event_flag] [eventID] [arrival_count] [magnitude]")
        return 1

    # 1. Parse Input Parameters
    # $1 = message text (already in configured language)
    # $2 = new event flag (1=new, 0=update)
    # $3 = event ID
    # $4 = arrival count
    # $5 = magnitude

    message_text = sys.argv[1]

    # Split on pipe if present (some scripts use this format)
    if "|" in message_text:
        message_text = message_text.split('|')[0]

    # Auto-detect language from message content
    detected_lang = detect_language(message_text)

    # Optional: Add "event updated" prefix for updates
    if len(sys.argv) > 2 and sys.argv[2] == "0":
        # This is an update, not a new event
        update_prefixes = {
            'en': 'Event updated, ',
            'tr': 'Güncelleme, ',
            'de': 'Ereignis aktualisiert, ',
            'es': 'Evento actualizado, ',
            'id': 'Pembaruan, ',
            'ar': 'تحديث, ',
            'fr': 'Mise à jour, '
        }
        message_text = update_prefixes.get(detected_lang, 'Update, ') + message_text

    print(f"Alert: {message_text}")
    print(f"Language detected: {detected_lang}")

    # 2. Play Attention Sound (Local file, always works)
    if ATTENTION_SOUND and os.path.exists(ATTENTION_SOUND):
        os.system(f"mpg123 -q {ATTENTION_SOUND} &")

    # 3. Try Google TTS First
    try:
        # Attempt to connect to Google
        tts = gTTS(text=message_text, lang=detected_lang, slow=False)
        mp3_file = "/tmp/scvoice_multi_alert.mp3"
        tts.save(mp3_file)

        # If save was successful, play it
        print("Speaking via Google TTS...")
        os.system(f"mpg123 -q {mp3_file}")

        # Cleanup
        if os.path.exists(mp3_file):
            os.remove(mp3_file)

    except Exception as e:
        # 4. FALLBACK: Internet/Google failed
        print(f"Google TTS failed ({e}). Switching to espeak fallback.")

        # Clean the text slightly for espeak
        safe_text = message_text.replace("'", "")

        # Use espeak with appropriate voice
        espeak_voice = ESPEAK_VOICE.get(detected_lang, 'en-us')
        os.system(f'espeak -v {espeak_voice} -s 150 "{safe_text}"')

    return 0

if __name__ == "__main__":
    sys.exit(main())
