# scvoice2 - Multilingual Voice Alert System for SeisComP

**Author:** Mustafa Comoglu  
**Email:** comoglu@gmail.com  
**License:** GNU Affero General Public License v3.0

scvoice2 is an enhanced version of SeisComP's `scvoice` module with comprehensive multilingual support. It provides real-time voice alerts for seismic events in 6 languages.

## Features

- **7 Language Support**: English, Turkish, German, Spanish, Indonesian, Arabic, French
- **Complete Translation**: All text including time expressions, magnitudes, and event descriptions
- **Language-Aware Formatting**: Proper word order for each language
- **Flexible TTS**: Works with Google TTS (gTTS) with offline espeak fallback
- **SeisComP Integration**: Drop-in replacement for scvoice with additional features

## Supported Languages

| Code | Language | Example Output |
|------|----------|----------------|
| `en` | English | "earthquake, 5 minutes ago, Southern California, magnitude 5.2, depth 10 kilometers" |
| `tr` | Turkish (Türkçe) | "deprem, 5 dakika önce, Ege Denizi, büyüklük 5.2, derinlik 10 kilometre" |
| `de` | German (Deutsch) | "Erdbeben, vor 5 Minuten, Süddeutschland, Magnitude 5.2, Tiefe 10 Kilometer" |
| `es` | Spanish (Español) | "terremoto, hace 5 minutos, Costa de Chile, magnitud 5.2, profundidad 10 kilómetros" |
| `id` | Indonesian | "gempa bumi, 5 menit yang lalu, Sumatra Barat, magnitudo 5.2, kedalaman 10 kilometer" |
| `ar` | Arabic (العربية) | "زلزال, منذ 5 دقائق, البحر الأحمر, القوة 5.2, العمق 10 كيلومتر" |
| `fr` | French (Français) | "séisme, il y a 5 minutes, Alpes françaises, magnitude 5.2, profondeur 10 kilomètres" |

## Installation

### Requirements

- SeisComP 5 or later
- Python 3.6+
- gTTS (optional, for Google TTS): `pip3 install gtts`
- mpg123 (optional, for audio playback): `apt-get install mpg123`
- espeak (optional, for offline fallback): `apt-get install espeak`
- flinnengdahl library https://github.com/jsaul/flinnengdahl

### Quick Install

```bash
# Copy main executable
sudo cp bin/scvoice2.py /opt/seiscomp/bin/scvoice2
sudo chmod +x /opt/seiscomp/bin/scvoice2

# Copy module description
sudo cp descriptions/scvoice2.xml /opt/seiscomp/etc/descriptions/

# Copy documentation
sudo cp doc/scvoice2.rst /opt/seiscomp/share/doc/seiscomp/

# Copy init file
sudo cp etc/scvoice2.py /opt/seiscomp/etc/init/

# Copy sample TTS script
sudo cp scripts/event_tts.py /opt/seiscomp/share/scripts/
sudo chmod +x /opt/seiscomp/share/scripts/event_tts.py

# Enable the module
seiscomp enable scvoice2

# Configure for Turkish (example)
echo "scvoice2.language = tr" | sudo tee -a /opt/seiscomp/etc/global.cfg
echo "scvoice2.scripts.event = /opt/seiscomp/share/scripts/event_tts.py" | sudo tee -a /opt/seiscomp/etc/global.cfg

# Start
seiscomp start scvoice2
```

## Configuration

Add to `/opt/seiscomp/etc/global.cfg`:

```ini
# Language setting
scvoice2.language = tr

# Event script
scvoice2.scripts.event = /opt/seiscomp/share/scripts/event_tts.py

# Treat first-seen events as new
scvoice2.firstNew = true
```

## Usage

```bash
# Start as daemon
seiscomp start scvoice2

# Test with specific language
scvoice2 --language tr --debug

# Check status
seiscomp status scvoice2
```

## Credits

- **Original scvoice**: GFZ Potsdam, SeisComP Development Team
- **scvoice2 Enhancements**: Mustafa Comoglu

## License

GNU Affero General Public License v3.0

See LICENSE file for details.

---

**Version**: 1.0.0  
**GitHub**: https://github.com/comoglu/scvoice2
