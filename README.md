# SDS100 Monitor

Live monitoring and control of a **Uniden SDS100** scanner from a Linux PC, over the scanner's USB serial port. The SDS150 works the same way, and the SDS200 over USB or its network port.

It shows what the scanner is receiving, keeps a searchable reception history, records and transcribes calls, and puts the scanner's controls, menus and analysis tools on your screen. Written in Python with PyQt6, developed and used on Kubuntu.

> SDS100 Monitor is an independent project. It is not made, endorsed or supported by Uniden. Uniden and SDS100 are trademarks of Uniden America Corporation. It uses the commands in Uniden's published SDS100 Remote Command Specification.

**User manual:** [read it online](https://github.com/jmlynchjr/SDS-MONITOR/blob/main/docs/user-manual.md), or download the PDF from the [latest release](https://github.com/jmlynchjr/SDS-MONITOR/releases/latest).

## What it does

- **Live display:** system, department, channel, frequency, talkgroup, unit ID, signal, site and mode, with alerts on anything you choose (each kind with its own sound), and phone alerts (ntfy, Pushover, Telegram or e-mail).
- **Scanner control:** virtual keypad and knob, hold, avoid, jump to number tags, scanner menus, Close Call, Discovery, Weather (with SAME group names and Weather Alert Priority) and Tone-Out modes, a command console, screen mirror, waterfall, battery, and push updates.
- **Reception history:** every transmission in daily CSV files, with search, statistics, activity charts, unit ID log, unit names and profiles, fleet maps and Search Everything.
- **Audio:** one MP3 per transmission from your PC's audio input (or, from an SDS200, its own audio over the network), with metadata, and offline speech-to-text transcription (faster-whisper): a Live Transcript panel that shows calls as subtitles, words the engine was unsure of underlined, suggested corrections, and transcription that learns from the corrections you save (word fixes made by themselves, and each talkgroup's names given to the speech engine).
- **Analysis:** incidents with one-line headlines and timelines, daily reports (window, PDF or HTML), Activity Watch for unusual activity, the scanner's Analyze functions (site health, channel load, unknown talkgroup and unit finder), and an antenna test.
- **AI assistant (optional):** a local model through [Ollama](https://ollama.com) (nothing leaves your PC) or Anthropic's Claude with your own API key: plain-English summaries of incidents and of the day, and suggested transcript corrections.
- **Ten codes:** look-up by agency and location, decoded in transcripts (ships with the APCO 1974 list; add your own lists).
- **Aircraft (ADS-B):** with readsb or dump1090 on the same PC, alerts on emergency squawks and watched aircraft, and matches callsigns heard in airband transcripts to the aircraft in range.
- **Rdio Scanner:** sends each recorded call to your Rdio Scanner server, to listen on your phone with talkgroup and unit names, at home or (through a VPN such as Tailscale) away.
- **SDRTrunk as a second receiver:** SDRTrunk sends its calls to the Monitor the way it sends them to Rdio Scanner; calls only SDRTrunk heard are added to the history, and calls the scanner heard too are merged with the scanner's call.
- **GQRX as a second receiver:** each time GQRX's squelch opens (shortwave or anything else it tunes), the Monitor logs and records a reception, named from your GQRX bookmarks. Right-click a reception, hit or the waterfall → Tune GQRX Here, or let GQRX follow the scanner. Close Call frequencies, search hits and conventional channels the scanner heard can be exported as GQRX bookmarks. GQRX Scan steps GQRX through your bookmarks or a frequency range and stops on signals.
- **Places and GPS:** keeps the scanner's location updated from a GPS receiver or your phone, and maps the places mentioned in transcripts (OpenStreetMap).
- **SDS-Manager link:** with [SDS-Manager](https://github.com/jmlynchjr/SDS-Manager) (a separate program for the scanner's Favorites Lists) installed, right-click a reception → **Edit in Manager…** or **Add to Favorites List in Manager…**; quick key names, number tags and scan profiles come from SDS-Manager, and a warning shows when the scanner is out of date.
- **Plasma widget:** the Scanner Information panel as a KDE Plasma 6 widget, on a panel (channel and frequency, click for the full panel) or the desktop, with Hold, Scan and Avoid buttons. The .deb installs it; add it with **Add Widgets…** → "SDS100".
- **Phone remote:** the scanner display, controls and live audio in your phone's browser, served by the Monitor on your home Wi-Fi (or through a VPN); the audio keeps playing with the phone locked.
- **Themes:** light, dark, night red and accent colours, plus themes with frames of their own: Starship console, CRT green and amber (with scanlines), LCD (7-segment font), 80s neon, Punk, Radar, Field radio, Nixie, Vintage receiver and Glass cockpit. Full screen, the title bar, fonts and text size can be set, and saved together as appearance profiles.
- **Extras:** a USB macro keypad and a built-in update check.

## Install

On Kubuntu or another Debian/Ubuntu system with Python 3.10 or newer:

1. Download `sds100-monitor_<version>_all.deb` from the [latest release](https://github.com/jmlynchjr/SDS-MONITOR/releases/latest).
2. `sudo apt install ./sds100-monitor_<version>_all.deb`

apt installs what it needs (PyQt6 and pyserial; Qt Multimedia and ffmpeg are recommended for audio capture). Start **SDS100 Monitor** from the application menu, or run `sds100-monitor`. Remove it with `sudo apt remove sds100-monitor`; your data stays.

Connect the SDS100 by USB and choose **Serial Port** on the scanner when it asks.

**SDS200 over the network:** at the top of the window choose **Link → Network (SDS200)** and type the scanner's IP address (from its network settings). To record its audio without a cable, choose **SDS200 network audio (RTSP)** as the INPUT in PC AUDIO CAPTURE. The Monitor talks to the scanner on UDP port 50536 and receives its audio over RTSP (port 554), with the audio itself arriving on UDP ports 50000–50009, so these must not be blocked between the PC and the scanner (with ufw: `sudo ufw allow from <scanner address> to any port 50000:50009 proto udp`). The Monitor makes the RTSP connection itself, the way VLC does (`rtsp_audio.py`), because the SDS200 rejects ffmpeg's requests. If the scanner refuses the audio connection, switch it off and on. (Network support is new in 1.1.89; 1.2.17 has fixes from the first report with a real SDS200, and reports are welcome.)

Other distributions: install PyQt6 and pyserial for Python 3 and run `python3 sds100_monitor.py` from this folder (or `bash install.sh` to add a menu entry).

## Updates

**Help → Check for Updates…** checks this repository's latest release (and your Downloads folder), shows what's new and installs the update with one click (it asks for your password). It also checks quietly at start; you can turn that off in the same window.

## Your data

Everything the Monitor records stays on your PC, in `~/SDS100Monitor`: reception history, recordings, transcripts, unit names, reports and settings. It sends nothing anywhere except for the features you use that need the internet: phone alerts, place look-ups (OpenStreetMap), the update check (GitHub) and installing the transcription engine (downloaded once from the Python package index and Hugging Face; transcription itself runs on your PC). It never writes to the scanner's SD card.

## Testing

`bash run_tests.sh` runs the automated tests (about 700, a minute or two; add `-v` to list them). They never touch your real data, settings or scanner: every test works in its own throw-away home folder and no serial port is opened (the network tests use a simulated SDS200 on 127.0.0.1).

- Most tests run the program's logic on a stand-in for Qt, so they run anywhere, including on GitHub.
- Where PyQt6 is installed, two more start the real program on the real Qt, off screen: one triggers every menu command, opens every window and switches themes; the other starts and closes the program and fails on any crash.

## Removing old folder installs

Once the .deb is installed, every folder install in your home is an old version: `bash /opt/sds100-monitor/cleanup_old_installs.sh` lists them all (and `--delete` removes them).

`bash cleanup_old_installs.sh` lists every installed SDS100 Monitor version except the newest, with its menu launcher. It only lists; nothing is removed until you run it again with `--delete` and type the confirmation.

- To keep particular older versions as well, add `--keep`, e.g. `--keep 24` or `--keep 1.1.14` (can be repeated).
- V24 is the last version with the database/favorites panel, so the preview reminds you about `--keep 24` if it is installed.
- Reception history (`~/SDS100Monitor`), `~/SDS100MonitorData` and all CSV, HPDB and Favorites List files are never touched.

Beta Testers Wanted
If you have an SDS150 or SDS200 and would be interested in beta testing features specific to those units please contact me.

## Credits and licence

SDS100 Monitor is by J. Lynch, developed with the help of AI (Anthropic's Claude), and tested on a real SDS100.

Copyright © 2026 J. Lynch. Free software under the [GNU General Public License v3](LICENSE) or later: you may use, share and change it under its terms. It comes with **no warranty**.

See [CHANGELOG.md](CHANGELOG.md) for what changed in each version.
