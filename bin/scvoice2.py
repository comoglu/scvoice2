#!/usr/bin/env seiscomp-python
# -*- coding: utf-8 -*-
############################################################################
# scvoice2 - Multilingual Voice Alert System for SeisComP                 #
#                                                                          #
# Copyright (C) 2024 Mustafa Comoglu                                      #
# Based on scvoice by GFZ Potsdam                                          #
#                                                                          #
# Author: Mustafa Comoglu                                                  #
# Email: comoglu@gmail.com                                                 #
# GitHub: https://github.com/comoglu/scvoice2                              #
#                                                                          #
# GNU Affero General Public License Usage                                  #
# This file may be used under the terms of the GNU Affero                  #
# Public License version 3.0 as published by the Free Software Foundation  #
# and appearing in the file LICENSE included in the packaging of this      #
# file. Please review the following information to ensure the GNU Affero   #
# Public License version 3.0 requirements will be met:                     #
# https://www.gnu.org/licenses/agpl-3.0.html.                              #
############################################################################
#
# scvoice2 - MULTILINGUAL VOICE ALERT
# Enhanced version of scvoice with support for 6 languages
# Supports: English, Turkish, German, Spanish, Indonesian, Arabic
#

import sys
import subprocess
import traceback

from seiscomp import client, core, datamodel, logging, seismology, system, math

try:
    import flinnengdahl
    fe = flinnengdahl.FlinnEngdahl()
except ImportError:
    fe = None

# Language translations dictionary
TRANSLATIONS = {
    'en': {
        'earthquake': 'earthquake',
        'preliminary': 'preliminary',
        'magnitude': 'magnitude',
        'depth': 'depth',
        'kilometers': 'kilometers',
        'hours': 'hours',
        'minutes': 'minutes',
        'seconds': 'seconds',
        'ago': 'ago',
        'and': 'and',
        '.': '.',
    },
    'tr': {
        'earthquake': 'deprem',
        'preliminary': 'ilksel çözüm',
        'magnitude': 'büyüklük',
        'depth': 'derinlik',
        'kilometers': 'kilometre',
        'hours': 'saat',
        'minutes': 'dakika',
        'seconds': 'saniye',
        'ago': 'önce',
        'and': 've',
        '.': '.',
    },
    'de': {
        'earthquake': 'Erdbeben',
        'preliminary': 'vorläufig',
        'magnitude': 'Magnitude',
        'depth': 'Tiefe',
        'kilometers': 'Kilometer',
        'hours': 'Stunden',
        'minutes': 'Minuten',
        'seconds': 'Sekunden',
        'ago': 'vor',
        'and': 'und',
        '.': ',',
    },
    'es': {
        'earthquake': 'terremoto',
        'preliminary': 'preliminar',
        'magnitude': 'magnitud',
        'depth': 'profundidad',
        'kilometers': 'kilómetros',
        'hours': 'horas',
        'minutes': 'minutos',
        'seconds': 'segundos',
        'ago': 'hace',
        'and': 'y',
        '.': '.',
    },
    'id': {
        'earthquake': 'gempa bumi',
        'preliminary': 'awal',
        'magnitude': 'magnitudo',
        'depth': 'kedalaman',
        'kilometers': 'kilometer',
        'hours': 'jam',
        'minutes': 'menit',
        'seconds': 'detik',
        'ago': 'yang lalu',
        'and': 'dan',
        '.': '.',
    },
    'ar': {
        'earthquake': 'زلزال',
        'preliminary': 'أولي',
        'magnitude': 'القوة',
        'depth': 'العمق',
        'kilometers': 'كيلومتر',
        'hours': 'ساعات',
        'minutes': 'دقائق',
        'seconds': 'ثواني',
        'ago': 'منذ',
        'and': 'و',
        '.': '.',
    },
    'fr': {
        'earthquake': 'séisme',
        'preliminary': 'solution préliminaire',
        'magnitude': 'magnitude',
        'depth': 'profondeur',
        'kilometers': 'kilomètres',
        'hours': 'heures',
        'minutes': 'minutes',
        'seconds': 'secondes',
        'ago': 'il y a',
        'and': 'et',
        '.': '.',
    },
}


class VoiceAlert(client.Application):

    def __init__(self, argc, argv):
        client.Application.__init__(self, argc, argv)

        self.setMessagingEnabled(True)
        self.setDatabaseEnabled(True, True)
        self.setLoadRegionsEnabled(True)
        self.setMessagingUsername("")
        self.setPrimaryMessagingGroup(client.Protocol.LISTENER_GROUP)
        self.addMessagingSubscription("EVENT")
        self.addMessagingSubscription("LOCATION")
        self.addMessagingSubscription("MAGNITUDE")

        self.setAutoApplyNotifierEnabled(True)
        self.setInterpretNotifierEnabled(True)

        self.setLoadCitiesEnabled(True)
        self.setLoadRegionsEnabled(True)

        self._ampType = "snr"
        self._citiesMaxDist = 20
        self._citiesMinPopulation = 50000

        self._cache = None
        self._eventDescriptionPattern = None
        self._ampScript = None
        self._alertScript = None
        self._eventScript = None

        self._ampProc = None
        self._alertProc = None
        self._eventProc = None

        self._newWhenFirstSeen = False
        self._prevMessage = {}
        self._agencyIDs = []

        # Language support
        self._language = 'en'  # default to English

    def createCommandLineDescription(self):
        self.commandline().addOption(
            "Generic",
            "first-new",
            "Calls an event a new event when it is seen the first time.",
        )
        self.commandline().addGroup("Alert")
        self.commandline().addStringOption(
            "Alert",
            "amp-type",
            "Specify the amplitude type to listen to.",
            self._ampType,
        )
        self.commandline().addStringOption(
            "Alert",
            "amp-script",
            "Specify the script to be called when a "
            "stationamplitude arrived, network-, stationcode and amplitude are "
            "passed as parameters $1, $2 and $3.",
        )
        self.commandline().addStringOption(
            "Alert",
            "alert-script",
            "Specify the script to be called when a "
            "preliminary origin arrived, latitude and longitude are passed as "
            "parameters $1 and $2.",
        )
        self.commandline().addStringOption(
            "Alert",
            "event-script",
            "Specify the script to be called when an "
            "event has been declared; the message string, a flag (1=new event, "
            "0=update event), the EventID, the arrival count and the magnitude "
            "(optional when set) are passed as parameter $1, $2, $3, $4 and $5.",
        )
        self.commandline().addStringOption(
            "Alert",
            "language",
            "Language for voice alerts (en, tr, de, es, id, ar)",
        )
        self.commandline().addGroup("Cities")
        self.commandline().addStringOption(
            "Cities",
            "max-dist",
            "Maximum distance for using the distance from a city to the earthquake.",
            str(self._citiesMaxDist),
        )
        self.commandline().addStringOption(
            "Cities",
            "min-population",
            "Minimum population for a city to become a point of interest.",
            str(self._citiesMinPopulation),
        )
        self.commandline().addGroup("Debug")
        self.commandline().addStringOption("Debug", "eventid,E", "Specify event ID.")
        return True

    def init(self):
        if not client.Application.init(self):
            return False

        try:
            self._newWhenFirstSeen = self.configGetBool("scvoice2.firstNew")
        except BaseException:
            pass

        try:
            agencyIDs = self.configGetStrings("scvoice2.agencyIDs")
            for item in agencyIDs:
                item = item.strip()
                if item not in self._agencyIDs:
                    self._agencyIDs.append(item)
        except BaseException:
            pass

        try:
            if self.commandline().hasOption("first-new"):
                self._newWhenFirstSeen = True
        except BaseException:
            pass

        # Language configuration
        try:
            self._language = self.configGetString("scvoice2.language")
        except BaseException:
            pass

        try:
            self._language = self.commandline().optionString("language")
        except BaseException:
            pass

        # Validate language
        if self._language not in TRANSLATIONS:
            logging.warning(f"Unsupported language '{self._language}', falling back to 'en'")
            self._language = 'en'

        logging.info(f"Using language: {self._language}")

        try:
            self._eventDescriptionPattern = self.configGetString("scvoice2.poi.message")
        except BaseException:
            pass

        try:
            self._citiesMaxDist = self.configGetDouble("scvoice2.poi.maxDist")
        except BaseException:
            pass

        try:
            self._citiesMaxDist = self.commandline().optionDouble("max-dist")
        except BaseException:
            pass

        try:
            self._citiesMinPopulation = self.configGetInt("scvoice2.poi.minPopulation")
        except BaseException:
            pass

        try:
            self._citiesMinPopulation = self.commandline().optionInt("min-population")
        except BaseException:
            pass

        try:
            self._ampType = self.commandline().optionString("amp-type")
        except BaseException:
            pass

        try:
            self._ampScript = self.commandline().optionString("amp-script")
        except BaseException:
            try:
                self._ampScript = self.configGetString("scvoice2.scripts.amplitude")
            except BaseException:
                logging.warning("No amplitude script defined")

        if self._ampScript:
            self._ampScript = system.Environment.Instance().absolutePath(
                self._ampScript
            )

        try:
            self._alertScript = self.commandline().optionString("alert-script")
        except BaseException:
            try:
                self._alertScript = self.configGetString("scvoice2.scripts.alert")
            except BaseException:
                logging.warning("No alert script defined")

        if self._alertScript:
            self._alertScript = system.Environment.Instance().absolutePath(
                self._alertScript
            )

        try:
            self._eventScript = self.commandline().optionString("event-script")
        except BaseException:
            try:
                self._eventScript = self.configGetString("scvoice2.scripts.event")
                logging.info(f"Using event script: {self._eventScript}")
            except BaseException:
                logging.warning("No event script defined")

        if self._eventScript:
            self._eventScript = system.Environment.Instance().absolutePath(
                self._eventScript
            )

        logging.info("Creating ringbuffer for 100 objects")
        if not self.query():
            logging.warning("No valid database interface to read from")
        self._cache = datamodel.PublicObjectRingBuffer(self.query(), 100)

        if self._ampScript and self.connection():
            self.connection().subscribe("AMPLITUDE")

        if self._newWhenFirstSeen:
            logging.info("A new event is declared when I see it the first time")

        if not self._agencyIDs:
            logging.info("agencyIDs: []")
        else:
            logging.info(f"agencyIDs: {' '.join(self._agencyIDs)}")

        if fe and self._language in fe.languages():
            logging.debug("Setting flinnengdahl language to "+self._language)
            fe.setLanguage(self._language)

        return True

    def translate(self, key):
        """Get translation for a key in the configured language"""
        return TRANSLATIONS[self._language].get(key, key)

    def formatMagnitude(self, m, decimals=1):
        """Format the magnitude value"""
        return str(round(m.magnitude().value(), decimals)).replace('.', TRANSLATIONS[self._language]['.'])

    def formatTimeAgo(self, dt):
        """Format time difference in the configured language"""
        t = self.translate

        if dt > 3600:
            hours = int(dt / 3600)
            minutes = int((dt % 3600) / 60)

            # Language-specific formatting
            if self._language == 'tr':
                return f"{hours} {t('hours')} {minutes} {t('minutes')} {t('ago')}"
            elif self._language == 'de':
                return f"{t('ago')} {hours} {t('hours')} {t('and')} {minutes} {t('minutes')}"
            elif self._language == 'es':
                return f"{t('ago')} {hours} {t('hours')} {t('and')} {minutes} {t('minutes')}"
            elif self._language == 'id':
                return f"{hours} {t('hours')} {minutes} {t('minutes')} {t('ago')}"
            elif self._language == 'ar':
                return f"{t('ago')} {hours} {t('hours')} {t('and')} {minutes} {t('minutes')}"
            elif self._language == 'fr':
                return f"{t('ago')} {hours} {t('hours')} {t('and')} {minutes} {t('minutes')}"
            else:  # English
                return f"{hours} {t('hours')} {minutes} {t('minutes')} {t('ago')}"

        elif dt > 120:
            minutes = int(dt / 60)

            if self._language == 'tr':
                return f"{minutes} {t('minutes')} {t('ago')}"
            elif self._language == 'de':
                return f"{t('ago')} {minutes} {t('minutes')}"
            elif self._language == 'es':
                return f"{t('ago')} {minutes} {t('minutes')}"
            elif self._language == 'id':
                return f"{minutes} {t('minutes')} {t('ago')}"
            elif self._language == 'ar':
                return f"{t('ago')} {minutes} {t('minutes')}"
            elif self._language == 'fr':
                return f"{t('ago')} {minutes} {t('minutes')}"
            else:  # English
                return f"{minutes} {t('minutes')} {t('ago')}"
        else:
            seconds = int(dt)

            if self._language == 'tr':
                return f"{seconds} {t('seconds')} {t('ago')}"
            elif self._language == 'de':
                return f"{t('ago')} {seconds} {t('seconds')}"
            elif self._language == 'es':
                return f"{t('ago')} {seconds} {t('seconds')}"
            elif self._language == 'id':
                return f"{seconds} {t('seconds')} {t('ago')}"
            elif self._language == 'ar':
                return f"{t('ago')} {seconds} {t('seconds')}"
            elif self._language == 'fr':
                return f"{t('ago')} {seconds} {t('seconds')}"
            else:  # English
                return f"{seconds} {t('seconds')} {t('ago')}"

    def printUsage(self):

        print(
            """Usage:
  scvoice_multi [options]

Alert the user acoustically in real time with multilingual support.
"""
        )

        client.Application.printUsage(self)

        print(
            """Examples:
Execute scvoice_multi on command line with debug output
  scvoice_multi --debug

Execute with Turkish language support
  scvoice_multi --language tr

Execute with Indonesian language support
  scvoice_multi --language id

Execute with Arabic language support
  scvoice_multi --language ar
"""
        )

    def run(self):
        try:
            try:
                eventID = self.commandline().optionString("eventid")
                event = self._cache.get(datamodel.Event, eventID)
                if event:
                    self.notifyEvent(event)
            except BaseException:
                pass

            return client.Application.run(self)
        except BaseException:
            info = traceback.format_exception(*sys.exc_info())
            for i in info:
                sys.stderr.write(i)
            return False

    def runAmpScript(self, net, sta, amp):
        if not self._ampScript:
            return

        if self._ampProc is not None:
            if self._ampProc.poll() is None:
                logging.warning("AmplitudeScript still in progress -> skipping message")
                return
        try:
            self._ampProc = subprocess.Popen([self._ampScript, net, sta, f"{amp:.2f}"])
            logging.info("Started amplitude script with pid %d" % self._ampProc.pid)
        except BaseException:
            logging.error(f"Failed to start amplitude script '{self._ampScript}'")

    def runAlert(self, lat, lon):
        if not self._alertScript:
            return

        if self._alertProc is not None:
            if self._alertProc.poll() is None:
                logging.warning("AlertScript still in progress -> skipping message")
                return
        try:
            self._alertProc = subprocess.Popen(
                [self._alertScript, f"{lat:.1f}", f"{lon:.1f}"]
            )
            logging.info("Started alert script with pid %d" % self._alertProc.pid)
        except BaseException:
            logging.error(f"Failed to start alert script '{self._alertScript}'")

    def done(self):
        self._cache = None
        client.Application.done(self)

    def handleMessage(self, msg):
        try:
            dm = core.DataMessage.Cast(msg)
            if dm:
                for att in dm:
                    org = datamodel.Origin.Cast(att)
                    if not org:
                        continue

                    try:
                        if org.evaluationStatus() == datamodel.PRELIMINARY:
                            self.runAlert(
                                org.latitude().value(), org.longitude().value()
                            )
                    except BaseException:
                        pass

            client.Application.handleMessage(self, msg)
        except BaseException:
            info = traceback.format_exception(*sys.exc_info())
            for i in info:
                sys.stderr.write(i)

    def addObject(self, parentID, arg0):
        # pylint: disable=W0622
        try:
            obj = datamodel.Amplitude.Cast(arg0)
            if obj:
                if obj.type() == self._ampType:
                    logging.debug(
                        f"got new {self._ampType} amplitude '{obj.publicID()}'"
                    )
                    self.notifyAmplitude(obj)

            obj = datamodel.Origin.Cast(arg0)
            if obj:
                self._cache.feed(obj)
                logging.debug(f"got new origin '{obj.publicID()}'")

                try:
                    if obj.evaluationStatus() == datamodel.PRELIMINARY:
                        self.runAlert(obj.latitude().value(), obj.longitude().value())
                except BaseException:
                    pass

                return

            obj = datamodel.Magnitude.Cast(arg0)
            if obj:
                self._cache.feed(obj)
                logging.debug(f"got new magnitude '{obj.publicID()}'")
                return

            obj = datamodel.Event.Cast(arg0)
            if obj:
                org = self._cache.get(datamodel.Origin, obj.preferredOriginID())
                agencyID = org.creationInfo().agencyID()
                logging.debug(f"got new event '{obj.publicID()}'")
                if not self._agencyIDs or agencyID in self._agencyIDs:
                    self.notifyEvent(obj, True)
        except BaseException:
            info = traceback.format_exception(*sys.exc_info())
            for i in info:
                sys.stderr.write(i)

    def updateObject(self, parentID, arg0):
        try:
            obj = datamodel.Event.Cast(arg0)
            if obj:
                org = self._cache.get(datamodel.Origin, obj.preferredOriginID())
                agencyID = org.creationInfo().agencyID()
                logging.debug(f"update event '{obj.publicID()}'")
                if not self._agencyIDs or agencyID in self._agencyIDs:
                    self.notifyEvent(obj, False)
        except BaseException:
            info = traceback.format_exception(*sys.exc_info())
            for i in info:
                sys.stderr.write(i)

    def notifyAmplitude(self, amp):
        self.runAmpScript(
            amp.waveformID().networkCode(),
            amp.waveformID().stationCode(),
            amp.amplitude().value(),
        )

    def notifyEvent(self, evt, newEvent=True):
        try:
            org = self._cache.get(datamodel.Origin, evt.preferredOriginID())
            if not org:
                logging.warning(
                    "unable to get origin %s, ignoring event "
                    "message" % evt.preferredOriginID()
                )
                return

            preliminary = False
            try:
                if org.evaluationStatus() == datamodel.PRELIMINARY:
                    preliminary = True
            except BaseException:
                pass

            if not preliminary:
                nmag = self._cache.get(datamodel.Magnitude, evt.preferredMagnitudeID())
                if nmag:
                    mag_value = self.formatMagnitude(nmag)
                    mag = f"{self.translate('magnitude')} {mag_value}"
                else:
                    if len(evt.preferredMagnitudeID()) > 0:
                        logging.warning(
                            "unable to get magnitude %s, ignoring event "
                            "message" % evt.preferredMagnitudeID()
                        )
                    else:
                        logging.warning(
                            "no preferred magnitude yet, ignoring event message"
                        )
                    return

            # keep track of old events
            if self._newWhenFirstSeen:
                if evt.publicID() in self._prevMessage:
                    newEvent = False
                else:
                    newEvent = True

            lat, lon = org.latitude().value(), org.longitude().value()
            if fe:
                feregion = fe.name(lat, lon)
            else:
                feregion = seismology.Regions.getRegionName(lat, lon)
            dsc = feregion

            if self._eventDescriptionPattern:
                try:
                    city, dist, _ = self.nearestCity(
                        org.latitude().value(),
                        org.longitude().value(),
                        self._citiesMaxDist,
                        self._citiesMinPopulation,
                    )
                    if city:
                        dsc = self._eventDescriptionPattern
                        region = feregion
                        distStr = str(int(math.deg2km(dist)))
                        dsc = (
                            dsc.replace("@region@", region)
                            .replace("@dist@", distStr)
                            .replace("@poi@", city.name())
                        )
                except BaseException:
                    pass

            logging.debug(f"desc: {dsc}")

            dep = org.depth().value()
            now = core.Time.GMT()
            otm = org.time().value()

            dt = (now - otm).seconds()

            # Format time ago in the configured language
            time_ago_str = self.formatTimeAgo(dt)

            # Build message in the configured language
            t = self.translate
            if preliminary:
                message = f"{t('earthquake')}, {t('preliminary')}, %s, {dsc}"
            else:
                message = f"{t('earthquake')}, %s, {dsc}, {mag}, {t('depth')} {int(dep + 0.5)} {t('kilometers')}"

            # at this point the message lacks the "ago" part

            if (
                evt.publicID() in self._prevMessage
                and self._prevMessage[evt.publicID()] == message
            ):
                logging.info(f"Suppressing repeated message '{message}'")
                return

            self._prevMessage[evt.publicID()] = message
            message = message % time_ago_str  # fill the "ago" part
            logging.info(message)

            if not self._eventScript:
                return

            if self._eventProc is not None:
                if self._eventProc.poll() is None:
                    logging.warning("EventScript still in progress -> skipping message")
                    return

            try:
                param2 = 0
                param3 = 0
                param4 = ""
                if newEvent:
                    param2 = 1

                org = self._cache.get(datamodel.Origin, evt.preferredOriginID())
                if org:
                    try:
                        param3 = org.quality().associatedPhaseCount()
                    except BaseException:
                        pass

                nmag = self._cache.get(datamodel.Magnitude, evt.preferredMagnitudeID())
                if nmag:
                    param4 = f"{nmag.magnitude().value():.1f}"

                self._eventProc = subprocess.Popen(
                    [
                        self._eventScript,
                        message,
                        "%d" % param2,
                        evt.publicID(),
                        "%d" % param3,
                        param4,
                    ]
                )
                logging.info("Started event script with pid %d" % self._eventProc.pid)
            except BaseException:
                logging.error(
                    "Failed to start event script '%s %s %d %d %s'"
                    % (self._eventScript, message, param2, param3, param4)
                )
        except BaseException:
            info = traceback.format_exception(*sys.exc_info())
            for i in info:
                sys.stderr.write(i)


app = VoiceAlert(len(sys.argv), sys.argv)
sys.exit(app())
