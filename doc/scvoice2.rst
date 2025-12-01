scvoice2 is an enhanced version of :ref:`scvoice` with multilingual support.
It runs an external script whenever an event has been created or updated, with
support for voice alerts in multiple languages including English, Turkish,
German, and Spanish.

It can also run a script in case an amplitude of a particular type or a
preliminary origin (heads-up message) has been sent. The common purpose for
this tool is to play a sound or to convert a message to speech using external
tools like festival, espeak, or Google TTS (gTTS).

There are three possible trigger mechanisms for calling scripts:

* Event creation/update
* Amplitude creation
* Origin creation (with status = preliminary)

Although this tool was designed to alert the user acoustically it can also be
used to send e-mails, sms or to do any other kind of alert. scvoice2 can
only run one script per call type at a time!

Language Support
================

scvoice2 supports the following languages:

* **en** - English (default)
* **tr** - Turkish (Türkçe)
* **de** - German (Deutsch)
* **es** - Spanish (Español)
* **id** - Indonesian (Bahasa Indonesia)
* **ar** - Arabic (العربية)

The language setting affects all generated text including:

* Time expressions ("5 minutes ago" vs "5 dakika önce")
* Earthquake notifications ("earthquake" vs "deprem")
* Magnitude descriptions ("magnitude 5.2" vs "büyüklük 5.2")
* Depth information ("depth 10 kilometers" vs "derinlik 10 kilometre")

Configuration
=============

Set the language in your configuration file:

.. code-block:: sh

   # In ~/.seiscomp/scvoice2.cfg or SEISCOMP_ROOT/etc/scvoice2.cfg
   language = tr

Or via command line:

.. code-block:: sh

   scvoice2 --language tr


Examples
========


Event script with Turkish TTS
------------------------------

The following script uses Google TTS (gTTS) to speak alerts in Turkish.

.. important::
   When saving the scripts given below do not forget to set the executable
   bit otherwise scvoice2 cannot call the scripts. In Linux just run:

   .. code-block:: sh

      chmod +x /path/to/file


#. Install gTTS and mpg123:

   .. code-block:: sh

      pip3 install gtts
      sudo apt-get install mpg123

#. Save an executable script file, e.g., under :file:`~/.seiscomp/event_tts.py`:

   .. code-block:: python

      #!/usr/bin/env python3
      # -*- coding: utf-8 -*-

      import os
      import sys
      from gtts import gTTS

      # Configuration
      LANG = 'tr'  # Language code
      ATTENTION_SOUND = "/opt/seiscomp/share/client/attention.wav"

      def main():
          if len(sys.argv) < 2:
              return 1

          # Parse Input
          text_to_speak = sys.argv[1]
          if "|" in text_to_speak:
              text_to_speak = text_to_speak.split('|')[0]

          print(f"Alert: {text_to_speak}")

          # Play Attention Sound (optional)
          if ATTENTION_SOUND and os.path.exists(ATTENTION_SOUND):
              os.system(f"mpg123 -q {ATTENTION_SOUND} &")

          # Try Google TTS
          try:
              tts = gTTS(text=text_to_speak, lang=LANG, slow=False)
              mp3_file = "/tmp/seiscomp_alert.mp3"
              tts.save(mp3_file)

              print("Speaking via Google TTS...")
              os.system(f"mpg123 -q {mp3_file}")

              if os.path.exists(mp3_file):
                  os.remove(mp3_file)

          except Exception as e:
              # Fallback to espeak if internet fails
              print(f"Google TTS failed ({e}). Using espeak fallback.")
              safe_text = text_to_speak.replace("'", "")
              os.system(f'espeak -v tr -s 150 "{safe_text}"')

      if __name__ == "__main__":
          sys.exit(main())

#. Make it executable:

   .. code-block:: sh

      chmod +x ~/.seiscomp/event_tts.py

#. Configure scvoice2 in :file:`~/.seiscomp/scvoice2.cfg`:

   .. code-block:: sh

      language = tr
      scripts.event = /home/sysop/.seiscomp/event_tts.py


Event script with German speech
--------------------------------

For German language support:

#. Save a script :file:`~/.seiscomp/event_de.py`:

   .. code-block:: python

      #!/usr/bin/env python3
      import os, sys
      from gtts import gTTS

      text = sys.argv[1] if len(sys.argv) > 1 else ""
      tts = gTTS(text=text, lang='de', slow=False)
      tts.save("/tmp/alert_de.mp3")
      os.system("mpg123 -q /tmp/alert_de.mp3")
      os.remove("/tmp/alert_de.mp3")

#. Configure:

   .. code-block:: sh

      language = de
      scripts.event = /home/sysop/.seiscomp/event_de.py


Traditional festival script (English)
--------------------------------------

Using the traditional festival TTS engine:

#. Save :file:`~/.seiscomp/event.sh`:

   .. code-block:: sh

      #!/bin/sh
      if [ "$2" = "1" ]; then
          echo " $1" | sed 's/,/, ,/g' | festival --tts;
      else
          echo "Event updated, $1" | sed 's/,/, ,/g' | festival --tts;
      fi

#. Configure:

   .. code-block:: sh

      language = en
      scripts.event = /home/sysop/.seiscomp/event.sh


Amplitude script
----------------

This works the same way as in scvoice:

#. Save :file:`~/.seiscomp/amplitude.sh`:

   .. code-block:: sh

      #!/bin/sh
      # Play a wav file with volume derived from amplitude
      playwave ~/.seiscomp/beep.wav -v $3

#. Configure:

   .. code-block:: sh

      scripts.amplitude = /home/sysop/.seiscomp/amplitude.sh


Alert script
------------

For preliminary origin alerts:

#. Create a sound file :file:`siren.wav`
#. Save :file:`~/.seiscomp/alert.sh`:

   .. code-block:: sh

      #!/bin/sh
      playwave /home/sysop/.seiscomp/siren.wav

#. Configure:

   .. code-block:: sh

      scripts.alert = /home/sysop/.seiscomp/alert.sh


Running
=======

Start as daemon:

.. code-block:: sh

   seiscomp start scvoice2

Run with debug output:

.. code-block:: sh

   scvoice2 --debug

Run with specific language:

.. code-block:: sh

   scvoice2 --language tr --debug

Test with a specific event:

.. code-block:: sh

   scvoice2 --eventid gempa2024abcd --language tr


Example Output Messages
=======================

English (en)
------------

.. code-block:: text

   earthquake, 5 minutes ago, Northern Turkey, magnitude 5.2, depth 10 kilometers

Turkish (tr)
------------

.. code-block:: text

   deprem, 5 dakika önce, Northern Turkey, büyüklük 5.2, derinlik 10 kilometre

German (de)
-----------

.. code-block:: text

   Erdbeben, vor 5 Minuten, Northern Turkey, Magnitude 5.2, Tiefe 10 Kilometer

Spanish (es)
------------

.. code-block:: text

   terremoto, hace 5 minutos, Northern Turkey, magnitud 5.2, profundidad 10 kilómetros

Indonesian (id)
---------------

.. code-block:: text

   gempa bumi, 5 menit yang lalu, Northern Turkey, magnitudo 5.2, kedalaman 10 kilometer

Arabic (ar)
-----------

.. code-block:: text

   زلزال, منذ 5 دقائق, Northern Turkey, القوة 5.2, العمق 10 كيلومتر


Adding New Languages
====================

To add support for additional languages, modify the TRANSLATIONS dictionary in
:file:`scvoice2.py`:

.. code-block:: python

   TRANSLATIONS = {
       'fr': {  # French
           'earthquake': 'tremblement de terre',
           'preliminary': 'préliminaire',
           'magnitude': 'magnitude',
           'depth': 'profondeur',
           'kilometers': 'kilomètres',
           'hours': 'heures',
           'minutes': 'minutes',
           'seconds': 'secondes',
           'ago': 'il y a',
           'and': 'et',
       },
       # ... other languages
   }

Then update the :confval:`language` parameter to use your new language code.
