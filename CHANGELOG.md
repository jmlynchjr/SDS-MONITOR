# SDS100 Monitor — changes

Newest first. Versions before 1.1.47 were tested by hand on a real SDS100; from 1.1.47 on, every version also passes the automated tests.

## v26.12.13c: frameless windows move on every desktop

- **Fixed:** the floating Live Transcript window couldn't be dragged on GNOME under Wayland (it moved on KDE). Wayland doesn't let a window move itself, and GNOME ignored Qt's own dragging of the frameless panel. Dragging its title bar now asks the window manager to move it: the standard Wayland request, which every compositor implements, or the EWMH request on X11.
- **Fixed:** with the title bar hidden (View → Title bar), the main window couldn't be moved on X11 window managers without EWMH, such as twm, or with no window manager at all. Both frameless windows now follow the mouse themselves wherever the window manager can't move them.
- **Checked on X11** by dragging both windows with the mouse under no window manager, twm, Openbox and Fluxbox: each moved to where it was dragged.
- **Unchanged:** docked, the title bar still drags the panel out of the main window. To dock a floating panel, use its dock button or double-click the title.
- New tests (4).

## v26.12.13b: the weather radio's status keeps itself up to date

- **Fixed:** Settings → Weather alerts (SAME) went on saying "No audio from the SDR yet" after the audio had started. It was only ever set when rtl_fm started. The status now refreshes every 2 seconds.
- **New: the audio level** (in dBFS) shows in the status while the SDR is sending audio, so you can see it's really receiving. If the audio stops, the status says for how long.
- New test (1).

## v26.12.13a: weather alerts from an SDR of their own (GQRX is free again)

- **Changed: weather alerts (SAME) no longer use GQRX.** The Monitor now runs an RTL-SDR of its own with `rtl_fm` (`sudo apt install rtl-sdr`) and decodes NOAA Weather Radio alerts from it. GQRX is free to follow the scanner or scan, and the scanner can keep Weather Alert Priority off, so its calls aren't clipped.
- **Settings → Other receivers → Weather alerts (SAME):**
  - **NOAA Weather Radio frequency:** a list of all seven, 162.400 to 162.550 MHz with their WX channel numbers. Your transmitter's frequency is listed by county at weather.gov/nwr.
  - **SDR:** a list of the RTL-SDRs plugged in, by serial number, so it stays the same SDR when you plug in others. Choose one nothing else uses (readsb, GQRX and SDRTrunk each hold theirs). If two SDRs share a serial number, the page says how to give one a new one (`rtl_eeprom -s`).
  - **SDR gain** (automatic by default) and **frequency correction** (ppm, for an SDR that's off frequency).
  - **Play alerts aloud:** for an alert you alert on, the attention tone and the spoken message play through this computer's speakers until the end-of-message (on by default; uses `aplay`).
  - Counties, which alerts to alert on, and recording and transcribing the message are as before. The message is recorded from the SDR's audio into the reception history as NOAA Weather Radio.
- **Status on the page:** listening (frequency and SDR), no audio yet, the SDR in use by another program, not plugged in, or rtl_fm missing. If rtl_fm stops, the Monitor tries again every 30 seconds.
- **Removed:** decoding from GQRX's audio, and "Unmute GQRX for alerts" with its volume setting (26.12.12a–c).
- The package now also recommends `rtl-sdr` and `alsa-utils`.
- New tests (7) with stand-ins for `rtl_fm`, `rtl_test` and the audio player. The alert is decoded from audio, played, recorded, and the SDR is chosen by serial number. Also checked with real Qt.

## v26.12.12c: GQRX unmutes for weather alerts

- **New: Unmute GQRX for alerts** (Settings → Other receivers → Weather alerts (GQRX)). GQRX can now stay muted all the time, like a weather-alert radio: GQRX sends its UDP audio before its volume control, so the Monitor still hears every alert.
  - For an alert that matches your counties and events, the Monitor unmutes GQRX so you hear the 1050 Hz attention tone and the spoken message. The header itself is over by the time it has been read (about 3 seconds).
  - **GQRX volume during an alert:** keep GQRX's volume (the default), or choose one from -80 to 50 dB.
  - At the end-of-message (NNNN), or after 3 minutes if none comes, GQRX gets back the mute and volume it had before. If it wasn't muted, it stays unmuted. A second alert during the first keeps the state from before the first.
  - Alerts outside your filter stay silent and are only logged. Needs GQRX's Remote control turned on. The status bar says if GQRX can't be reached.
- New tests (5).

## v26.12.12b: GQRX no longer crashes when you turn off its Remote control

- **Fixed: GQRX crashed** when you clicked its Remote control button off while the Monitor was running. The bug is in GQRX 2.17: turning off Remote control while a program is connected to it crashes GQRX. The Monitor used to stay connected the whole time, so it was always connected when you clicked.
- The Monitor now connects to GQRX for each reading (a few milliseconds, 4 times a second by default) and disconnects straight after. Readings, following the scanner and tuning work as before. GQRX scanning still keeps its connection while it scans, because it steps quickly, so turn GQRX scanning off before turning Remote control off.
- New tests (2).

## v26.12.12a: Weather alerts (SAME) from GQRX

- **New: Settings → Other receivers → Weather alerts (GQRX).** The Monitor decodes NOAA Weather Radio alert headers (SAME) from the audio GQRX sends. The scanner keeps scanning while an SDR listens to the weather channel.
  - In GQRX, tune your NOAA Weather Radio frequency (162.400–162.550 MHz) in narrow FM, and press **UDP** in the Audio panel. GQRX's Remote control is only needed to show the frequency. A second SDR for GQRX lets it stay on the weather channel.
  - Each alert shows what it is, where, until when, and who sent it, e.g. *Tornado Warning for Greenville County, SC; Spartanburg County, SC until 13:35 (KGSP/NWS, National Weather Service)*. All 80 or so event codes are listed, and every US county is named (Census FIPS list); "all of South Carolina" means the alert is statewide.
  - **Your counties:** add them one a line, as a FIPS code (045045) or a name (Greenville SC). Leave the list empty for every county. A statewide alert counts for every county in that state.
  - **Alert on:** everything except tests (the default), warnings, watches and emergencies, warnings and emergencies only, or everything.
  - Matching alerts sound and go to the phone like the scanner's own weather alerts (category *Weather alert*). Every alert is logged in Modes → Weather and Tone-Out (*Weather alert (GQRX SAME)*), with the header as received.
  - **The spoken message is recorded.** It joins the reception history as *NOAA Weather Radio* with the event's name, and is recorded and transcribed like a call. Recording ends at the end-of-message burst (NNNN), or after 3 minutes.
  - **Reliable decoding:** the header is sent three times. Two copies that match are accepted at once; three that differ are voted character by character; a single copy is accepted after 4 seconds. The same header again within 15 minutes is treated as a rebroadcast, not a new alert.
- **Needs python3-numpy:** `sudo apt install python3-numpy` (now Recommended by the package). Without it, the settings page says what's missing.
- New tests (15), including SAME audio built to the FCC's specification, decoded through noise, at a slightly wrong bit rate, and with a damaged copy.

## v26.12.11a: Streaming, FCC License Lookup, and date versions

- **Version numbers are now build dates:** year, month and day (two digits each) and a letter for each build that day, so this first one is **26.12.11a**. They still sort after 1.2.22, so updates and Help → Check for Updates work as before.
- **New: Streaming** (Tools → Streaming…, or Settings → Streaming) sends what PC audio capture hears (or the SDS200's network audio) to **Broadcastify**, your own **Icecast** server or a **Shoutcast** one, like ProScan's Source Client.
  - One continuous MP3 stream: silence while the scanner is quiet, so the server never drops the feed. 16 kbps at 22.05 kHz mono to begin with (what Broadcastify asks for), up to 64 kbps and 44.1 kHz.
  - **The title follows what you hear:** the system, department and channel (your choice of {system} {department} {channel} {frequency} {talkgroup} {unit}), and *Scanning* (or your own text) after 8 s of quiet.
  - It reconnects by itself (after 5, 10, 20, 40, then every 60 s; a minute at least after a wrong password, so the server isn't hammered). Icecast 2.4 and later get PUT; older servers get SOURCE.
  - PC audio capture must be on; recording doesn't have to be. Needs ffmpeg.
- **New: Tools → FCC License Lookup…** shows who is licensed on a frequency near you, from the FCC's own license files, searched on this PC.
  - **Download and Import** fetches the FCC's weekly Private Land Mobile file (police, fire, EMS, public works, businesses; several hundred MB) and keeps only the states you choose. **Import Again** reads it again for other states without downloading.
  - Search by frequency (±2.5 kHz) within a distance of the GPS position, the scanner's location, or coordinates you type: call sign, licensee, station (base, repeater, mobile…), service, where, expiry, nearest first. Double-click opens the licence on the FCC's site.
  - **Look Up in FCC Licenses…** on the reception history's right-click menu.
- New tests (21).

## v1.2.22: Mass Storage without unplugging

- **New: Modes → Mass Storage Mode…** switches the scanner to Mass Storage over its USB cable, as if you had chosen *Mass Storage* when plugging it in: its SD card appears on this PC as a drive. Choose how long (10 minutes to begin with, up to 2 hours), after which the scanner goes back to Serial Port mode by itself and the Monitor reconnects, even with *Reconnect automatically* off. Or choose *Until the scanner is switched off and on*, then press CONNECT.
  - It uses the scanner's MSM command, the one ProScan sends (not in Uniden's command list; checked by hand on an SDS100 with firmware 1.26.01). The scanner doesn't answer it.
  - While the scanner is away the status line counts down (*MASS STORAGE • back in Serial Port mode and reconnecting in 9:41*), and the port disappearing isn't reported as an error. CONNECT reconnects at once (after switching the scanner off and on, say).
  - Over USB only (not the SDS200's network connection).
- **SDS-Manager can ask for it:** SDS-Manager 0.1.46's *Switch Scanner to Mass Storage* asks the Monitor to send the command when the Monitor is connected to the scanner (a local connection on this PC, for this user only), so the two don't fight over the serial port.
- New tests (11).

## v1.2.21: No crash when the phone remote changes after Settings is closed

- **Fixed a crash.** After Settings had been opened on the *Phone remote* page and closed, the next change on the phone remote (a phone connecting, starting or stopping LISTEN) ended the Monitor (*RuntimeError: wrapped C/C++ object of type QLabel has been deleted*). On Ubuntu, KDE then reported it as an unexpected event. The page now stops listening for changes when Settings closes.
- The same mistake was fixed in two other places before it could bite: the **Storage** page (when a cleanup finished after Settings was closed) and the **Antenna Test** window (when a test snapshot arrived after it was closed).
- **Errors are logged instead of closing the Monitor.** PyQt ends the whole program on any error in a button or signal handler. Such errors are now written to `~/SDS100Monitor/errors.log` (with the version and the full error), and the Monitor keeps recording and monitoring. If you see the file appear, please send it along.
- A new test opens and closes these windows on the real Qt and checks that nothing runs into them afterwards.

## v1.2.20: Network audio from a relay such as MediaMTX

- **Stream takes a full address.** In Settings → PC audio capture, *Stream* used to be only the stream's name on the SDS200: the Monitor always put it after `rtsp://<scanner's address>:554/`, so an address typed there (a MediaMTX relay on port 8554, say) never reached the relay. Now a full `rtsp://` address in *Stream* is used as it is, with any server and port, for example `rtsp://192.168.0.2:8554/sds200`. A plain name (*au:scanner.au*) still goes to the SDS200 as before.
- With a full address, the SDS200's IP at the top isn't needed for network audio (the scanner can still be connected over the network or USB for control).
- Messages name the relay and its port (*The RTSP server at 192.168.0.2:8554 refused the audio connection…*) instead of telling you to switch the scanner off and on, and a relay's *400 Bad Request* no longer switches the Transport to the built-in client.
- No UDP-port firewall hint with Transport → *ffmpeg, TCP*, which doesn't use those ports.
- For a relay, choose Transport → **ffmpeg, TCP**.

## v1.2.19: Phone remote keeps playing with the phone locked

- **Listening with the screen locked (iPhone).** The phone page has a new **Mode** choice under LISTEN. *Keeps playing when locked* plays the audio as an ordinary MP3 stream, the way ProScan does, so it carries on when you lock the phone or it locks by itself, and while you use other apps. *Low delay* is the old way: less delay, but iPhone stops it when the screen locks. iPhones and iPads start in *Keeps playing when locked*; other phones keep *Low delay*. The phone remembers your choice.
- **Lock screen and Control Center** show the channel (or talkgroup) and the department and system, with play and stop. They are kept current while the phone is locked.
- **Delay** is about 2–4 seconds in *Keeps playing when locked*. If the phone falls further behind (after a weak signal, say), it jumps back to live by itself. A dropped connection is retried by itself.
- **Less data:** about 22 MB an hour (Normal) or 14 MB an hour (Data saver), against 115 and 58 MB in *Low delay*.
- **PHONE VOL works in both modes.** iPhone doesn't let a web page set its player's volume, so for the MP3 stream the Monitor turns that phone's audio up or down itself (it takes a second or two to be heard).
- Needs **ffmpeg** on the Monitor's PC (already recommended by the package; the phone page says so if it's missing). The pairing key still never appears in an address: the page gets a stream ticket with its key; NEW KEY cancels the tickets too.
- Tap LISTEN once each time you open the page: iPhone only lets audio start from a tap.

## v1.2.18: Fixing incidents by hand

- **Merge with a search.** Right-click an incident → **Merge with Other Incidents… (search)** lists every incident of the day, nearest in time first, with a search box: type a ten code (*10-89*), words said, a unit, a street, a talkgroup or a time, and every word must match. Select one or several (Ctrl+click) and press MERGE: incidents hours apart can be merged.
- **Merge several at once.** Ctrl+click two or more incidents in the list, then right-click → **Merge the N Selected Incidents**, or press **MERGE…**.
- **New incident from calls.** **NEW INCIDENT FROM CALLS…** lists the day's calls that are in no incident (or all calls), with a search box: tick the ones that belong together and press MAKE INCIDENT. From the reception history too: right-click a call → **Incidents ▸ New Incident from This Call…**.
- **Add calls to an incident.** **ADD CALLS…** (or right-click an incident → **Add Calls to This Incident…**) adds the calls you tick; a call in another incident moves over. Right-click a reception → **Incidents ▸ Add This Call to an Incident…** does the same from the history.
- **Split off the calls you pick.** **SPLIT OFF CALLS…** (or right-click) lists the incident's calls: the ones you tick become an incident of their own, the rest stay together. Before, a split could only cut at one call, taking every later call with it.
- **Move a call.** On the Calls tab, right-click a call → **Move This Call to Another Incident…** (searchable) or **Make This Call an Incident of Its Own**.
- The buttons for all of these are under the summary line in History → Incidents… (they were only on right-click menus before).
- The Incidents search now matches every word you type, anywhere (*10-89 medic* finds incidents with both), and also searches the ten codes and their meanings.
- Your fixes are kept as before, by call, so they stay when incidents are worked out again; **Undo My Changes to This Incident** undoes these too.

## v1.2.17: SDS200 network audio fixes

From the first report with a real SDS200 on a network:

- **Network audio works with the real SDS200.** The scanner rejects ffmpeg's way of asking for the stream (400 Bad Request, over UDP and TCP alike) while VLC plays it: ffmpeg asks for `RTP/AVP/UDP;unicast`, the scanner only knows VLC's plain `RTP/AVP;unicast`. The Monitor now makes the connection itself, the way VLC does (new `rtsp_audio.py` next to the program), and receives the audio over UDP. ffmpeg stays a choice under *Transport* for other RTSP sources, and switches to the built-in client by itself if the scanner rejects it. To try the stream on its own: `python3 /opt/sds100-monitor/rtsp_audio.py -v rtsp://<address>:554/au:scanner.au > /tmp/scanner.raw` (Ctrl+C to stop).
- **Fixed audio ports.** The audio arrives on UDP ports 50000–50009 (settable as *Audio ports* in Settings → PC audio capture), so a firewall can allow them. The settings page shows the `ufw` command.
- **Gentler on the scanner.** An interrupted connection can leave the SDS200 refusing every audio connection until it is switched off and on. The Monitor now ends the stream properly instead of killing it, no longer restarts it after 10 s of silence (only after 2 minutes without audio), and retries slowly.
- **Clearer messages** that name the scanner's address: *refused the audio connection — switch the scanner off and on*, *no audio yet — a firewall may be blocking UDP ports …*, *no stream by that name*.
- **Phone remote: PHONE VOL.** A listening volume on the phone page that changes only the phone. VOLUME still turns the scanner itself up or down.

## v1.2.16: Transcription that learns from your corrections

- **Word fixes.** Each transcript you correct (SAVE CORRECTION, a suggested correction you used, or Incidents → Edit Transcript) is compared with what Whisper wrote, and the words you changed are learned (*pleasant berg* → *Pleasantburg*). Once you have made the same fix twice (Settings → Transcription → Learning), it is made by itself on new calls; those words are underlined in green and listed under the transcript. Change one back and save, and that fix stops. Fixes of only common words (*to* → *two*), changes of capitals or punctuation, and transcripts written anew are not learned.
- **Whisper hears it right.** The words you corrected to, and the names each talkgroup uses (capitalised words Whisper was sure of, heard three times or more), are given to Whisper for that talkgroup, ahead of your Vocabulary, so it expects them.
- **What it has learned.** Settings → Transcription → Learning → WHAT IT HAS LEARNED… (or LEARNED… in the Transcription window) lists the word fixes, how often you made each and how often it was made by itself, and the names of each talkgroup. Turn a fix off, delete it, or add one yourself.
- **Training set.** Each corrected call's recording and text is kept in ~/SDS100Monitor/training/ (audio/ and metadata.csv, the layout Whisper fine-tuning tools read), for teaching Whisper itself some day on a PC with a graphics card. It can be turned off.
- New tests.

## v1.2.15: Better corrections, and scrolling the Live Transcript

- **Suggest correction finds more.** In 1.2.14 the AI assistant was asked to give back the whole transcript corrected, and a small model on a laptop nearly always gave it back unchanged. Now:
  - the Monitor finds some corrections itself, with or without the AI assistant: unit call signs said in words that are one of your unit names (*engine twelve* → *Engine 12*, *ladder one two* → *Ladder 12*), and words close to a word in your Vocabulary or a unit name (*Pleasantberg* → *Pleasantburg*; looser for words the speech engine was unsure of);
  - the AI assistant only lists what it thinks was misheard, one *heard => meant* line each, and is told which words the speech engine was unsure of. Its lines are used only where those words really are in the transcript.
  - The window lists each change and where it came from. The button is now **SUGGEST CORRECTION**, and works with the AI assistant off.
- **Live Transcript scrolls.** It keeps up to 200 of the day's calls. Scroll back with the scroll bar (shown once there are more calls than fit) or the mouse wheel; while you are back, it stays there and shows how many newer calls wait. Scroll to the newest, double-click or right-click → **Back to the Newest Call** to follow new calls again.
- New tests.

## v1.2.14: Unsure words and the AI assistant

- **Unsure words:** the speech engine now keeps how sure it was of every word. Words it was less sure of than a setting (50% to begin with) are underlined in the Transcription window (hover for how many) and drawn dimmer, with a dotted line, in the Live Transcript, so you know which words to check. No AI model is needed. Calls transcribed before 1.2.14 have no word confidence; TRANSCRIBE AGAIN gives it.
- **AI assistant** (*Tools → Settings… → Transcription → AI assistant*, off to begin with):
  - **On this PC (Ollama):** a small language model (llama3.2:3b to begin with, about 2 GB) runs on this computer; nothing leaves it. The page has the install command, **CHECK OLLAMA**, **DOWNLOAD MODEL** and **TEST**.
  - **Cloud: Claude (Anthropic):** with your own API key; faster and better, costs a little per request, and sends the transcripts it works on (never audio) to Anthropic. Asks before it is first used.
  - **Incidents → AI SUMMARY:** a few sentences on the incident (what happened, where, which units, how it ended), shown above the tabs and in EXPORT INCIDENT…, and kept.
  - **The day in words:** a summary of each finished day at the top of its daily report, written after midnight when no call is waiting to be transcribed (saved reports are made again with it); **AI SUMMARY** in the report window writes one for the day shown.
  - **Transcription → SUGGEST CORRECTION (AI):** corrections using your unit names, vocabulary and ten codes, shown beside the original with the changed words marked. Nothing changes until you press USE THIS (it is then saved as a correction); every suggestion is kept in `~/SDS100Monitor/ai/`.
  - One request at a time, in the background; the Monitor never waits for it.
- New tests.

## v1.2.13: Tests on the installed program

- The real-Qt check (`tests/real_qt_check.py`) ran past its 5-minute limit in 1.2.12, which had it switch the whole program through every theme a second time to draw the Live Transcript. It now draws the Live Transcript in each theme the check already switches to. Each step is written to the error output with the time, the limit is 8 minutes, and if it is reached the test says which steps it got to.
- The tests of `cleanup_old_installs.sh` failed on any PC with the package installed: the script rightly counts every folder install as old then, so the newest one was removed too. The tests now give the script a place with no package.
- No change to how the program works.

## v1.2.12: Live Transcript

- **New: Live Transcript** (*View → Live Transcript*): the latest transcripts in large text, newest brightest, drawn in the theme's own style (the LCARS elbow, a glowing CRT bezel with the text typing out, the LCD case, the neon tube, the field radio plate, the walnut dial and so on; the plain themes in their colours).
  - It is a panel like LIVE MONITOR: it can sit in the main window (under the other panels, not as another tab) or float as its own window. Floating, it has no window frame, a slim title bar to drag it by, a corner to resize it from, and by default stays on top of other programs. It can be partly see-through (*Opacity*) and can let clicks pass through to the window behind (off to begin with).
  - Shows each call's time, channel or talkgroup and unit names, then what was said (split by speaker where the Monitor knows who was talking), optionally the ten codes decoded. The title bar shows ● RECEIVING while the scanner is receiving and ● transcribing… while a call is being transcribed.
  - **Showing and hiding it:** *View → Live Transcript → Show Live Transcript*, its keyboard shortcut (Ctrl+Shift+L to begin with; any Monitor window must have the focus), a macro keypad key (new action *Windows → Show / hide the Live Transcript*), or from anywhere on the desktop with the command `sds100-monitor --toggle-transcript` (also `--show-transcript` and `--hide-transcript`), which a KDE global shortcut can run. If the Monitor isn't running, the command starts it with the panel shown.
  - **Settings:** *Tools → Settings… → Transcription → Live Transcript*: how many transcripts (1–12), newest at the bottom or the top, text size, what each line shows, clearing the text after a quiet spell, on top, click-through, opacity and the shortcut. Right-click the panel for the common ones.
  - Starts with the day's last transcripts, so it isn't empty after a restart.
- Starting the Monitor a second time can now pass it a message (the commands above); starting it plainly still brings the open window forward, as before.
- New tests (23); the real-Qt check draws the panel in every theme, floating and docked.

## v1.2.11: Terminal-style link in the CRT themes

- In **CRT (green)** and **CRT (amber)**, the link on the frame's status line (`[OFFLINE]`, `[ONLINE]`, `[RECEIVING]`) now types out like 80s terminal output: one character at a time with a solid block cursor, then the cursor blinks after it. Each new state types out again, and a change is picked up within a fraction of a second instead of at the next clock tick.
- `[RECEIVING]` stays in inverse video (highlighted) for as long as the scanner is receiving.
- `[OFFLINE]` is now the dimmer phosphor colour instead of red, so the CRT frame is monochrome too.

## v1.2.10: Field radio in coyote, monochrome CRT

- New theme **Field radio (coyote)** in *Tools → Settings… → Appearance → Mode*: the same field radio frame (metal case, screws, stencilled title, link lamp, amber readout window, toggle switches) in coyote brown, with dark brown panels and sand text. The amber readout, lamps and status colours are unchanged.
- The original is now called **Field radio (olive)**. Saved settings and appearance profiles that use it carry on as they are.
- Passes the same readability check as the other framed themes; new tests for its colours, and the real-Qt check paints it.
- **CRT (green)** and **CRT (amber)** are now strictly monochrome: status colours, the coloured buttons (AVOID, START and the like), lines, the Scanner Screen mirror and the waterfall are all shades of the one phosphor colour. Status text stays bright enough to read at a glance; meaning now comes from the words, not the colour.

## v1.2.9: Tidier top bar

- The **PANEL** selector, its **Detach ↗** / **Dock ↙** buttons and the "Choose a panel…" hint under the connection row are gone. They repeated what is already in three places: the ◇ button on each panel's title bar, *View → Detach/Dock …* for each panel, and the right-click menu on a panel's tab. The panels now start right under the Link / Port / CONNECT row.

## v1.2.8: Radar, Field radio, Nixie, Vintage receiver and Glass cockpit themes

- **Five new themes** in *Tools → Settings… → Appearance → Mode*, each with colours and a frame of its own:
  - **Radar**: a dark olive-green console with pale green text. A round radar scope with a turning sweep at the top left, the link and shortcuts as buttons under it, and a thin outline with corner marks round the window.
  - **Field radio**: olive drab panels, khaki text, amber selected tabs. An olive metal case with screws in the corners, a stencilled title, a link lamp, an amber readout window, and toggle switches for the shortcuts.
  - **Nixie**: warm black panels and glowing orange text. The clock in glowing nixie tubes across the top, a neon link bulb, and the shortcuts as glass capsules.
  - **Vintage receiver**: cream panels, dark brown text, brass tabs. A walnut case, a brass nameplate, a pilot lamp, brass knobs for the shortcuts, and a slide-rule dial (25–1300 MHz) whose red needle follows the frequency being received.
  - **Glass cockpit**: black displays, white text, cyan selections, magenta lines, like an aircraft's displays. An annunciator strip (LINK ONLINE / RECEIVING / OFFLINE), a signal-strength tape down the left that follows the RSSI, and softkeys along the bottom.
- As in the other framed themes, status colours keep their meaning, the Scanner Screen mirror and waterfall keep their colours, nothing in the window is covered, and every stylesheet passes the readability check.
- Fonts, first one installed: Radar: Share Tech Mono; Field radio: Stardos Stencil, Allerta Stencil, Black Ops One; Nixie: Nixie One; Vintage receiver: Playfair Display, Libre Baskerville, DejaVu Serif; Glass cockpit: B612 (the free font made for aircraft displays).
- New tests (6 and more frame checks); the real-Qt check paints all five.

## v1.2.7: Appearance profiles

- **New: appearance profiles.** Save everything on *Tools → Settings… → Appearance* under a name and switch between them: theme mode, accent, text size, scanlines, full screen, the title bar, and both fonts.
  - In *Settings → Appearance → Profiles*: pick a profile and **LOAD** (it is used at once and the page shows it), **SAVE AS…** (saves what the page shows, also unsaved changes), **DELETE**.
  - *View → Appearance Profile* lists the profiles (the one in use is ticked) to switch with one click, with *Save Current Appearance As…* and *Appearance Settings…*.
  - A profile with a font that isn't installed keeps it, marked *(not installed)*; the desktop's font is used meanwhile.
  - Profiles are kept with the settings (`~/.config/SDS100Monitor/`), so Back Up Settings and Data includes them.
- New tests (6); the real-Qt check saves, loads and deletes a profile.

## v1.2.6: Font choice

- **New: choose the program's fonts** in *Tools → Settings… → Appearance → Fonts*:
  - **Font**: the font for the whole program, menus, panels, tables and drawn text (charts, graph labels, the waterfall's scale). **System default** (the default) uses your desktop's font, as before (KDE: System Settings → Text & Fonts).
  - **Fixed-width font**: for the Scanner Screen mirror, the Command Console and the transcription engine log. **System default** uses the system's Monospace font.
  - Each list shows the fonts installed on the PC; the fixed-width list only fixed-width ones. Changes apply at once to every open window, and are remembered.
- Sizes still follow **Text size**. The framed themes (Starship console, CRT, LCD, Neon, Punk) keep their own fonts on their frame, menus, tabs and headings; the chosen font is used everywhere else.
- New tests (6); the real-Qt check also chooses fonts and goes back to the system's.

## v1.2.5: Full screen and the title bar

- **New: full screen.** *View → Full Screen* or **F11** (also *Tools → Settings… → Appearance → Window*). The main window fills the screen; F11 again goes back. Remembered for next time.
- **New: show or hide the title bar.** *View → Show Title Bar* or **Ctrl+Shift+T** (also in *Settings → Appearance → Window*). Without the title bar, drag the menu bar's empty space (or the theme's frame) to move the window, double-click it to maximize or restore, and use the grip in the bottom-right corner to resize. Remembered for next time.
- New tests (4); the real-Qt check also goes full screen, hides the title bar and puts both back.

## v1.2.4: Frames of their own, the LCD segment font and the Punk theme

- **CRT, LCD and Neon now have frames of their own** instead of the Starship console layout:
  - **CRT:** an old terminal: a rounded screen bezel, a status line across the top (the title with a cursor, `[ONLINE]`, the clock, UTC and receptions) and a row of `[WATERFALL] [SCREEN] [ANALYZE] [SETTINGS]` keys along the bottom.
  - **LCD:** a scanner-style device: a dark case, an LCD display strip across the top (title, a link LED, and the clock in segment digits) and a row of rubber keys along the bottom.
  - **Neon:** 80s synthwave: a rounded sunset banner across the top (title, link pill, clock), a glowing pink outline round the window, and a perspective-grid strip along the bottom with neon pill buttons. Its colours are as in 1.2.3.
- **New: Punk theme**, a blue-green sci-fi HUD: near-black teal panels, pale green text, bright green tabs with dark text, neon green and cyan accents with electric blue. Its frame has the title in circled letters, the clock top right, a column of square tiles down the left (LINK, WATERFALL, SCREEN, ANALYZE, SETTINGS), a chamfered glowing outline round the window and a tick ruler along the bottom.
- **LCD: a 7-segment style font, SDS Segment**, made for the Monitor and installed with it (in `fonts/`; nothing to install). Digits are 7-segment; letters use 14-segment shapes so every letter is readable. The LCD theme uses it on the frame, menus, tabs, headings, buttons, the status line and the Scanner Information panel; tables and long text keep a normal font.
- The shortcuts and the link state work as before in every frame; in a narrow or short window the last shortcuts are left out rather than squeezed.
- New tests for the frames (each inside the window, clear of the panels, none squeezed, link state shown) and the font; every framed theme still passes the readability check.
- Not yet tested on the real program: checked with the tests and drawings made from the same layouts.

## v1.2.3: CRT, LCD and Neon themes

- **New themes** in *Tools → Settings… → Appearance → Mode*, each with its own frame around the main window (the same layout as the Starship console frame: title bar, shortcut blocks down the side, the readout and a bottom bar):
  - **CRT (green)** and **CRT (amber)**: a black screen in one phosphor colour, a terminal font, outlined buttons with square corners, selected tabs and pressed buttons in inverse video. The frame is drawn as glowing outlines with `[BRACKETED]` labels; a block lights up (inverse) under the mouse, and LINK lights up while receiving. **Scanlines** over the main window, with a tick box in Appearance to turn them off.
  - **LCD**: a grey-green unlit LCD with dark segment-style text; buttons and tabs are dark keys with light text. The frame is a dark device case with key-like blocks, and the readout is a little LCD window (in a 7-segment font if DSEG7 is installed).
  - **Neon**: deep purple panels, near-white text, hot pink tabs, saturated buttons with neon borders. The frame has a sunset-gradient bar across the top, glowing neon blocks, and a perspective grid along the bottom.
- In all of them status colours keep their meaning (green good, amber warning, red bad, cyan control channel), the Scanner Screen mirror and the waterfall keep their own colours, text size applies and accents don't.
- Fonts, first one installed: CRT: VT323, IBM Plex Mono, Share Tech Mono, Terminus, DejaVu Sans Mono; LCD: DSEG14 Classic, Share Tech Mono, IBM Plex Mono, DejaVu Sans Mono; Neon: Orbitron, Audiowide, Michroma, Exo 2. They are used on the frame, menus, tabs and headings.
- New tests (8); the readability test now checks every stylesheet in every framed theme (4.5:1 wherever Dark had it). The real-Qt check paints each frame and the scanlines.
- Not yet tested on the real program: checked with the tests and drawings of each frame from the same measurements.

## v1.2.2: Starship console theme

- **New: Starship console theme.** *Tools → Settings… → Appearance → Mode → Starship console*. A starship-console look: black panels, warm peach text, orange tabs and menu highlights, and buttons as rounded pills in pastel colours with black text.
  - **The main window gets a frame:** an elbow and bar across the top with the title, a column of blocks down the left, and an elbow and bar along the bottom. The frame has margins of its own, so nothing in the window is covered or squeezed.
  - **The blocks down the left:** **LINK** shows OFFLINE (red), ONLINE or RECEIVING (gold); **WATERFALL**, **SCREEN**, **ANALYZE** and **SETTINGS** open those windows. The long block below shows the time, UTC, the year and day of the year, and the reception count from the statistics panel. In a short window the lower blocks are left out rather than shrunk.
  - **What stays the same:** status colours keep their meaning (green good, amber warning, red bad or encrypted, cyan control channel); the Scanner Screen mirror and the waterfall keep their own colours. The text size setting applies, frame included; accents don't apply.
  - **Font:** the frame, buttons, tabs and menus use a tall, narrow font: Antonio if installed (free, from Google Fonts), otherwise Oswald, Bebas Neue, Roboto Condensed, Liberation Sans Narrow or DejaVu Sans Condensed, whichever is found first.
  - Dialogs and the other windows take the colours only, without the frame.
- New tests (20), including one that checks every stylesheet in the program stays readable in the new theme (4.5:1 contrast wherever Dark had it).
- Not yet tested on the real program: checked with the tests and a drawing of the frame made from the same measurements.

## v1.2.1: Phone remote

- **New: control the scanner and listen to it from your phone.** **Tools → Phone Remote…** (also *Settings → Phone remote*). The Monitor serves a phone-sized page that you open in the phone's web browser. On Android, open it in Chrome, then ⋮ → **Add to Home screen**, and it opens like an app. Nothing to install on the phone.
  - **Scanner screen** (a live copy of the scanner's display, with the alert LED) or **Information** (channel, frequency, talkgroup, unit, system, department, site, list, RSSI, hold, battery…).
  - **Controls:** Scan, Channel / System / Department hold, previous and next channel, Avoid and Remove avoid (the phone asks first), **volume** and **squelch** sliders.
  - **Keypad:** every key of the Monitor's keypad (System, Dept, Channel, Menu, Func, Avoid, knob left/push/right, 0–9, ./No, E/Yes, Replay, Light, Range).
  - **Quick keys:** the Favorites List quick keys, with their names from SDS-Manager; tap one to turn it on or off.
  - **Number tag:** go to a list / system / channel number tag, or pick one of the tagged items from SDS-Manager.
  - **LISTEN:** plays what PC AUDIO CAPTURE hears (or the SDS200's network audio) on the phone, about a quarter of a second behind. **Normal** (16 kHz, about 115 MB an hour) or **Data saver** (8 kHz, about 58 MB an hour). PC audio capture has to be on in the Scanner Control panel; recording, transcription and everything else carry on as before.
- **Where it works:** this PC's own network, and away from home through a VPN such as **Tailscale** (or WireGuard). Addresses from the internet are refused unless you tick *Allow any address* (not advised). Don't open the port on your router.
- **Pairing:** the settings page shows a **QR code** for each of the PC's addresses (Tailscale first). Scan it with the phone's camera and the phone is paired; it keeps the key itself. A phone pairs once for each address it uses (the Tailscale address works at home too). **NEW KEY…** unpairs every phone. Twenty wrong keys from one address in a minute lock it out for 5 minutes.
- **Off until you turn it on** (Settings → Phone remote → *Turn on the phone remote*, then Apply). Port 8460; settable. If the phone can't reach the page, the PC's firewall may be blocking the port (the settings page shows the `ufw` command).
- The status bar shows 📱 (and 🔊 while a phone is listening) when phones are using the remote; click it for the settings page.
- Up to 4 phones can listen at once.
- New tests (32), including a check that the QR codes read correctly.
- Not yet tested on a real phone or scanner: checked in Chrome (phone screen size) against a simulated scanner and a test tone. Whether Android keeps playing with the screen off depends on Chrome; keep the page open if it stops.

## v1.2.0: One Settings window

- **New: Tools → Settings…** (Ctrl+,) holds every setting in one window, with a list of pages on the left: Connection; Appearance (with Scanner Information panel and Plasma widget); PC audio capture; Transcription; Alerts (with Alert sounds, Phone alerts, Activity Watch, Weather and Tone-Out, Close Call, Incidents, Aircraft (ADS-B)); Other receivers (SDRTrunk, GQRX, Rdio Scanner); GPS and maps; Reports; Analyze logging; Storage; Macro keypad; Updates.
  - **Save** saves every page you opened and closes, **Apply** saves and keeps the window open, and **Cancel** (or Esc) saves nothing. Alert sounds are the exception: as before, changes there are kept straight away.
  - Each page scrolls when the window is small, and the window remembers its size.
- **Moved out of the menus:** View → Customize Scanner Information… and View → Theme; Tools → SDRTrunk Receiver… and GQRX…; Tools → Alerts → Alert Sounds…, Phone Alerts… and Send Calls to Rdio Scanner…; Tools → Maps → GPS…; Tools → Plasma Widget; Tools → Macro Keypad; Modes → Weather → Name SAME Groups…. The windows you work in stay where they were: Activity Watch, Places and Map, Aircraft, GQRX Scan, Storage, Ten Codes, and the rest.
- **Moved out of the tool windows** (they keep only what you work with, plus a **SETTINGS…** button that opens their page):
  - main window: Baud, Polling, Push updates, Connect at startup and Reconnect automatically (Link, Port and CONNECT stay);
  - Scanner Tools → Alerts: desktop notification, sound and repeat time;
  - Activity Watch: everything in its ALERTS box (IGNORE LIST… and PHONE ALERTS… stay as buttons);
  - Incidents: how calls are joined (minutes apart, at least, same place, back in service) and the alert when an incident grows;
  - Close Call: the new-frequency alert and its minimum signal;
  - Weather and Tone-Out: whether alerts go to the PC and phone, and the SAME group names;
  - Storage: the rules (the window keeps the overview, PREVIEW and CLEAN UP NOW);
  - Daily Report: automatic saving and the daily phone summary (its button is now **SEND SUMMARY NOW**);
  - Aircraft: the ADS-B source and the alert and matching options (the watch list stays);
  - Places and Map: area, distance and finding places in new transcripts (LANDMARKS stays);
  - Analyze: saving site health, channel load and the activity log to files;
  - Check for Updates: checking at start-up and the GitHub repository.
- The **SETTINGS…**, **SOUNDS…** and **PHONE ALERTS…** buttons in the panels and windows, and the GPS indicator in the status bar, now open the Settings window at their page.
- Nothing about how a setting works has changed, and nothing you had set is lost: the settings file is the same.
- New tests (11).

## v1.1.116: Weather alerts reach the desktop and phone again; Phone alerts window

- **Fixed: a weather alert was logged but never shown on the desktop or sent to the phone.** The scanner's alert pop-up (*Warning WX / WX Alert*) has a hidden control character between its two lines. The desktop pop-up command refused text with it, and that stopped the whole alert before the sound and the phone message. Found with the NOAA weekly test on Wednesday, Nov 25 (Weather Alert Priority, SAME 1).
  - Control characters in the scanner's screen text, and in any alert, now become a space (*Warning WX WX Alert*).
  - If the desktop pop-up fails for any reason, the sound still plays and the phone alert is still sent. The status bar says what went wrong.
  - A Weather or Tone-Out alert is no longer dropped without a word. If it isn't shown or sent, the Weather and Tone-Out window and the status bar say why: the *Alert on the PC and phone…* box is unticked, or sending failed. The reason is also kept in `~/SDS100Monitor/mode_alerts/problems.log`.
- **Fixed: the Phone alerts window squeezed its boxes.** *No more than … a hour* and the quiet-hours times were cut in half. They now have rows of their own at full size, the settings scroll when the window is small, and the window opens larger (720 × up to 940).
- New tests (6), including one that takes a weather alert all the way to the desktop pop-up and the phone. The earlier tests stopped short of that step.

## v1.1.115: Storage

- **New: Tools → Storage…** shows what the Monitor's data takes and cleans up by rules you set.
  - **Overview:** the size, number of files and growth a day (average of the last 7 days) of each kind of data, the total, the free space on the disk, and how many days that lasts at this rate.
  - **Rules**, all settable: recordings (MP3s) **90 days** and at most **20 GB** (the oldest go first); the Analyze activity log **30 days**; backups **the newest 5**; incident packages, saved reports, and the history, transcripts and other logs **forever** (they can be given a number of days too: at least 30 for packages and reports, 60 for the logs, which statistics, Activity Watch, incidents, reports and name learning are built from).
  - **Keep free on the disk** (5 GB to begin with): when the free space drops under it, the oldest recordings older than 7 days go first, and you get an alert if it is still low.
  - **Always kept:** recordings of calls in incidents you changed or wrote a note on, calls whose transcript you corrected, and calls that set off an alert (keyword, alert rule, Tone-Out, Weather, Close Call). When a recording goes, its history row, transcript and incident stay; only the audio is gone.
  - **PREVIEW** lists what the rules would remove now, with the day, size and reason, and removes nothing. **CLEAN UP NOW…** asks first. Everything removed is listed in `~/SDS100Monitor/storage_log.csv`.
  - **Automatic cleanup is off** until you tick *Clean up automatically* and save; then it runs once a day in the background, and whenever the disk gets low.
- New tests (11).

## v1.1.114: Attenuator test shows what it is doing

- **Fixed: the attenuator test looked as if it did nothing.** It only said which round it was on, and showed results at the very end (about 15 minutes for a site and NOAA in 4 rounds). Now, while it runs, it shows:
  - what it is doing right now: getting ready, waiting for the scanner to reach the site or frequency (with the seconds before it gives up), or measuring it, with the time left, how many readings it has and the latest decode quality, signal and dBm;
  - *No readings are arriving from the scanner* when the scanner sends nothing to measure;
  - a line for each site or frequency as it finishes, with how many readings it got, or why it was skipped (for example *the scanner didn't confirm the site: Analyze → System Status gave no readings for that site index*);
  - the results so far after each off-and-on pair of rounds, not only at the end.
- **Antenna Test (and so the attenuator test) waits up to 30 seconds** for Analyze → System Status to lock on to a site, instead of 15.
- New tests (2).

## v1.1.113: Set the attenuator in SDS-Manager

- **New: send an attenuator setting to SDS-Manager** (0.1.41 or later), so it is kept in your Favorites Lists and Export to Scanner doesn't undo it.
  - In **Tools → Signal and Attenuator…**, right-click a site or channel in the report → **Attenuator On / Off for this site (or channel) in SDS-Manager…**.
  - After an attenuator test, select a site or frequency in the results and press **SET IN SDS-MANAGER** to send the test's verdict, or right-click it to choose On or Off yourself.
  - SDS-Manager comes to the front (it is started if it isn't running), lists every place it would change, a trunked site of that name in the same system or the conventional channels on that frequency, with the setting now, and changes nothing until you press **CHANGE** there. Then Save Configuration and Export to Scanner as usual.
- New tests (3).

## v1.1.112: Audio Level Check no longer squeezed

- **Fixed: the Signal and attenuator tab of Audio Level Check was unreadable.** Its report table was squeezed to one row and the test's table to slivers with cut-off headings. Now, in every tab of the window:
  - each table keeps room for at least five to eight rows and each list for four items;
  - each tab scrolls when the window is too small for it, instead of squeezing what's in it;
  - columns are as wide as their contents, and the last one takes the rest and wraps;
  - the window opens larger (1120 × 900) the first time.
- The same rules are now used for new windows, and applied to GQRX Scan's tag list and Stopped-on table.
- New tests (4).

## v1.1.111: Signal and attenuator

- **New: Tools → Signal and Attenuator…** (also the **Signal and attenuator** tab in Audio Level Check) advises where the scanner's attenuator helps. The attenuator cuts the radio signal before the scanner decodes it: it helps where a signal is strong enough to overload the scanner (distorted audio, garbled digital voice, other signals mixing in), can help on simulcast systems, and hurts on weak channels. It doesn't change how loud the audio is.
  - **Report:** for the last 7, 30 or 90 days, per trunked site and per conventional channel: calls, median signal and the weakest 10%, how often the attenuator was on, decode quality (from Analyze → System Status with site health saved), and advice, most urgent first: *weak with the attenuator on: turn it off*; *strong but decoding poorly: try the attenuator*; *strong: safe to attenuate, test it*; *weak: keep it off*. Search and Close Call hits aren't judged.
  - **Attenuator test:** measures the sites and frequencies you tick (your Antenna Test references) with the scanner's global attenuator off, then on, then off and on again, so changing conditions cancel out, and says which is better for each. It is judged on decode quality, digital decoding, transmissions heard and interference, never on the signal level (which always drops with the attenuator). The global attenuator is put back as it was afterwards; the results are also in Antenna Test → Compare.
- **New: signal log.** Every reception's signal readings (lowest, median, strongest) and whether the attenuator was on are kept in `~/SDS100Monitor/signal/`. Days from before this version use the first signal reading in the reception history, with the attenuator unknown.
- Worked out by rules, without AI; the scanner's signal readings aren't calibrated, so the thresholds (−50 dBm strong, −95 dBm weak) are starting points and the test decides.
- New tests (12).

## v1.1.110: Audio Level Check fix

- **Fixed: nothing could be clicked in Audio Level Check when it was opened from Transcription → SETTINGS….** The settings window keeps the rest of the Monitor waiting until it is closed, which also blocked the level check opened from it. **AUDIO LEVEL CHECK…** there now saves the settings, closes that window and then opens the level check. Opening it from **Tools** or **LEVEL CHECK…** under PC AUDIO CAPTURE was not affected.
- New test (1).

## v1.1.109: Audio Level Check

- **New: Tools → Audio Level Check…** (also **LEVEL CHECK…** under PC AUDIO CAPTURE, and in Transcription → SETTINGS…) helps set the level that transcribes best: speech peaks between −12 and −3 dBFS, never clipped. Three tabs:
  - **Live:** the input level now, and for each transmission its loudest moment with a verdict (good, too quiet, a little loud, clipped) and a running count. Turn the scanner's volume while calls come in and watch where they land.
  - **Recent recordings:** measures the last 25–200 scanner recordings (not SDRTrunk's or GQRX's): peak, speech level, noise floor, speech over the noise and clipping, overall and per channel, with what to do: for example *Too quiet: raise the scanner volume about 14 dB*, or *clipped on 9 of 50 recordings: lower the volume or the PC's input level*. When speech is close to the noise it says so: that's the signal, not the volume.
  - **Transcription test:** transcribes 5, 10 or 20 recent calls at five levels (as recorded, 6 dB quieter, 6 and 12 dB louder, and normalized) and compares how sure the speech engine was, with every transcript side by side. It runs on your engine and model after any new calls, and changes no recordings or transcripts. It says which level won and what to change.
- **New: Normalize the level before transcribing** (Transcription → SETTINGS…, or the button on the test tab; off to begin with). Each call's level is evened out before the speech engine hears it, so speech sits around −20 dBFS, quiet calls are made louder and loud ones quieter, and nothing is clipped. The MP3s stay as recorded.
- The speech engine now also reports how sure it was of each transcript (used by the test).
- Worked out by rules, without AI; the scanner's volume steps have no published size in dB, so changes are given in dB and you measure again after changing.
- New tests (17).

## v1.1.108: Transcription fix

- **Fixed: 1.1.107 made transcripts worse.** The short list of ten codes 1.1.107 added to what the speech engine is told to expect (10-4, 10-8, 10-23, 10-50, 10-81) made it write loops such as *10, 10, 10, 10, …* instead of what was said, especially with the distil-large-v3 model. It is taken out again. Recognising codes the engine writes as one number (*1081*, *104*) stays: that is done on the text afterwards and doesn't affect the transcribing.
- **New: loops are dropped.** A word written more than three times in a row (*10, 10, 10, 10, …*) is the speech engine stuck on noise or a short burst, not speech, and is left out of the transcript; so is a part the engine itself marks as a loop. A code said twice (*104, 104*) is kept.
- **TRANSCRIBE THIS DAY** can now also redo transcripts a day already has: **WITHOUT A TRANSCRIPT** does only the recordings with none, as before; **ALL AGAIN** redoes the rest too, for example the calls transcribed by 1.1.107, older transcripts without *who said what*, or after changing the model or vocabulary. Transcripts you corrected are kept.
- New tests (2).

## v1.1.107: Ten codes written as "1081"

- **Fixed: a ten code the speech engine wrote as one number ("1081" for 10-81, "104" for 10-4) wasn't recognised.** Such a number now counts as a ten code when a ten-code list in use has that code and nothing around it says it is something else:
  - not before a street or route (*1081 Main Street*, *1050 block of …*, *1012 Hwy 14*);
  - not after a unit, station, road or place word, or a name (*Engine 104*, *Station 1081*, *Highway 1012*, *apartment 1081*, *at 1081*, *Greer 1081*);
  - not part of a time, phone number, amount, decimal or longer number, and not before *degrees*, *miles*, *minutes* and the like;
  - three digits (*104*) only at the end of a phrase, as in *Copy, 104.*
  It works on transcripts you already have, straight away: the Transcription window, incidents, headlines, types, the step-by-step summary, *back in service* (1.1.106) and the reports all see the codes.
- **Transcription** now also shows the speech engine a few ten codes written the usual way (10-4, 10-8, 10-23, 10-50, 10-81), so new transcripts are more likely to write *10-81* in the first place.
- New tests (5).

## v1.1.106: Two new ways of joining calls into incidents

- **New: the same place joins calls.** Calls that name the same address, intersection or landmark within 30 minutes belong to one incident, whatever radios are in them: for example the deputy sent to *100 North Main Street* joins the fire already there, and a call without a unit ID joins when it names the place. *100 N Main St* and *100 North Main Street*, or *Main and 5th* and *5th at Main*, count as the same place.
- **New: back in service leaves the incident.** A unit that says it is back in service or available (*in service*, *available*, *clear the scene*, *back in quarters*, or a ten code meaning that, such as 10-8 on most lists) leaves the incident: its next call no longer joins it just because it is the same radio. This stops one busy unit chaining separate calls into one long incident. With transcripts split by speaker (1.1.105) only the radio that said it leaves; otherwise only when it is the only field unit on the call.
- Both are on to begin with, and can be switched off with **Same place joins** and **Back in service leaves** at the top of History → Incidents…. They apply everywhere incidents are worked out: the daily and period reports, Search Everything, the incident alert and the Plasma widget.
- **History → Incident Accuracy…** now compares the joining rules on your own fixes: the old way, each new rule alone, and both, with *kept together* and *found together* for each. Your fixes were made on incidents joined the old way, so that is what they are applied to; *kept together* and *found together* at the top now describe the rules you have chosen.
- New tests (8).

## v1.1.105: Transcripts split by who is talking

- **New: who said what.** One recording often holds several transmissions: the scanner stays on a talkgroup while dispatch and a unit answer each other. Transcripts are now split one line per radio, for example *Dispatch (UID:3231467): Engine 12, respond to 100 Main.* / *Engine 12 (UID:3237894): Engine 12 copy, en route.*
  - The speech engine now keeps the time of every word (`transcript_words_YYYY-MM-DD.jsonl` beside the transcripts), and PC audio capture notes when each radio keyed up during a recording (`recording_marks_YYYY-MM-DD.jsonl`). Each word goes to the radio talking then; the split is moved to the longest pause near each change, because the scanner reports a radio a moment after it keys up. On the SDS200's network audio the stream delay is allowed for.
  - Recordings made before this version have no keyup marks: the unit ID log is used instead (whole seconds, so less exact). Calls with no unit IDs (analog) are only split at pauses of 1.5 s or more, without names.
  - Shown in **Transcription** (in the list, and as *Who said what* under the transcript), on the incident **Calls** tab, in **EXPORT INCIDENT…** and in incident packages (page and calls.csv). The transcript itself is unchanged, so search, keyword alerts, ten codes and places work as before.
  - **Incidents:** when a call is split, *en route*, *on scene*, *transporting* and *back in service* go only to the radio that said it, instead of every radio in the call. The unit bars follow.
  - **Unit Name Suggestions** also learn from calls with more than one radio, from each radio's own part.
  - Transcripts made before this version have no word times: **TRANSCRIBE AGAIN** or **TRANSCRIBE THIS DAY** in Transcription gives them the split. A transcript you corrected by hand isn't split.
  - **Transcription → SETTINGS… → Split transcripts by who is talking** (on to begin with) turns the word times off; transcribing is a little slower with them.
  - Worked out by rules, without AI: a word or two at a change of speaker can land on the wrong side, and a very quick exchange can be missed.
- New tests (14).

## v1.1.104: Edit transcripts from the Incidents window

- **New: correct a call's transcript in History → Incidents….** On the **Calls** tab, right-click a call → **Edit Transcript…**, or select it and press **EDIT TRANSCRIPT…**. The window shows the call's time, talkgroup and units, with **▶ PLAY** to listen while you type; **SAVE** keeps your wording.
  - It is saved exactly as **SAVE CORRECTION** in Transcription saves it (the model column then says *(corrected)*), and an open Transcription window shows it straight away.
  - A recorded call that was never transcribed can be given a transcript the same way. A call with no recording can't, and the Monitor says so.
  - The incident is then worked out again with the new words, so its headline, type, step-by-step summary and ten codes follow your correction, and the same call stays selected.
- New tests (2).

## v1.1.103: Incidents window no longer crowds out its list

- **Fixed: in History → Incidents…, a big incident squeezed the incident list down to one row.** The step-by-step summary, the unit bars and the calls were stacked under the list and took all the room. Now:
  - they are three tabs under the list: **Step by step**, **Units over time (n)** and **Calls (n)**, each scrolling on its own; the tab you used last opens next time;
  - the list always keeps room for about five incidents, and the bar between the list and the tabs can be dragged; where you leave it is remembered;
  - the line above the tabs names the first six units and *+n more*; hover over it for all of them. The full list is also at the top of **Step by step** and in **EXPORT INCIDENT…**.
- New tests (2).

## v1.1.102: Incident accuracy report

- **New: History → Incident Accuracy…** measures how well the Monitor joins calls into incidents, using your own fixes in **History → Incidents…** (merges, splits, calls taken out, hidden incidents, types you set). For each day you fixed something it works the incidents out twice, without and with your fixes, and compares them:
  - how many incidents it found and how many you changed or hid, and how many fixes of each kind you made;
  - **Kept together:** of the call pairs the Monitor put in one incident, the share you left together. Low means incidents **run together** (you had to split them or take calls out).
  - **Found together:** of the call pairs that belong together after your fixes, the share the Monitor had already joined. Low means incidents **broken up** (you had to merge them).
  - a one-line conclusion naming the main kind of mistake;
  - where the fixes were, by talkgroup or channel, and which incident types you changed (worked out → yours).
  Choose the last 30 or 90 days, the last year or all your fixes; **COPY** copies the report as text. Only days with fixes are counted, since a day you checked and found right can't be told from one you never opened. The report is worked out by fixed rules and is only as good as the fixes it's given. It's the measure for the next changes to how incidents are joined.
- New tests (8).

## v1.1.101: Scanner Screen shows the scanner's icons

- **Fixed: squares at the ends of lines in the Scanner Screen window.** The scanner draws a few icons with character codes of its own, and the Monitor read them as text it couldn't show. It now reads the screen byte for byte and draws them:
  - **…** where the scanner cuts a name short, for example *Greenville County Simulc…* (codes 0x06 0x07);
  - the **signal bars** beside the clock (codes 0xAC 0xAD; 0xA4–0xAD are taken as 0 to 4 bars);
  - any other icon code as a dim dot. **Copy Screen Text** writes *…* and the bars as characters, and an unknown icon as its code, for example `{0x1A}`, so new ones can be added.
  Found from a real SDS100 screen reply (firmware 1.26.01).
- **Fixed: the Plasma widget's *Today* lines could wait up to two minutes after the PC started** (a timer counted from the PC's start instead of from never).
- New tests (4).

## v1.1.100: Choose and arrange the reception history and statistics columns

- **New: move, hide and show columns** in the main window's **Reception History** and **Reception Statistics**:
  - **Drag a column heading** left or right to move the column.
  - **Right-click a heading** for the list of columns: tick or untick each one to show or hide it. **Show All Columns** brings back any hidden ones; **Reset Columns** puts the order, widths and columns back as they came. At least one column always stays.
  - The order, the hidden columns and (in Reception History) the widths are remembered for next time. They are kept by column name, so a column added in a later version simply appears at the end.
  - Only the window changes: the CSV files, exports, copying a row and the search box still use every column.
- New tests (6).

## v1.1.99: Scanner Control fits a narrow panel

- **Fixed: a narrow Scanner Control panel cut its contents off.** Making the panel narrower left its contents at full width, so the sound input, the input level, the status lines and the right-hand buttons were cut off, with a sideways scroll bar. Now everything in the panel gets narrower with it:
  - the control buttons (RESUME SCAN, CHANNEL HOLD…), READ CLOCK / SET CLOCK FROM PC and SETTINGS… / RECORDINGS… go one under the other when there isn't room for two side by side;
  - lists such as the sound input and the number tag list show shortened text (the full text is in the list when you open it);
  - status lines and notes wrap onto more lines;
  - the panel no longer scrolls sideways, only up and down.
- New tests (2).

## v1.1.98: Scan with GQRX

- **New: GQRX Scan.** **Tools → GQRX Scan…** (or **SCAN…** in Tools → GQRX…) turns GQRX into a scanner: the Monitor tunes GQRX from one frequency to the next and stops when GQRX's squelch opens. It stays until the signal has been gone for **Ends after** (Tools → GQRX…, 2 s), then carries on.
  - **What to scan:** **GQRX bookmarks**, with the tags you tick (your own bookmarks, or the ones exported from the Monitor), or **a frequency range** from one frequency to another in steps of so many kHz (up to 20,000 frequencies), in one mode or by band. Bookmarks are scanned in their own mode and bandwidth.
  - **Time on each frequency** (200 ms to begin with) sets the speed: about 4 frequencies a second. Shorter scans faster, but GQRX's signal reading needs a moment to catch up after each change.
  - **HOLD** stays on the frequency it stopped on, also after the signal goes; **RESUME** carries on. **SKIP THIS FREQUENCY** leaves it out until the scan is stopped.
  - The window shows what is being scanned and how fast, or where it has stopped with the signal and squelch level, and lists every frequency it stopped on, newest first. Double-click one to stop the scan and listen there.
  - With logging on in Tools → GQRX…, what the scan stops on is logged and recorded like any GQRX reception, even while GQRX would otherwise follow the scanner (following waits while GQRX scans).
  - The scan won't run with GQRX's squelch off, and says so.
- New tests (9).

## v1.1.97: GQRX bookmarks from what the scanner heard

- **New: Export GQRX Bookmarks.** **Tools → GQRX… → EXPORT BOOKMARKS…** adds the frequencies the scanner has heard to GQRX's bookmarks (`~/.config/gqrx/bookmarks.csv`), so they show as labels on GQRX's waterfall and in its bookmark list, ready to tune.
  - Choose what goes in: **Close Call frequencies** (with your names from the Close Call window; ignored ones left out), **Custom Search and Discovery hits**, and **conventional channels** the scanner heard (with the scanner's channel names). Trunked talkgroups aren't included, and neither are SDRTrunk's or GQRX's own receptions. Choose **Heard in**: the last 30 or 90 days, the last year or all history. The window lists every frequency before you export.
  - Tags: *SDS Close Call*, *SDS Search hits*, and *SDS* plus the system name for channels, each with its own colour in GQRX. The best name wins when a frequency was heard several ways: your Close Call name, then the scanner's channel name, then an unnamed Close Call or search hit.
  - The mode comes from the recordings (AM, Narrow FM, USB…), or from the band.
  - Your own GQRX bookmarks are kept, and a frequency you have bookmarked already (within 1 kHz) is left out. Exporting again replaces what the last export added (bookmarks whose tags all start with *SDS*). The old file is copied first (`bookmarks.csv.before-sds-…`).
  - GQRX writes its bookmarks when it closes, so the export waits until GQRX is closed and says so.
- New tests (5).

## v1.1.96: Tune GQRX from the Monitor, and GQRX following the scanner

- **New: Tune GQRX Here.** Right-click a reception in the history, a Close Call frequency, a Custom Search or Discovery hit, the Scanner Information panel, or the waterfall graph → **Tune GQRX Here**. GQRX jumps to that frequency, so you can look at the signal on GQRX's own wide waterfall: its bandwidth, whether it's digital, whether it's interference. The waterfall's right-click menu also has **Tune Scanner Here**.
  - The mode is the scanner's where GQRX has it (AM, FM, USB, LSB, CW). Digital modes (P25, DMR…) become FM: GQRX can't decode them, but shows and plays the signal. Otherwise the mode comes from the band: AM below 30 MHz and on airband, WFM on FM broadcast, FM elsewhere.
  - It works whether or not the Monitor is logging GQRX; GQRX's Remote control must be on. The status bar says when GQRX has tuned, or why it couldn't.
- **New: GQRX follows the scanner.** In **Tools → GQRX…**, under *Tuning GQRX*, **Follow the scanner** tunes GQRX to each conventional frequency the scanner stops on; **Also trunked voice channels** includes trunked calls (GQRX then jumps with every call). While GQRX follows the scanner, GQRX receptions aren't logged, since they would be the scanner's own calls a second time.
- **New: tune GQRX by hand** from the same window: type a frequency in MHz, choose a mode or leave *Mode by band*, and press **TUNE GQRX**.
- New tests (6).

## v1.1.95: GQRX as a second receiver

- **New: GQRX as a second receiver.** **Tools → GQRX…** connects to GQRX's remote control (port 7356 on this PC). Each time GQRX's squelch opens, the Monitor logs a reception and records it, so shortwave and other GQRX listening gets the reception history, recordings, transcription, alerts, incidents and reports. In GQRX: turn on **Remote control**, press **UDP** in the Audio panel (the Monitor records the audio it sends to port 7355), and set the squelch just above the noise.
  - A reception lasts from the moment the signal reaches GQRX's squelch level until it stays below it for **Ends after** (2 s, so SSB speech stays in one piece). Shorter than **Shortest reception** (1 s) isn't logged; a broadcast station is split into pieces of **Longest piece** (5 minutes). Tuning GQRX to another frequency ends a reception.
  - System is **GQRX** (you can rename it). Channel and department come from your GQRX bookmarks (name and tag) when one is on the frequency; otherwise the frequency and mode, for example *7200.0 kHz USB*, in department *Shortwave* below 30 MHz.
  - Recordings are MP3s like the others (`…_gqrx.mp3`), with the mode in the recordings index. Without UDP audio, receptions are still logged.
  - The window shows what GQRX is tuned to, its signal and squelch, whether the squelch is open, and whether audio is arriving. It warns when GQRX's squelch is off, since then nothing is logged.
  - The Source column, the daily report and incident packages show **GQRX** for these receptions. They aren't sent to Rdio Scanner unless you tick that.
- New tests (14).

## v1.1.94: SDRTrunk as a second receiver

- **New: SDRTrunk as a second receiver.** **Tools → SDRTrunk Receiver…** lets [SDRTrunk](https://github.com/DSheirer/sdrtrunk) send its calls to the Monitor, the same way it sends them to Rdio Scanner. In SDRTrunk add one more Rdio Scanner stream (Playlist Editor → Streaming) with the address and API key the window shows, and give that stream to the talkgroups you want in the Aliases tab. SDRTrunk's **Test** button works: the Monitor answers it the way Rdio Scanner 6 does.
  - **Record what arrives** (the setting to start with): each upload is listed in the window with every field SDRTrunk sent (the key hidden), and its MP3 is kept in `~/SDS100Monitor/sdrtrunk/test/` (the newest 20). Nothing is added to the history. **COPY** copies the list.
  - **Add calls to the Monitor:** each SDRTrunk call goes into the reception history, unit ID log and recordings like a scanner reception, so transcription, incidents, reports, Activity Watch, alerts, incident packages and SDS-Manager's Check Heard Talkgroups use it too. Names come from SDRTrunk's aliases, or else from the names the scanner uses for that talkgroup.
  - **Heard by both:** when the scanner logged the same talkgroup at the same time (within 4 seconds, adjustable), the SDRTrunk call is merged into the scanner's call instead of added: its recording is kept with the call (and becomes the call's recording when the scanner call has none), and a radio ID the scanner missed is added. A call only SDRTrunk heard is added as a new call, so SDRTrunk fills the gaps. While the scanner is connected, an SDRTrunk call waits up to 10 seconds for the scanner's copy (longer while the scanner is still on that talkgroup). **Keep both as separate calls** turns merging off.
  - **Systems:** SDRTrunk sends a system number. Name each one in the window; use the scanner's system name to merge only with that system's calls.
  - It listens on this PC only (port 3011) unless you choose the local network, for SDRTrunk on another PC. Every upload needs the API key.
  - SDRTrunk calls are not sent on to Rdio Scanner unless you tick **Also send SDRTrunk calls to Rdio Scanner** (SDRTrunk can send there itself; both would make every call twice).
- **New: where each call came from.** The main window's reception history has a **Source** column (Scanner, SDRTrunk, or Scanner + SDRTrunk), also in Reception Details. Right-click a merged call → **Play SDRTrunk Recording** plays SDRTrunk's copy. The daily report shows calls per receiver once SDRTrunk has sent any, and incident packages show the source of each call (also a new **Source** column in `calls.csv`). The history files keep their format: the sources are kept beside them, in `~/SDS100Monitor/sources/`.
- New tests (26).

## v1.1.93: Incident packages, unit bars, today in the Plasma widget

- **New: incident packages.** In **History → Incidents…**, **SAVE INCIDENT PACKAGE** (or right-click an incident → **Save Incident Package**) makes a folder in `~/SDS100Monitor/incidents/`, named by the start, the type and the headline, and a `.zip` of it ready to send:
  - `index.html`: open it in a browser. Headline, date and times, type, your note, the step-by-step summary, the unit bars, places (with map links), ten codes, and every call with its time, talkgroup, units, length, transcript and a player for its recording.
  - `recordings/`: copies of the calls' recordings (PC audio capture), numbered in order.
  - `incident.pdf`: the same page without players (it lists the recording files).
  - `calls.csv`: the calls, with the recording file of each.
  - The window says how many recordings were included and offers **OPEN PAGE** and **OPEN FOLDER**. A package is never overwritten; a second one gets `_2`.
  - Packages go in the **Recordings** part of Tools → Back Up Settings and Data…, since they are mostly recordings.
- **New: a bar for each unit in an incident.** Under the step-by-step summary in the Incidents window (and in the package), each unit runs from its first call to its last: grey while it is only heard, then **en route**, **on scene** and **transporting** as the calls said, until **back in service** (✓). Small marks show its calls. A unit on scene or transporting with no "back in service" stays so until the incident ends.
- **New: today in the Plasma widget.** Under the scanner panel: today's calls and incidents, the incidents going on now (a call in the last 10 minutes) with their headlines, and the last alert. The Monitor works it out every 2 minutes, only while the widget is showing. The widget's settings have **Today: Show today's calls, incidents going on and the last alert** to turn it off.
- New tests (13).

## v1.1.92: More in the daily report, SDS-Manager link, morning summary on the phone

- **New sections in the daily report:**
  - **Talkgroups and channels not heard in the previous 30 days** (and a count in the summary). Close Call hits are left out; they have their own section.
  - **New Close Call frequencies:** frequencies with Close Call hits that day and none in the previous 30 days, with hits, first hit and your name for them.
  - **Aircraft:** ADS-B alerts (emergency squawks, watched aircraft) and the callsigns heard on the air that were matched to ADS-B.
  - **Site health:** from the site health log (Analyze), each site's average signal and decode quality, its worst decode quality and when, and how many logged intervals were under the low level set in Analyze.
- **New: check heard talkgroups in SDS-Manager.** **Tools → Check Heard Talkgroups in SDS-Manager…** opens SDS-Manager's Check Heard Talkgroups with RadioReference (SDS-Manager 0.1.40 or later) for the last 30 days. In the report window, the link under the new talkgroups (daily) or *Heard for the first time* (weekly, monthly, range) opens it for the days of that report. Saved PDF and HTML reports keep the text without the link.
- **New: a summary of each day on your phone.** In **History → Daily Report…**, tick **Send a summary of each day to my phone at** and choose the hour (7:00 to begin with). The next morning the day before is sent through Phone Alerts: calls and time on air (and busier or quieter than usual), incidents by type, time to first unit on scene, the biggest incident, new radios, talkgroups and Close Call frequencies, and alerts. It is sent once, even if the Monitor starts later that day; quiet hours and the alert kinds don't apply, the hourly limit does. **SEND NOW** sends the summary of the day shown.
- New tests (11).

## v1.1.91: Weekly, monthly and date-range reports

- **New: reports for a week, a month or any range of days.** **History → Daily Report…** has a new **Report** choice: **Day** (the daily report, as before), **Week** (Monday–Sunday), **Month**, or **Date range** (from one day to another).
  - **Summary:** receptions, time on air and calls per hour listened, each compared with the period just before (the previous week, the previous month, or a range of the same length); hours listened, the busiest day, systems, radios heard, talkgroups heard for the first time, incidents by type, the median time to first unit on scene, transcribed calls and alerts by kind.
  - **Day by day:** a bar for each day's calls, with time on air, incidents and hours listened.
  - **Activity by hour** across the whole period.
  - **Busiest talkgroups and channels**, with their calls in the previous period beside them.
  - **Rising and falling:** talkgroups at least twice as busy as in the previous period (20 calls or more), or half as busy or less (where 40 or more were expected), allowing for how long the Monitor was listening.
  - **Heard for the first time:** talkgroups, channels and radios not heard in the 30 days before the period began.
  - **Biggest incidents:** the 12 with the most units, with their type, headline, talkgroups and your notes.
  - **Most active radios.**
- **SAVE PDF…**, **SAVE HTML…** and **OPEN IN BROWSER** work for every kind of report.
- **New: save each finished week and month automatically.** Beside the daily automatic saving, tick **and each finished week and month**: weekly reports (`weekly_report_YYYY-MM-DD`, named by the Monday) and monthly reports (`monthly_report_YYYY-MM`) are saved in the reports folder in the same formats, for the last 4 finished weeks and 2 finished months.
- Each day is worked out once and kept while the Monitor runs, so a month is quick the second time; a day is worked out again when its history or your incident fixes change.
- New tests (14).

## v1.1.90: Start Rdio Scanner with the Monitor

- **New: the Monitor can start Rdio Scanner for you.** In **Tools → Alerts → Send Calls to Rdio Scanner…**, tick **Start Rdio Scanner when the Monitor starts, if it isn't running**.
  - A few seconds after the Monitor starts, it checks whether the server address answers. If it does, nothing is started. If it doesn't, and the address is this PC, the Monitor starts Rdio Scanner and waits up to 20 s for it to answer; calls that were waiting are then sent.
  - **Start it with** lists what **DETECT** found on this PC: a systemd user service, a system service (which asks for your password each time), or the `rdio-scanner` program on the PATH or in the usual unpacked-release folders (`~/rdio-scanner…`, `~/Downloads/rdio-scanner…`, `/opt/rdio-scanner…`, `~/.local/bin`, `/usr/local/bin`). **Automatic** uses the first one found; **Program…** with **BROWSE…** chooses the file yourself, with optional **Arguments** (for example `-listen :3000`).
  - A program is started in its own folder (where Rdio Scanner keeps its database), keeps running on its own, and writes its messages to `~/SDS100Monitor/rdio-scanner.log`.
  - **Stop it when the Monitor closes** stops only a program the Monitor started itself. A service, or a server that was already running, is never stopped.
  - **START NOW** does the same straight away. What happened is shown in the window and the status bar.
  - A server on another computer is never started; the Monitor says so.
- New tests (15), including starting and stopping a stand-in Rdio Scanner program for real.

## v1.1.89: SDS200 over the network

- **New: connect to an SDS200 over its Ethernet port.** At the top, **Link** chooses **USB** (all models, as before) or **Network (SDS200)**. On Network, type the SDS200's IP address (from the scanner's network settings) where the port was; add `:port` only if it isn't the usual UDP 50536. Baud is hidden on Network.
  - Everything that works over USB works the same over the network: the information panel, keypad, waterfall, push updates, Discovery, Analyze, the scanner menu and the rest. The Monitor sends the same commands; only the cable is different.
  - Connecting checks that the scanner answers (for up to 3 seconds). A wrong address or a scanner that is off gives an error, and with **Reconnect automatically** the Monitor keeps trying (5, 10 … 30 s apart), as it does when a USB cable is unplugged. If the scanner stops answering for 15 s, the Monitor reconnects.
  - The USB port and the network address are kept separately, so changing **Link** back and forth doesn't lose either. Change **Link** after disconnecting.
- **New: SDS200 network audio.** In PC AUDIO CAPTURE, **INPUT** has a new last entry, **SDS200 network audio (RTSP)**: recordings, transcription, Rdio Scanner uploads and everything else that uses recorded audio then take the SDS200's own audio stream instead of a sound card, with no audio cable. It uses the address in **Link → Network**; ffmpeg receives the stream.
  - The stream reaches the PC a little after the scanner reports a reception, so recording carries on longer (**SETTINGS… → SDS200 network audio → Extra delay**, 1 s to begin with). **Transport** (Automatic, UDP or TCP) and the stream's name (normally `au:scanner.au`) are there too.
  - If the stream drops or goes silent for 10 s, it is started again by itself (5, 10 … 30 s apart), and the status line says so.
- The scanner line now accepts the SDS150 and SDS200 by name instead of asking *not an SDS100?*.
- **Not tested on a real SDS200 yet.** The network link and audio were checked against a simulated SDS200 on the PC and the real ffmpeg; the SDS100 and SDS150 over USB work as before.
- New tests (16).

## v1.1.88: Incident types, notes, an alert when an incident grows, and alerts in the daily report

- **New: incident types.** Each incident is *Fire*, *EMS*, *Law*, *Traffic*, *Weather / hazard* or *Other*, worked out from words (no AI): what was said and the ten codes' meanings count twice, the department and channel names once; unit call signs such as *Engine 12* don't count. On a tie, Traffic comes first, then Fire, Law and EMS.
  - A coloured **Type** column, a type filter beside Search, and counts in the line above the list (*By type: 3 fire, 2 EMS*).
  - Right-click → **Set Type** to choose it yourself (or back to *Automatic*); it is kept with your other fixes.
- **New: notes.** Right-click an incident → **Note…** for your own note. It shows under the headline, in the Notes column, in Export and in the daily report, and Search finds it. **Undo My Changes** keeps your note.
- **New: an alert when an incident grows.** In the Incidents window, tick **Alert when an incident going on now reaches [5] units or more than one agency**. Today's incidents are worked out every two minutes in the background (your fixes included), and each incident alerts once for each reason while it is still going (a call in the last 10 minutes). It has its own sound in **Alert Sounds** (*Incidents: an incident grows*) and its own tick in **Phone Alerts** (off to begin with).
- **Daily report:** incidents by type in the summary, a **Type** column, your notes under the headlines, and a new **Alerts** section: every alert the Monitor gave that day (unusual activity, new talkgroups and radios, Close Call, aircraft, keywords, alert rules, growing incidents), counted by kind, with the last 40 listed. Weather and Tone-Out stay in their own section.
- Every alert is now also written to `~/SDS100Monitor/alerts/alerts_YYYY-MM-DD.csv` (included in backups with the history).
- New tests (11).

## v1.1.87: Fix incidents, what happened step by step, and a fuller daily report

- **New: fix incidents yourself** in History → Incidents… (right-click):
  - on an incident: **Edit Headline…**, **Merge with Another Incident…** (the nearest are listed first), **Hide (Not an Incident)** and **Undo My Changes to This Incident**;
  - on a call in the timeline: **Take This Call Out of the Incident** and **Start a New Incident from This Call**.
  - Your fixes are kept for each day (in `incident_edits.json`) and used everywhere incidents appear: the Incidents window, Search Everything and the daily report. An incident you changed is kept even if it has fewer calls than *At least … calls*, and its notes say *changed by you*. **Show hidden** lists hidden incidents again.
- **New: what happened, step by step.** Under an incident's headline: how it started (the talkgroup and the first words said), moves to other talkgroups or systems, and when each unit was en route, on scene, transporting and back in service, from its calls' ten codes and words. It ends with one sentence, for example *24 min, 12 calls, 3 units; first on scene after 6 min (Engine 12)*. It's in **EXPORT INCIDENT…** too.
- **New: time to first unit on scene**, as an **On scene** column in Incidents and in the daily report, with the median for the day.
- **Daily report:**
  - **Listening:** how long the Monitor was reading the scanner, and when (for example *18 h 20 min (00:00–02:10, 06:05–23:59)*), so a quiet day can be told from a day the Monitor was off. The Monitor now notes each minute it is reading the scanner, in `~/SDS100Monitor/coverage/`; days before this version show the hours with calls instead.
  - **Compared with normal:** calls in the hours listened to against the same hours on the previous 28 days (after 5 days of history), and a section listing the talkgroups much busier or quieter than usual.
  - **First unit on scene** in the summary, and an **On scene** column for each incident. Hidden incidents are left out, and your own headlines are used.
- Backups (Tools → Back Up Settings and Data…) include your incident fixes with the settings, and the listening record with the history.
- New tests (17).

## v1.1.86: Back up and restore settings and data

- **New: Tools → Back Up Settings and Data…** puts the Monitor's settings and data in one .zip file, for a reinstall or another computer. Tick what goes in:
  - **Settings:** every setting (alerts, alert sounds, phone alerts, Rdio Scanner, keypad, windows and the rest), with unit names, the information panel, ten codes, Close Call notes and your own alert sound files.
  - **History and logs:** receptions, unit IDs, activity, site health, channel load, places, aircraft, antenna tests and reports.
  - **Recordings:** recorded audio (not ticked to begin with; it can be large).
  - Each shows how many files and how much space. The backup goes in ~/SDS100Monitor/backups unless you choose somewhere else (a USB stick, say). It holds passwords and tokens as they are in the settings, so keep it private. The transcription engine is not included.
- **New: Tools → Restore Settings and Data…** chooses a backup, shows when and by which version it was made, and lets you tick which parts to put back, with how many files will be added, replaced or are already the same.
  - Files in the backup replace the ones here with the same name; everything else stays. Anything replaced is saved first in backups/ as *Before restore …zip*, which can be restored like any backup.
  - The Monitor closes, restores (after everything it was doing is saved, so nothing writes the old settings back), and starts again, then says what was restored.
  - On another computer, your own alert sounds are put in ~/SDS100Monitor/sounds if they aren't where they were, and settings that pointed into the old data folder point into the new one.
  - Every file is checked against the backup's checksums; a damaged or unknown file is refused, and nothing outside the data folder and the settings file is written.
- New tests (19).

## v1.1.85: A sound for each kind of alert

- **New: Tools → Alerts → Alert Sounds…** chooses what each kind of desktop alert plays, all on one page (also **SOUNDS…** beside the Sound box in Scanner Tools → Alerts):
  - Activity Watch (unusual activity, new talkgroup, new radio, radio back), Tone-Out, Weather Alert (SAME / FIPS), Close Call, Aircraft (ADS-B: emergency squawks and watched aircraft), keyword alerts and other alert rules.
  - For each: one of the system's sounds (the sound themes in /usr/share/sounds, such as KDE's Ocean and freedesktop, and your own in ~/.local/share/sounds), a sound file of your own (.wav, .ogg, .oga, .flac or .mp3), or None.
  - A volume for each (0–100%) and a **TEST** button that plays it as an alert would.
  - **USE ONE SOUND FOR ALL…** copies one alert's sound and volume to the others; **RESET TO DEFAULTS** puts every alert back to the system's message sound at full volume.
  - **Play a sound with alerts** at the top is the same switch as the Sound box in Scanner Tools → Alerts: off means every alert is silent.
- Nothing changes until you choose: every alert starts with the sound all alerts played before (freedesktop's *message-new-instant*, full volume).
- Sounds play through paplay (PulseAudio / PipeWire), pw-play or ffplay, whichever can play the file (MP3 goes to ffplay, which comes with ffmpeg). A missing file or theme sound falls back to the system's message sound and says so in the status bar; with no player at all the desktop beep is used.
- The same alert's sound isn't restarted on top of itself when several arrive at once.
- New tests (22).

## v1.1.84: Scanner Information as a Plasma widget

- **New: an SDS100 Scanner widget for KDE Plasma 6.** Right-click the desktop or a panel → Add Widgets… and search for "SDS100".
  - **On a panel:** the channel and frequency with a dot that lights up while receiving (you choose the fields in the widget's settings). Click it for the full panel; middle-click opens the Monitor.
  - **On the desktop:** the full Scanner Information panel, with the lines, colours and conditional colours from View → Customize Scanner Information….
  - **Buttons:** Hold, Scan, Avoid (press twice) and Remove avoid; they can be hidden in the widget's settings.
  - Weather Alert and Tone-Out show in the widget's heading while they run.
- The widget gets everything from the Monitor, which keeps the scanner's port, so the Monitor has to be running; the widget has a button to start it. The Monitor answers only on 127.0.0.1, with a key in ~/SDS100Monitor/widget.json that only you can read.
- **Tools → Plasma Widget:** turn sharing off or on, and how to add the widget.
- The .deb installs the widget for everyone; install.sh installs it for you.
- New tests (7).

## v1.1.83: SAME group names, and Weather Alert Priority

- **New: the SAME groups show their names** in Modes → Weather and on the Weather and Tone-Out window's buttons ("Weather Alert: Same 1 – GRVL"). The scanner has no command that lists them, so each name is learned from the scanner's status report the first time that group is started from the Monitor.
  - **Modes → Weather → Name SAME Groups…** to type your own names (kept over the scanner's), or clear one so it's learned again.
- **New: Weather Alert Priority** (the scanner keeps checking the weather channels for alerts while it scans your lists). Turn it on or off, or check it, from the Weather and Tone-Out window (PRIORITY ON / PRIORITY OFF / CHECK) or Modes → Weather. It's set through the scanner's Weather menu, like the Close Call mode.
- New tests (9).

## v1.1.82: Its own task manager entry, and one Monitor at a time

- **Fixed: SDS100 Monitor and SDS-Manager shared one task manager entry** (both run as python3), so the open windows were grouped together, and clicking the launcher for the one not shown started a second copy.
  - The Monitor now has its own name and desktop entry (`sds100-monitor`); SDS-Manager 0.1.30 does the same (`sds-manager`). Each gets its own icon in the task manager.
  - Starting the Monitor again, from the menu or `sds100-monitor`, brings the open window forward instead of opening a second Monitor (two would fight over the scanner's port).
- New tests (1).

## v1.1.81: Search a frequency in RadioReference

- **New: Search Frequency in RadioReference (SDS-Manager)…** — right-click a reception or the Scanner Information panel, or Tools (where you can type any frequency). SDS-Manager 0.1.28 or later searches RadioReference for it with your own account and shows what uses it: conventional frequencies, and the site frequencies of trunked systems, in the county chosen in its Database Contents or the whole state. A conventional result can be added to a Favorites List from there.
- The search is done by SDS-Manager, whose RadioReference access is approved; the Monitor only sends it the frequency.
- New tests (2).

## v1.1.80: Scan profiles apply much faster

- **Fixed: applying a scan profile was slow** (with many Favorites Lists it took long enough to look as if nothing happened). Each command waited for the scanner's answer before the next one was sent. Now all the reads go together, then all the changes, then all the checks; answers are matched by their list and system key numbers as they come back.
- The status line counts down while it works ("reading… 12 to go").
- A command the scanner doesn't answer is given up 6 seconds after the last answer, and named in the status line.

## v1.1.79: Scan profiles: see what changes, and check it took

- **Fixed: after applying a scan profile, the quick key buttons didn't change.** Only the Favorites List keys were read back; the system and department grids kept showing the old state. All three are read again now.
- **Applying a scan profile now reads every set of quick keys first**, then shows exactly which keys go On and Off (with their names) and asks once. Nothing is changed until you say Yes.
- **It never switches off every Favorites List key** (the scanner would show nothing to scan). A profile that would is refused, with what to check.
- **A warning in that question when SDS-Manager has changes that aren't on the scanner yet**: if quick keys were renumbered there, the profile's numbers may switch other things on the scanner. Export to Scanner first.
- **After setting, each set is read back**; anything the scanner didn't take is named in the status line.
- New tests (2).

## v1.1.78: Site quick keys

- **New: "Site quick key" for the Scanner Information panel** (View → Customize Scanner Information…): the quick key of the trunked site being scanned, as the scanner reports it. A site's key is one of its system's department keys (SDS-Manager 0.1.22 sets them).
- **Hold** in the panel now includes a site hold.
- Department quick key names from SDS-Manager 0.1.22 include sites, marked "(site)", in Scanner Tools → Quick Keys (no change needed here for that).
- New test checks.

## v1.1.77: Avoids in Scanner Tools

- **New: Scanner Tools → Avoids tab.** READ AVOIDS reads every system, site, department, channel and talkgroup in the scanner's Favorites Lists and shows them in one table with their avoid state (Off, Temporary in orange, Permanent in red) and where they are (list › system › department).
  - Show only avoided items, only some kinds (systems, sites, departments, channels, talkgroups), or find by name.
  - Select one or many rows (Ctrl/Shift+click) and use TEMPORARY AVOID, PERMANENT AVOID… or REMOVE AVOID (also on right-click). REMOVE ALL TEMPORARY AVOIDS… clears them in one go.
  - Untick "Include channels and talkgroups" for a quick read of systems, sites and departments only; STOP ends a long read.
  - You are asked before a permanent avoid and before changing more than 10 items at once. SDS-Manager 0.1.21 or later keeps permanent avoids at the next Export to Scanner.
- New tests (3).

## v1.1.76: SDS-Manager link in both editions

- **Edit in Manager…** and **Add to Favorites List in Manager…** (right-click a reception or the Scanner Information panel, and in Tools) are now in the public edition too. They need SDS-Manager installed (the sds-manager package); the request goes only to SDS-Manager on this computer.
- New: the public edition's tests cover the link (they were personal-only).

## v1.1.75: Permanent avoids survive SDS-Manager's export

- A permanent avoid (or removing one) in Scanner Tools → Favorites now says that SDS-Manager 0.1.21 or later will offer to keep it in your configuration at the next Export to Scanner. Before, exporting a configuration saved earlier quietly undid avoids made on the scanner or from the Monitor.

## v1.1.74: Warns when the scanner is out of date

- **New: a yellow warning above the Scanner Information panel** when the scanner and SDS-Manager seem out of step:
  - SDS-Manager (0.1.20 or later) has saved changes that haven't been exported to the scanner yet; or
  - the scanner is playing a Favorites List that isn't in the configuration SDS-Manager has open (the scanner may have a different configuration).
- Click the warning to hide it until it changes. It updates by itself when SDS-Manager saves or exports, and when the scanner moves to another Favorites List. Nothing is sent to the scanner.
- New tests (3).

## v1.1.73: Add what you hear to a Favorites List; names refresh by themselves

- **SDS-Manager's names, number tags and scan profiles reload by themselves** when SDS-Manager saves them: the Go to Number Tag list and Scanner Tools → Quick Keys update without pressing ↻ or RELOAD NAMES.
- Version notes in the program's comments show the version each feature came in again (a version-number update had changed them all).

## v1.1.72: Favorites List in the Scanner Information panel

- **New fields for the panel:** Favorites List (the list the scanner is playing from, or Full Database), Favorites List quick key and Favorites List number tag, read from the scanner's status messages (MonitorList, Remote Command Specification v2.00). Add them with View → Customize Scanner Information… → Add Line, use them in custom text as `{Favorites List}`, or in conditional colours (for example "Favorites List is Greenville County → blue").

## v1.1.71: Customize the Scanner Information panel

- **New: View → Customize Scanner Information…** (also on the panel's right-click menu). Choose which lines the panel shows and in what order, rename their labels or hide them, and give each line its own text colour, background, size (50–300 %) and bold. The whole panel can have its own background.
- **More to choose from.** Besides System, Site, Department, Channel, Frequency, Talkgroup, Unit ID, Mode and RSSI, there are:
  - Service type, modulation and system type;
  - the system, department and channel quick keys and number tags;
  - P25 status (NAC, colour code, RAN), hold, avoid, attenuator, scanner recording, volume, squelch and signal bars;
  - reception start time, reception length and a clock;
  - **Custom text** lines that combine fields, for example `{System} › {Department}`.
- **Conditional colours:** rules such as "Service type contains Fire → that line white on red" or "Recording is On → whole panel amber". Conditions: contains, is, is not, starts with, is empty, is not empty, number ≥, number ≤. Rules are checked in order, and later ones win.
- **Presets:** save layouts by name (for example Large print, Night), load them, or go back to the default layout. **Apply** previews the layout on the panel; **Cancel** puts it back as it was.
- Saved in `~/SDS100Monitor/info_panel.json`. Without it, the panel looks exactly as before.
- Built on 1.1.69 (1.1.70 was set aside). 8 new tests.

## v1.1.69: Readable quick key names

- **Fixed:** in Scanner Tools → Quick Keys, the "In favorites list quick key" and "In system quick key" dropdowns were too narrow to read. They are now wide enough for the names and show the key as two digits ("00 — Greenville County").
- **Fixed:** long names on the quick key buttons ran off both edges ("Spartanburg County" showed as ")1 Spartanburg Count"). The buttons are wider, four to a row, and a name that still doesn't fit ends in "…". The full name is in the button's tooltip.

## v1.1.68: Quick keys with names, number tags to pick, scan profiles

- **Quick keys show names.** Scanner Tools → Quick Keys labels each key with what it switches, for example "00 Greenville County". List names come from the scanner; system and department names come from SDS-Manager. **Only keys in use** (on by default) hides the empty ones. Green = On (scanned), grey = Off.
- **Scan profiles on the scanner.** Choose a profile saved in SDS-Manager (Favorites → Keys & Tags) and press **APPLY PROFILE TO SCANNER**. The Monitor reads each set of quick keys, then changes only the keys that differ, and reads back. Systems and departments are reached through their list and system quick keys, so items without a quick key are left alone. A list's Monitor setting can't be switched remotely.
- **Go to Number Tag** has a list of everything that has number tags in SDS-Manager's configuration ("1/2/120 — PD Dispatch (Lakeside)"). Choosing one fills in the three numbers.
- These come from a file SDS-Manager 0.1.12 or later writes when its configuration is saved; the Monitor only reads it. **RELOAD NAMES** and ↻ read it again. The names match the scanner once that configuration has been exported.
- 6 new tests.

## v1.1.67: Number tags aren't quick keys

- **Go to Number Tag explains the difference.** A number tag is a number you give a favorites list, system or channel to jump straight to it; a quick key turns scanning on and off. They are separate settings: favorites list quick key 1 is not number tag 1, and lists have no number tags until you set them. The panel says so, and when the scanner refuses a number tag (ERR) the message says what to check.
- **New QUICK KEYS… button** in the panel opens Scanner Tools on the Quick Keys tab.
- 2 new tests.

## v1.1.66: Internal changes

- No visible change in this edition.


## v1.1.65: Custom Search banks 0–9, with On / Off

- **Fixed (1.1.64):** Custom Search numbered the banks 1–10, so **TURN BANK ON / OFF** pressed the wrong number key. Banks are now 0–9, as on the scanner, and each bank's key is its own number.
- **New State column** shows each bank **On** or **Off**, from the scanner's status report while it is searching (it doesn't report banks in other modes; until then the state shows as ?). The bank being searched is marked ▶. The unclear Off column is gone.
- 2 new tests.

## v1.1.64: Custom Search; a tidier Tools menu

- **New: Tools → Custom Search…** for the scanner's own search:
  - **Search banks** read from the scanner (name, range, modulation, step). **EDIT RANGE ON SCANNER…** opens the selected bank's range in Scanner Menu; **TURN BANK ON / OFF** presses its number key while searching.
  - **START CUSTOM SEARCH** and **RESUME SCAN**, and **Quick Search Hold** from a frequency you type.
  - **Hits:** every frequency the search stops on, with how often it was heard, air time, strongest signal, talkgroup and units. Double-click to listen there; right-click to avoid it (temporarily or permanently) or stop avoiding it. **EXPORT CSV…** saves the list. Hits are also kept in reception history, as before.
- **Tools menu reorganized:** Analyze, Custom Search and Antenna Test at the top; **Scanner ▸** (Scanner Screen, Scanner Menu, Scanner Tools, Command Console), **Alerts ▸** (Activity Watch, Phone Alerts, Send Calls to Rdio Scanner) and **Maps ▸** (GPS, Places and Map, Aircraft); then Ten Codes and **Macro Keypad ▸**. The other menus are unchanged.
- 8 new tests.

## v1.1.63: Calls to Rdio Scanner

- **New: Tools → Send Calls to Rdio Scanner…** sends every recorded call (PC audio capture) to an [Rdio Scanner](https://github.com/chuot/rdio-scanner) server (free, GPL v3). Rdio Scanner plays them on your phone or in any browser, with the system, talkgroup, channel and units, and lets you replay calls and choose talkgroups. With a VPN such as Tailscale it works away from home too, on a home connection with a changing address.
  - Talkgroups are sent with their TGID; conventional channels with their frequency in kHz (155.340 MHz → 155340). Each scanner system gets a number of its own, shown and editable in the window.
  - Calls that can't be sent (server off, no network) are kept, including over a restart, and sent when it's back, oldest first (up to 500). If the server refuses the API key, sending pauses until the settings are changed.
  - **TEST CONNECTION** checks that the server answers.
- 11 new tests (the form sent, talkgroup and system numbers, retries and a real upload to a local test server).

## v1.1.62: Keypad internals

- The Macro Keypad tells other windows when an action changes. No visible change in this edition.


## v1.1.61: EXIT MENU closes the Scanner Menu window

- **✕ EXIT MENU** in Tools → Scanner Menu now also closes the window, once the scanner confirms it has left the menu and gone back to scanning. ◀ BACK still keeps the window open.
- Tests: 128.

## v1.1.60: Scanner Menu shows each change

- **Fixed (1.1.59): switching a list On or Off in Select Lists to Monitor didn't show.** The scanner made the change, but the window kept showing the old On/Off values, so it looked as if nothing happened (and a second click switched the list back). The list is now redrawn with every reply from the scanner, keeping your place in it.
- After you leave Select Lists to Monitor, the SDS100 can take several seconds (about 9 in one test) to load the lists you chose; give it a moment before pressing BACK or EXIT again.
- Tests: 126.

## v1.1.59: Every Favorites List in the Scanner Menu

- **Fixed: Tools → Scanner Menu showed only part of a long menu.** The SDS100 sends a long menu, such as **Select Lists to Monitor** with many Favorites Lists, in parts (the first 18 entries, then the rest). Only the last part was shown, so lists from Full Database to NC-Polk County were missing. The parts are now joined, and all lists are shown in the scanner's order. The Command Console still shows each part as it arrives.
- Tests: 125 (a real two-part Select Lists to Monitor reply from an SDS100).

## v1.1.58: Aircraft from ADS-B (readsb)

- **New: Tools → Aircraft (ADS-B)…** reads the aircraft list that readsb (or dump1090) writes on this computer, `/run/readsb/aircraft.json`, found automatically; or tar1090's copy, `http://127.0.0.1/tar1090/data/aircraft.json`, or any address you enter. It also reads readsb's receiver position, so distances are from your antenna. It switches itself on when readsb is found.
- **Emergency squawk alerts:** a desktop and phone alert when an aircraft squawks **7700** (emergency), **7600** (radio failure) or **7500** (hijack), or reports an emergency, with its callsign, registration, type, altitude, speed and distance. Optionally only within a distance. At most one alert per aircraft and code every 30 minutes. Phone Alerts has a new category, **Aircraft**.
- **Watch list:** callsigns, registrations or hex codes (with * for a start, such as `N911*` or `RCH*`); an alert when one is seen, at most every two hours.
- **Callsigns in airband transcripts:** *Delta twelve thirty-four*, *Southwest 2 2 1 1*, *November one two three alpha bravo* or *Cessna four five alpha* are matched to the aircraft in range at the time of the call, shown under the transcript (callsign, registration, type, altitude, speed, distance) and listed under **Heard on the radio today**. About 70 airline and operator radio names are known; a callsign not seen by ADS-B is still shown. Only airband channels (108–137 and 225–400 MHz) by default.
- Saved in `~/SDS100Monitor/adsb/` (alerts and matched callsigns, one file per day).
- Tests: 118 (aircraft.json from readsb, alerts and their limits, watch lists, spoken callsigns and numbers, matching, airband detection, the window and transcripts).

## v1.1.57: Project links

- The project page, About box and update check now point to the project's repository, https://github.com/jmlynchjr/SDS-MONITOR (1.1.56 used a repository name that doesn't exist).
- The repository's first upload (the 1.0 RC Beta zip) is replaced by the source itself; it stays in the history.

## v1.1.56: Published on GitHub

- **SDS100 Monitor is now free software under the GNU GPL v3 or later**, published at https://github.com/jmlynchjr/SDS-MONITOR with its releases (.deb downloads).
- **Help → About SDS100 Monitor** and **Help → Project Page**.
- **Check for Updates** checks the project's GitHub releases by default (you can change or clear the repository in its window).
- The README is now a general introduction; the version history moved here, to CHANGELOG.md.
- The tests run on GitHub for every change (Python 3.10 and 3.12).

## v1.1.55: Startup crash in Qt's PipeWire audio

- **Fixed: the Monitor could crash as it started** (segmentation fault; the system crash report shows it inside PipeWire while Qt Multimedia lists the audio devices). Qt 6.10 added a PipeWire audio backend, and with Qt 6.10.2 and PipeWire 1.6.2 it can crash while reading a device's audio format (the same fault prints `spaVisitChoice: parse error` at every start). The Monitor now asks Qt for its PulseAudio backend, which PipeWire serves through its PulseAudio layer, so audio capture works as before.
- To try Qt's PipeWire backend again later (after a Qt update), start the Monitor with `QT_AUDIO_BACKEND=pipewire sds100-monitor`.
- New test: the backend is chosen before Qt is loaded, and a choice you make yourself is kept.

## v1.1.54: Menu icons and quieter installs

- **Fixed: no icon in the application menu after installing the 1.1.53 package.** The menu entry named the icon by theme name, which KDE only finds once its icon caches are rebuilt. It now gives the icon's full path, and the package refreshes the icon and menu caches when it is installed or removed.
- **Check for Updates no longer causes apt's "Download is performed unsandboxed as root" notice.** apt reads packages as a restricted user that can't enter your home folder; the update is now copied to a temporary folder it can read before installing.
- Try the updater with this version: put this .deb in Downloads and use Help → Check for Updates….

## v1.1.53: .deb package and updates

- **New: installs as a Debian package** (`sds100-monitor` / `sds100-monitor-personal`), see *Install on Kubuntu*. apt handles the dependencies, the menu entry and icon are system-wide, and the two editions replace each other.
- **New: Help → Check for Updates…** (see *Updates*): newer .debs in Downloads, and GitHub releases once the project is there. One click installs (with your password) and restarts.
- The cleanup script knows about the package: with it installed, all folder installs count as old.
- Tests: 98 (versions, .deb names, Downloads, GitHub releases, skipping, installing, cleanup with the package). The build also installs each .deb into a scratch folder, makes it read-only and runs the tests from there.

## v1.1.52: Build checks

- Personal-only features are now kept out of the release candidate by the build automatically, and the build checks that none is left.

## v1.1.51: Reports open in your Firefox

- **Fixed: Daily Report → OPEN IN BROWSER said it couldn't find /snap/firefox.** It used KDE's default for .html files, which on your PC still points at a snap Firefox that isn't installed. It now uses the same browser finder as the map: `$BROWSER` if set, then the apt Firefox (`/usr/lib/firefox/firefox`), then other non-snap browsers, and KDE's default only as a last resort.
- The OpenStreetMap links inside the report window, and the links in Phone Alerts settings, now open the same way.
- New tests (81): snap browsers are skipped, the apt Firefox is used, `$BROWSER` wins, and no web link in the program goes to KDE's default handler.

## v1.1.50: Daily reports and incident summaries

- **New: History → Daily Report…** One day on one page: receptions, time on air, activity by hour, busiest talkgroups, every incident with its headline, ten codes heard, most active radios, radios not heard in the previous 30 days, places mentioned (linked to OpenStreetMap) and Weather/Tone-Out alerts.
  - **SAVE PDF…** and **SAVE HTML…** save the report you are looking at; **OPEN IN BROWSER** opens it in Firefox.
  - **Save each finished day's report automatically as PDF / HTML** (tick either or both): after midnight, each finished day's report is saved to `~/SDS100Monitor/reports` (`daily_report_YYYY-MM-DD.pdf/.html`). Days missed while the Monitor was closed are caught up, up to the last 7.
  - The PDF is made by Qt itself; no extra packages are needed.
- **Incidents: headlines.** Each incident gets a one-line summary, e.g. *10-50B Motor vehicle accident — B. Personal injury — Wade Hampton at Pleasantburg — Engine 12, Medic 4 — 7 min*: what happened (the first ten code that isn't routine like 10-8 or 10-23, otherwise the start of what was said), where (the first place mentioned), who (up to 3 units) and how long. The headline is a new column, heads the incident's details and is searchable.
- **Incidents: timeline with ten codes.** The timeline has a **Ten codes** column with the codes decoded in each call (also in EXPORT INCIDENT…).
- **Incidents: places on the map.** The places mentioned in an incident's calls are listed under the timeline; **SHOW PLACES ON MAP** opens the map on them, even for an older day outside the map's time range.
- **Fixed (since v1.1.46): call signs like "Engine niner" were no longer recognised** in Unit Name Suggestions. The ten-code feature defined its own table of number words with the same name as the call-sign table and replaced it. Found while building this version; a new test now fails if any name is defined twice.
- Tests: 76 (incident summaries and the daily report from a made-up day of history files, automatic saving, call signs, duplicate names; on your PC the real-Qt test also writes a PDF report).

## v1.1.49: No more crash on close

- **Fixed: segmentation fault every time the Monitor closed** (also with audio capture off). Your faulthandler trace showed it happened after the window had closed and saved everything, while Python shut down and PyQt6 destroyed the leftover Qt objects (`sip` during `Py_Exit`, a known problem with PyQt6 on Python 3.14). The Monitor now saves settings and then exits directly, skipping that teardown. Nothing is lost: receptions, recordings, settings and the transcription engine are all finished in the window's close step first.
- **New real-Qt test:** starts the program itself, closes it after 3 seconds and fails on a crash, an error, a process left running, or settings not saved.

## v1.1.48: Fixes from the first real-Qt test run

- **Fixed: crash (segmentation fault) when closing the Monitor** while transcription was on. The last call, saved as the window closed, was queued for transcription and started a new transcription engine after the engine had been stopped; Qt then crashed destroying a process that was still running ("QProcess: Destroyed while process … is still running"). Nothing can start the engine once closing has begun, and it is stopped again at the very end. Stopping an engine installation now also waits for it to end.
- **Fixed: Analyze window error at startup** (`'AnalyzeWindow' object has no attribute 'description'`). Qt announces the first tab while it is being added, before the description line below the tabs existed. Found by the real-Qt test on your PC.
- **Tests:** the Qt stand-in now behaves more like Qt: drop-downs, tabs, tick boxes, text and number fields send the signals Qt sends (including when the first tab or item is added), and the program's own windows raise an error for a missing attribute instead of quietly accepting it. With that, the Analyze mistake is caught here too, not only on a PC with Qt. New tests for the transcription engine on close (65 tests).

## v1.1.47: Automated tests

- **New: automated test suite** (`bash run_tests.sh`, see *Testing* above): 60+ tests covering the main window and every window and dialog, push updates against a simulated scanner, battery reading, reception logging, transcripts, Weather and Tone-Out alerts, GPS, alerts and search rules, themes, ten codes, the install and cleanup scripts, and the version number. On your PC it also runs the real program on the real Qt (see above).
- **Fixed (found by the new tests): the Weather and Tone-Out window could crash when opened** (since v1.1.42). Its alert method was called `event`, which is the name of the method Qt calls for everything that happens to a window (showing, drawing, resizing), so Qt's calls went to the alert code instead.
- **Fixed: the main window also had an attribute called `event`** (the transmission being received), which hid the same Qt method. Renamed; nothing changes in use.
- **Fixed: `cleanup_old_installs.sh --delete` listed older `-personal` installs but then skipped them.** Its final safety check before deleting didn't know the `-personal` name. They are now removed like any other older version (data folders are still never touched).
- The two editions are now made from one source, so the personal build and the release candidate can't drift apart.

## v1.1.46: Ten Codes

- **Tools → Ten Codes…** looks up ten codes and signals. Codes differ by agency, so each list says where it applies:
  - **Agencies:** words matched against the system, department or channel being received (e.g. *Greenville*). A list whose agency you are hearing is used first.
  - **Area:** a centre and range, like the scanner's location control. Lists covering where you are come next, smallest area first; lists with no area apply anywhere.
  - Your location comes from the GPS, then the scanner's own location setting, then **MY LOCATION…** in the window.
- **Show:** *Best match here* (each code once, from the best list), *All lists that apply here* (compare meanings side by side; the best is bold), or one list. Search by code (`10-50` or just `50`) or by words. **Follow what's heard** switches lists when the scanner moves to another agency.
- **EDIT LISTS…:** add your own lists, set their agencies and area (**USE CURRENT LOCATION**), turn lists on or off, and import or export CSV (`Code, Meaning, Details`). Sub-codes go in Details separated by semicolons, e.g. `B. Personal injury; C. Hit and run`. Lists are kept in `~/SDS100Monitor/ten_codes.json`.
- **Transcription window:** ten codes heard in a call are decoded under the transcript, using the list for that call's department and your location (*10-50 B* → *Motor vehicle accident — B. Personal injury*). It recognises `10-50`, `10 50`, `ten fifty`, `10-50B`, `10-50 bravo` and `signal 4`; a bare `1050` is left alone because it's usually an address. Untick **Decode ten codes** to turn it off.
- Built-in list: the APCO standard (1974) ten signals.
- Ten codes change and some agencies have dropped them for plain language; check against what you hear.

## v1.1.45: New icon

- **New program icon:** a handheld scanner with a green waveform badge. It matches the SDS100 Database & Favorites Manager's icon, which has an orange database badge, so the two are easy to tell apart in the taskbar. It shows in the window title bar, the taskbar and KDE's application menu (after running `install.sh`).

## v1.1.44: Push updates fixed

- **Push updates now work.** Your Command Console test showed the SDS100 accepts `PSI,<milliseconds>` (`PSI,1000` sent a report every second, `PSI,500` two a second, and `PSI,0` stopped it). The program sent the command correctly. But its check for "are reports still arriving?" never noticed them, because it compared Qt signal objects by identity, and Qt hands out a new object every time. So after 2.5 seconds it assumed the pushes had stopped, fell back to polling, and the tooltip said *stopped arriving*. It now checks the kind of data instead.
- Tick **Push updates** again. The status bar should read **⇣ push 250 ms**.
- If you type `PSI` commands in the Command Console yourself, the program can't tell, so set Polling to match or untick Push updates first.

## v1.1.43: RF Power Plot removed

- **RF Power Plot is gone from Tools → Analyze.** Tested on the SDS100: the scanner doesn't have it (Uniden's specification marks it as removed on the SDS100). Everything else from v1.1.42 is unchanged.

## v1.1.42: Weather Alert, Tone-Out, scanner recordings, RF Power Plot, Close Call hits, push updates

Six features from Uniden's Remote Command Specification V2.00 that the program didn't use yet. There's a new **Modes** menu.

**Weather Alert (Modes → Weather and Tone-Out…, or Modes → Weather)**
- **WEATHER SCAN** listens to NOAA Weather Radio. The alert modes keep the scanner silent until the National Weather Service sends an alert:
  - **ALERT ONLY:** any alert tone or SAME alert.
  - **SAME 1–5:** alerts for the counties in that SAME group, set up on the scanner.
  - **ALL FIPS:** a SAME alert for any county.
- When an alert comes in (the scanner opens audio, or shows an alert pop-up), the Monitor shows a **desktop notification**, sends a **phone alert**, and logs it with the scanner's alert text. Repeats of the same alert are held back for 10 minutes.
- NOAA tests the alert tone every Wednesday, usually 11 am to noon local time. That's a good time to check it works.

**Tone-Out (fire and EMS paging)**
- **LOAD CHANNELS** reads your Tone-Out channels from the scanner: name, frequency, and tones A and B.
- **▶ START TONE-OUT** monitors all of them. **HOLD ON SELECTED** monitors only one. **CHANNEL SETTINGS ON SCANNER…** opens that channel's menu.
- When the scanner hears a set of tones, you get a desktop notification and a **phone alert** (*Tone-Out: Station 5 • 154.4300 MHz • Tones 1135.5 / 832.5*), and it's logged. At most one alert per channel per minute.
- Alerts are logged in `~/SDS100Monitor/mode_alerts/mode_alerts_YYYY-MM-DD.csv` and listed under **ALERTS HEARD**.
- Phone Alerts has two new categories, **Tone-Out** and **Weather alerts**. They're on by default, even if you saved your phone settings before; untick them there if you don't want them.

**Reception history now includes Tone-Out, Weather and Close Call Hits channels.** These modes use their own channel types in the status report, which earlier versions didn't recognise, so those transmissions weren't logged or recorded. They are now:
- **System:** *Tone-Out*, *Weather* or *Close Call Hits*.
- **Department:** the tones, the weather mode, or the hits list.

So PC audio capture records a tone-out page, and transcription transcribes it.

**Scanner Recordings (Modes → Scanner Recordings…)**
- Lists the recording folders on the scanner's SD card and the recordings in each, plus the scanner's internal replay recordings.
- **▶ PLAY** (or double-click) plays a recording **on the scanner**. **◀ PREVIOUS**, **NEXT ▶** and **■ STOP (RESUME SCAN)** are beside it, and the top line shows what the scanner is playing.

**RF Power Plot (Tools → Analyze… → RF Power Plot)** *(removed in v1.1.43: the SDS100 doesn't have it)*
- Signal level (0–100) on one frequency, sampled every 100, 200, 400 or 800 ms. It doesn't need a trunked site. **USE CURRENT FREQUENCY** fills in the frequency the scanner is on.
- A large live reading, a level bar, the **peak** (and when), the 10-second average, and a graph over time.
- **MARK** records the level, peak and a note, for example *pointing NE*. That's useful for **fox hunting / direction finding** with a directional antenna, or for tracking down interference.
- Saved to `~/SDS100Monitor/rf_power/rf_power_YYYY-MM-DD.csv`.
- The scanner reports a scrolling plot of 34 bars, and the Monitor works out which values are new, so the graph keeps every sample even when status reports arrive less often.
- Uniden's specification marks parts of this function as *removed in SDS100*, and it's not clear exactly which parts. If the scanner refuses it, the window says so.

**The scanner's own Close Call hits (Close Call → Close Call Hits… → ON THE SCANNER)**
- **READ FROM SCANNER** lists the hits the scanner has stored (`GLT,CCHIT`), including ones from while the PC wasn't connected. Each shows whether it's in your log and its status there.
- **HOLD** listens on a stored hit. **USE SCANNER'S NAME** names the frequency in the Monitor with the scanner's name for it. **WATCH** alerts every time it's heard.
- The specification doesn't spell out how this list is requested. If the plain request is refused, the Monitor tries again using the Close Call Hits list's location, which it learns the first time the scanner stops on a stored hit (Close Call Hits with Scan).

**Push updates (beside Polling)**
- With **Push updates** ticked, the scanner sends its status by itself at the polling interval (`PSI`) instead of being asked each time (`GSI`). That means less traffic and fewer missed short transmissions.
- The status bar shows **⇣ push 500 ms** or **⟳ poll 500 ms**.
- If pushed reports stop arriving, the Monitor asks once more (with `KAL`, keep alive), then goes back to polling and says so. If the scanner refuses `PSI`, it polls straight away. It stops the pushes when you disconnect.
- Off by default; tick it to try it.

**Testing note:** checked with simulated scanner replies built from the specification:
- Weather Alert and Tone-Out commands, alerts and logging.
- The Tone-Out, Close Call hits and recordings lists, and playback commands.
- RF Power Plot's scrolling bars.
- Push updates: pushes arriving, pushes stopping, and the scanner refusing `PSI`.

Not yet tried on the SDS100. In particular, still to be confirmed:
- what the status report shows during a real weather alert or tone-out page;
- whether the SDS100 accepts RF Power Plot and the recordings commands;
- the form of the Close Call hits request;
- the `PSI` interval units (milliseconds assumed).

The Command Console with **XML replies** ticked shows the real replies if anything looks wrong.

## v1.1.41: Battery voltage from the scanner's screen

The SDS100 (firmware 1.26.01, the newest release) answers the battery command `GCS` with ERR, and its status report has no `Battery` field. Both appear in Remote Command Specification V2.00, which also covers the SDS150 and SDS200, and look to be implemented only on other models. But the scanner's own screen shows the battery voltage (`Batt:4.21V`) on the trunked system information view, and the program can read the screen.

- The status bar first tries `GCS`. After two refusals it reads the screen (`GST`) every 30 seconds instead, or uses the Scanner Screen's own updates when that window is open. It shows **Battery 4.21 V ≈ 100%**.
- The percentage is an estimate from the voltage of a lithium-ion cell. It reads high while charging, and the scanner charges over the USB cable. Hover over it for the time of the reading.
- When the scanner's current display doesn't show `Batt:` (for example while scanning conventional channels), the last reading stays.
- The battery reads no longer show up as "SENT: GST" in the command status line.
- At about 15% (around 3.63 V) it turns red and the status bar warns once.

**Testing note:** checked with your captured `GST` reply (4.21 V), lower voltages and a screen without `Batt:`.

## v1.1.40: Themes

**View → Theme** has three groups. Changes apply straight away to every open window, and are remembered.

- **Mode:** **Dark** (the look so far), **Light**, **System (follow KDE)** and **Night (red)**.
  - **System** reads KDE's colour scheme (`~/.config/kdeglobals`) and checks it every few seconds, so switching KDE between Breeze and Breeze Dark switches the Monitor too.
  - **Night** turns everything into dim shades of red, including charts, the Scanner Screen mirror and the waterfall, to keep your night vision. Things are told apart by brightness instead of colour. Accents don't apply in Night.
- **Accent:** **Blue** (as before), **Red**, **Green**, **Amber**, **Purple**, **Teal**. This colours tabs, menu highlights, splitters, the blue buttons and the slight tint of the backgrounds. Accent buttons keep the brightness of the blue they replace, so white text stays readable.
- **Text size:** **Small**, **Normal**, **Large**, **Extra large**. This scales all text, including chart labels and the information panel.

**What stays the same in every theme**
- Status colours keep their meaning: green good, amber warning, red bad, cyan control channel. In Light they're darker shades, checked for at least 4.4:1 contrast against the darkest light panels.
- Coloured action buttons (START, STOP, AVOID…) keep their colours with white text.
- The Scanner Screen mirror keeps the scanner's own display colours (except in Night).
- The waterfall keeps its signal-strength colour scale (except in Night).

**How it works:** every colour in the program now goes through the theme. The original dark colours act as names: each has a role (background, text, status, button, accent or scanner colour), and the theme works out what that role looks like in the chosen mode and accent. New windows and features follow the theme automatically.

**Testing note:** the theme colours were checked for contrast and drawn as previews of each mode and accent. The program was built and switched through every option with stand-in Qt classes. The real windows couldn't be opened here, so look over a few windows in Light and Night on your PC. If anything is unreadable, a screenshot is the quickest way to show me.

## v1.1.39: Analyze tools and fixes from testing on the scanner

Built from your console captures of Analyze on the Palmetto 800 site (system 1D9, site 2-023). Current Activity, Activity Log, LCN Monitor and System Status all work on the SDS100. **Tools → Analyze…** now has:

**Site health over time** (System Status tab)
- While System Status runs, signal (S), decode quality (Q) and activity (A) are averaged every few seconds (**Average every**, default 10 s) and drawn as a graph, with the lowest Q in each interval.
- **Low decode below** (default 50) draws a line on the graph and counts the intervals that dropped under it, with the time of the last one.
- Saved to `~/SDS100Monitor/site_health/site_health_YYYY-MM-DD.csv` (can be turned off). Leave it running for hours to see dropouts and time-of-day patterns, or to back up the Antenna Test with a longer run.

**Channel load** (Current Activity tab, below the table)
- **Busy now:** how many voice channels have a call on them right now.
- Since the start: average busy, peak (and when), transmissions per minute and how long all voice channels were busy at once.
- Graph of average and peak busy channels per minute. Saved to `~/SDS100Monitor/channel_load/channel_load_YYYY-MM-DD.csv`, one line per minute.
- Right after Current Activity starts, the scanner lists only the channels it has seen so far. The program remembers the most channels each site has shown, so a short list doesn't count as "all busy".

**Found IDs** (new tab)
- Every talkgroup and unit seen in Current Activity and the Activity Log, including ones you don't scan, with how many transmissions, when first and last seen, who they were heard with, and notes (encrypted, patched with…, the scanner showing the type as "Unknown").
- **Status** is checked against your reception history, unit ID log and unit names: **New** (never logged by the Monitor), **Heard, no name** / **Seen before**, or **Named**. Talkgroups take their name from reception history; units from your unit names.
- **Show:** New only / Not named / All, plus talkgroups or units and a filter box. Right-click for **Name This Unit…** and the other unit actions, **Alert When Talkgroup Is Active**, **Search Everything**, Copy and Remove From List.
- Kept between sessions in `~/SDS100Monitor/analyze_found_ids.csv`. **RE-CHECK** re-reads history (done automatically when you open the tab and each new day); **CLEAR LIST…** starts over.
- Talkgroups are matched by number only, whatever the system.

**Fixes**
- **Selecting a tab doesn't change what the scanner is doing.** Before, clicking the Activity Log tab while Current Activity was running just showed an empty table. Now the running function's tab has a **●**, the other tabs say what's running, and START becomes **▶ SWITCH TO …**, which stops the current function and starts the new one.
- **Current Activity colours** now show real calls. The scanner re-sends every channel 5 times a second, so before every row was always green. Now: green = call on the air, amber = call ended in the last 10 s, blue = control channel, red = encrypted, grey = idle. New columns: **Talkgroup name** (from reception history), **On air** (how long the current call has lasted) and **Last call**. Named units show their name.
- **Activity Log:** the scanner labels the P25 synchronization (time) broadcast "Add Harris Patch ID". It made up about 70% of your log, every 0.4 s. These are now hidden and not saved; **Show sync broadcasts** brings them back. Lines the scanner sends twice are dropped, and the quotes around the data field are gone.
- **LCN Finder** on a P25 site now explains that it only works on EDACS, LTR, MotoTRBO and DMR Tier III, instead of a generic refusal.
- **Battery:** your SDS100 answers the battery command (GCS) with ERR, even on USB power. After two refusals the Monitor stops asking (no more ERR every 30 seconds) and shows "Battery: not reported". It tries again on the next connection.

**Noticed in your captures:** the scanner's clock was about 22 seconds slow compared with the PC. **Set Clock from PC** fixes that, which helps when lining the Activity Log up with recordings.

**Testing note:** the channel load, Found IDs and Activity Log changes were tested by replaying your two console captures through the new code. Site health was tested with simulated values, because the captures had no status reports. The windows themselves couldn't be opened here, so look over the new layouts on your PC.

## v1.1.38: fixes for v1.1.37

- **v1.1.37 wouldn't start** (`'Monitor' object has no attribute 'close_call'`): the Close Call menu was built before the parts it uses. They are now created first.
- **"Could not parse stylesheet of object QPushButton" messages** in the terminal are gone. Eight button styles (Discovery, Scanner Screen, Analyze, Scanner Menu, Antenna Test, Close Call, the control buttons and the waterfall panel) had a stray `}` and Qt ignored them, so those buttons now show their intended colours and rounded corners. This dates back several versions; nothing else changed.

## v1.1.37: Close Call menu

A **Close Call** menu next to Discovery:
- **Close Call Hits…** opens the Close Call window (below).
- **Mode: Off / Priority / Do Not Disturb** sets the scanner's Close Call mode. The tick shows the mode last set or read from here. **Check Current Mode** reads it from the scanner.
- **Start Close Call Only** and **Resume Scan**.
- **Close Call Bands…** and **Close Call Settings on Scanner…** open Tools → Scanner Menu straight onto those menus.

**How the mode is set:** the remote commands have no Close Call mode command, so the program opens the scanner's Close Call menu (`MNU,CC`), reads it (`MSI`) and picks the items by what they're called, never by position: first the item with "Mode" in its name, then *Off*, *Priority* or *Do Not Disturb*, and then it leaves the menu. If the menu doesn't look like that, it stops where it is and opens the Scanner Menu window there, so you can finish by hand. Your scanner's real menu wording will show whether it works on the first try.

**Close Call Only** uses `JPM,CC_MODE` and checks the status report for *Close Call Only*. If the scanner refuses JPM, it chooses *Close Call Only* from the Close Call menu instead.

**Close Call window:**
- **Scanner:** mode buttons, CHECK, CLOSE CALL ONLY, RESUME SCAN, BANDS…, CC MENU…, and what the scanner reports right now.
- **Frequencies heard:** one row per frequency, showing name, status, hits, days heard, first and last heard, best RSSI, time on air, tone/ID and notes. It covers Today, the last 7 or 30 days, or everything. It's built from reception history, so every Close Call hit logged since v1.1.14 is already there.
- **Status per frequency:** *New*, *Known* (no new-frequency alert), *Watch* (alert every time it's heard, at most every 5 minutes) or *Ignored* (no alerts, hidden unless *Show ignored* is ticked). Double-click a frequency or press NAME / NOTES… to name it ("Fireground 1"). Names and notes are saved in `~/SDS100Monitor/close_call_frequencies.json`.
- **HOLD** listens on the frequency (Quick Search Hold, the same as *Tune to frequency*). **SEARCH EVERYTHING** looks the frequency up in history, transcripts and the rest.
- **Hits:** every logged hit on the selected frequency. Right-click a hit for details, its PC recording, or to export the hits.
- **EXPORT CSV…** saves the frequency list.

**Alerts:**
- *New Close Call frequency*: a frequency Close Call has never logged before. It's optional, and you can set a minimum signal so weak, distant hits don't alert. These alerts start after 3 days with Close Call hits, so the first day doesn't alert on everything.
- Alerts use the usual Alerts settings (desktop notification, sound). For your phone, they're a new category in Phone Alerts: *New Close Call frequency / watched frequency*. If you've saved phone settings before, tick that category there; it's off until you do.
- Activity Watch no longer gives a *New talkgroup heard* alert for Close Call hits, so you don't get two alerts for the same frequency.

**Untested on the scanner:**
- The Close Call menu's real item names. The program reads them, and anything unexpected ends in the Scanner Menu window rather than a wrong choice.
- `JPM,CC_MODE` (the spec reserves its index field; `0` is sent, then a blank one).
- What the status report calls the mode during a **Close Call Priority** hit while scanning. Hits are recognised by "Close Call" in the scanner's mode (e.g. *Close Call Only*). If Priority hits don't show up in the window, a Command Console capture of `GSI` during one will show what it uses.

This was checked against simulated menu replies (expected layout, unexpected layout, refused commands, the RSV retry, timeouts) and generated history, not the real SDS100.

## v1.1.36: Antenna Test (Tools → Antenna Test…)

Compares antennas, mounts or positions on the same real signals. The scanner's readings aren't calibrated, so this is an A/B tool: the same scanner, coax and place, with only the antenna changed, run close together in time. It can't measure SWR, impedance or true gain. A NanoVNA does that, and pairs well with this.

**References tab:** the signals to measure, in order. Each has a type that sets how it is sampled:
- **P25 site (control channel):** for the Palmetto 800 Greenville simulcast. Scan or hold on the site, then **ADD CURRENT SITE**. The test runs the scanner's own *Analyze → System Status* and records **Decode Quality (Q)** and **Signal (S)**. For a simulcast, **Q is the number that matters**: an antenna that hears more of the out-of-phase towers can show more signal and decode worse. Optional **voice window:** afterwards it holds the site (HLD,SITE) and counts calls and how many were decoded. Traffic varies, so treat the call count as supporting evidence.
- **Continuous signal:** NOAA (**ADD NOAA…**, or hold on it and **ADD CURRENT FREQUENCY**). Every reading during the hold is used. It also reports the spread between strong and weak readings (fading/multipath).
- **Bursty / repeater:** for VHF DMR. Readings are only used while a signal is present (squelch open or at least one signal bar), and transmissions are counted. Defaults to 20 minutes; give it 15–30.
- **Noise floor:** an empty frequency in a band. Lower is better. Also shows how often something broke squelch there (interference).

Frequencies are tuned with Quick Search Hold, the same as *Tune to frequency*. The run skips anything the scanner doesn't confirm within 15 seconds and says so.

**Run tab:** give the run a label (*Antenna A*, *Roof mount 20 ft*), add notes, and press **START RUN**. Live readings, progress and per-reference results are shown as it goes. **SKIP** keeps what a reference has so far; **STOP** keeps everything measured. The scanner goes back to scanning at the end (optional). Every run is saved to `~/SDS100Monitor/antenna_tests` as it happens, including a stopped one or one cut off by a disconnect.

**Waterfall noise-floor snapshot (Run tab):** with the scanner in waterfall mode on a band, **CAPTURE SNAPSHOT** averages 20 frames and adds them to a session. Use the same center, span and RF gain for every antenna. Levels are the scanner's raw waterfall units, not dBm.

**Compare tab:** tick sessions to compare. Each reference gets a row per measure, with the difference from the oldest ticked session and a **Best** column. A difference only counts when it is bigger than about 2 dB (RSSI), 5 points (Q/S) or 20% (counts); otherwise it says *≈ no clear difference*. There's also a grouped bar chart per measure, and overlaid waterfall traces for snapshots of the same center and span.

**Drift check:** finish by running the first antenna again **with the same label**. The Compare tab measures how far those two runs differ, which is how much conditions moved on their own, and won't count any difference smaller than that.

**Export:** **EXPORT SUMMARY…** (one CSV row per session and reference, all measures) and **EXPORT READINGS…** (every reading).

**Untested on the scanner:**
- That GSI reports RSSI with the squelch closed (noise floor) and while Analyze is running. If it doesn't, the result says so and signal bars are still recorded.
- That `HLD,SITE` holds a site. If the scanner refuses it, calls on that site are counted while scanning instead, with a note.
- That Quick Search Hold decodes DMR. If *Decoded while signal present* is 0% while signal is present, RSSI and the transmission counts are still valid.

This was checked against a simulated scanner (three sessions, refused commands, a stop, a disconnect, snapshots), not the real SDS100.

## v1.1.35: Lower memory use

Nothing looks or works differently, apart from a short pause on the first call transcribed after an idle spell.

**Transcription engine** (measured at about 1.3 GB with the Small model):
- **Unloads when idle:** the model unloads after **5 minutes without calls** (Transcription → SETTINGS… → *Unload the model after*; *Never* keeps it loaded). The engine process then uses no memory at all. The next call loads it again, which takes a few seconds; a call that arrives while it's unloading isn't lost.
- **Hands memory back:** while loaded, it returns memory to the system after each call and uses fewer memory pools (`MALLOC_ARENA_MAX=2`), which usually keeps it noticeably smaller.
- **Shows its size:** the status line shows how much memory the engine is using (e.g. *Ready: small.en on CPU • using 1.1 GB*). The settings list rough sizes per model: Base uses about half of Small.

**The Monitor itself:** windows that read your whole history no longer keep it all in memory. Checked against 4 months of generated traffic (204,000 receptions), with identical results before and after:
- **Activity Charts:** keeps totals per day, hour and channel instead of every reception: 51 MB → 5 MB.
- **Unit Profile:** reads the unit ID log one day at a time and keeps only what the profile shows, for each profile opened: up to 169 MB → 30 MB.
- **Unit ID Log:** reads only the chosen period (Last 30 days by default) instead of all history, so changing the period now reloads it: 124 MB → 32 MB.
- **Activity Watch:** keeps two running totals per talkgroup and hour instead of a counter for every 15-minute slot; alert decisions are unchanged.
- **Closing windows frees their data:** Search Everything, Fleet Map and Incidents let go of their results when closed and reload when reopened (Search reruns the last search).
- **Memory goes back to the system:** after these big reads, and after loading history at startup, freed memory is returned to the system instead of staying reserved by Python.

**Testing note:** results were compared between v1.1.34 and v1.1.35 on the same generated history, and the engine's idle unload was checked with the real worker process and a stand-in speech engine. The real faster-whisper engine's memory with these settings hasn't been measured. The status line will show it.

## v1.1.34: GPS and places on a map

### GPS keeps the scanner's location updated (Tools → GPS…)

The SDS100 takes a GPS receiver on its mini-USB port, which the Monitor uses for the PC connection, so the two can't share it. Instead, the Monitor reads a GPS on the PC and sets the scanner's location with the remote **LCR** command as you move, so location-based scanning keeps working while the scanner is connected (for example, a laptop in a vehicle).

- **USB GPS receiver:** most pucks (u-blox, BU-353…) show up as `/dev/ttyACM0` or `/dev/ttyUSB0`. The scanner's own port is left out of the list. Speed is detected automatically (4800 to 115200 baud). If the port won't open, run `sudo usermod -aG dialout $USER`, then log out and back in.
- **Android phone:** install **GPSd Forwarder** (free, on F-Droid), enter the PC's address (shown in the dialog) and the UDP port (default 29998), and tap Start. Phone and PC must be on the same Wi-Fi. Any app that sends NMEA over UDP works.
- **iPhone or another device over TCP:** an NMEA app that runs a TCP server (for example *NMEA GPS*) shows the address and port to enter. iOS stops such apps after a while in the background, so keep it open.
- **gpsd**, if you already run it (default 127.0.0.1:2947).
- **How it updates:** the Monitor first reads the scanner's location to learn its number format and range, then sends your position once you've moved **0.5 miles** (adjustable), and at least every **10 minutes** while moving, but never more than every 30 s. The scanner's own range is kept unless you set one. Updates restart after a reconnect.
- **⌖ GPS** in the status bar: green with a fix, amber while waiting for one or after losing it, red on an error. Hover for position, speed and satellites, and when the scanner was last updated; click for the settings.

### Places from transcripts (Tools → Places and Map…)

- **What's picked out of transcripts:** addresses (*400 Main Street*, *1234 N. Elm Ave*, *200 block of Smith Lane*), intersections (*Main and 5th*, *Route 40 at Oak Ridge Road*, *corner of Potomac Street and Franklin Street*), and your **landmarks**. Call signs such as *Engine 12 and Medic 4* aren't mistaken for intersections.
- **Lookups:** addresses are looked up with OpenStreetMap's Nominatim, intersections with OpenStreetMap's Overpass (where the two streets actually meet). If no meeting point is found, the place is put on the first street and marked **approximate** (dashed on the map).
- **Area:** set your **Area** (e.g. *Hagerstown, MD*) and radius. With GPS on, places near you are preferred; otherwise near the scanner's own location.
- **Respecting the services:** lookups are cached (`~/SDS100Monitor/geocode_cache.json`) and kept to one a second, as the services ask. The map tiles come from openstreetmap.org (© OpenStreetMap contributors).
- **Landmarks:** one per line as `Name = latitude, longitude` (e.g. `North High School = 39.6512, -77.7134`). Saved places from Scanner Tools → Location count automatically. Right-click a place → **Add as Landmark…** to reuse a corrected position.
- **The window:** the places for each day (time, place heard, found as, status, channel, units, transcript). Double-click shows a place on the map. Right-click: Play Call, Open in OpenStreetMap, Copy Position, **Correct Position…**, **Not a Place** (hides it). **FIND PLACES IN THIS DAY'S TRANSCRIPTS** does older days. New transcripts are checked automatically (switchable).
- **The map** opens in your browser (Firefox from apt is preferred over a snap browser). It's served by the Monitor on this computer only, protected by a random key in the address. Markers are coloured by age (red under 1 h, orange under 6 h, yellow under 24 h, blue older). Click one for the time, channel, units and transcript, and ▶ Play to hear the call. A side list shows the newest first; click an entry to zoom to it. Choose 1 h to 7 days. Your GPS position and the scanner's location range are shown, with **follow GPS** to keep the map on you. The map refreshes every 10 s.
- **Files:** `~/SDS100Monitor/places/places_YYYY-MM-DD.csv` (Time, System, Department, Channel, Talkgroup, Unit IDs, Place, Kind, Latitude, Longitude, Found as, Status, Audio File, Transcript).
- **Needs:** transcription (v1.1.28) for places, and an internet connection for lookups and map tiles.

**Testing note:** NMEA parsing and the USB, UDP, TCP and gpsd sources were checked with real sockets and a simulated serial port, along with the LCR updates, address and intersection finding (including phrases that must not count), the lookups against stand-in Nominatim and Overpass servers, and the map page. Not yet run with a real GPS, phone, scanner or the real OpenStreetMap services. Untested: the scanner's actual LCR reply format, which the Monitor reads first (if it isn't plain decimal numbers, the GPS dialog says so and asks for the reply), and how often the scanner accepts location updates while scanning.

## v1.1.33: Search Everything and Fleet Map

**History → Search Everything… (Ctrl+F, from any Monitor window)** searches everything in one place: reception history (calls), transcripts, radios and incidents. Each kind gets its own tab, with its count.
- **How to search:** all words must match, in any field; use "quotes" for a phrase (`"main street" fire`). Talkgroup IDs, frequencies, channel names, unit IDs (`UID:3239937`), unit names and their notes all work.
- **Searching by a name finds the radio's ID too:** searching `engine 12` also finds transcripts and incidents that only recorded the radio's number, as long as you've named it in the Monitor.
- **Range:** Today, Last 7 / 30 / 90 days, or Everything (remembered). Incidents are worked out from each day's calls, so they're searched for the last 14 days of the range. Up to 2,000 results of each kind are shown (the tab shows "+" when there are more). Searches run in the background, and a new search replaces one still running.
- **Double-click:** a transcript plays it; a call plays its recording (or shows its details if there isn't one); a radio opens its unit profile; an incident opens Incidents at that incident. Right-click for more (copy, unit names, search for this channel).

**History → Fleet Map…** sketches which agency, unit type or shift each radio belongs to, from the unit ID log (last 7 / 30 / 90 days or everything).
- **Fleets:** a radio's fleet is the talkgroup it keys up on most. Each fleet shows how many radios it has, keyups, active hours (the hours holding 90% of its traffic, e.g. 07–15), other talkgroups it uses, when it was last heard, and the first word of its named radios (e.g. *Engine*).
- **ID blocks:** within a fleet, radios are grouped into blocks of nearby ID numbers (within 100, adjustable), since agencies often number radios in ranges. Different blocks with different active hours often mean shifts or units: for example, IDs 20100–20107 active 07–15 and 20500–20505 active 15–06.
- **Radios:** each shows its ID and name (the scanner's own name in [brackets] if you haven't named it), keyups, active hours and other talkgroups. Unnamed radios show the nearest named radios in their block (*near Engine 12, Engine 15*), a hint at what they are. Radios on 5 or more talkgroups, or named Dispatch/Console, are marked *console / command radio?*.
- **Talkgroup grid:** select a fleet, block or radio to see its radios against the talkgroups they use, shaded by keyups.
- **Actions:** double-click a radio for its profile; right-click to name it or search for it; copy a block's radio IDs. Filter box, **Unnamed radios only**, and EXPORT… to CSV.

**Better dispatch detection in Incidents:** a radio used to count as dispatch if it was heard near 6 or more other radios. On a busy day a busy engine company can do that too, which dropped it out of its own incidents. Now a radio also has to be on at least 15% of the calls on a busy talkgroup (30 or more calls a day), which a dispatcher is (roughly half of dispatch traffic) and a field unit isn't. Radios named Dispatch/Console still always count.

**Testing note:** checked against 41 days of generated traffic (three agencies, numbered radio blocks, day and night shifts, a dispatch console, transcribed calls) and all the earlier tests; not yet run on your real history or on Kubuntu's Qt. Untested: the two windows themselves and search speed on months of real history.

## v1.1.32: Phone alerts and an Activity Watch ignore list

**Activity Watch ignore list:** busy channels like dispatch no longer set off unusual-activity alerts.
- Right-click a talkgroup in Activity Watch → **Ignore …**, or use **IGNORE LIST…** and type a talkgroup ID (`TGID:44002` or `44002`), a channel name, or a word in the name: **Dispatch** ignores every channel with Dispatch in its name, including ones heard for the first time later. While typing, the list shows which recently heard channels match.
- Ignored talkgroups give no unusual-activity or new-talkgroup alerts; they stay in the table, greyed, as *ignored*. Right-click → **Alert for … Again** removes whichever entry covers it (for a word entry such as Dispatch, that's every channel it covers).
- New and returning radios heard on an ignored talkgroup still alert, since a new radio on dispatch can be interesting; tick **No radio alerts from ignored talkgroups either** to stop those too.

**Phone alerts** (Tools → Phone Alerts…, or PHONE ALERTS… in Activity Watch and in Alerts) send alerts to your phone as push notifications.
- Ordinary text messages aren't an option any more: AT&T (June 2025) and T-Mobile have shut down their email-to-text gateways, Verizon is phasing out vtext.com, and sending real SMS now needs a registered business account. Push notifications arrive on the lock screen the same way.
- **ntfy** (recommended, free, no account): install the ntfy app (Android or iPhone), tap +, and subscribe to the topic shown, which is a random name such as `sds100-3f9a1c7e2b`. Keep it random: anyone who knows a topic name can read it. Priority Normal, High (default) or Urgent (on Android, Urgent can break through Do Not Disturb). A self-hosted ntfy server with an access token works too.
- **Pushover** (application token + user key), **Telegram** (bot token from @BotFather; send your bot /start, then FIND CHAT ID fills in the chat ID), or **Email** (any SMTP server; for Gmail use smtp.gmail.com, port 587, STARTTLS and an app password).
- **Choose what goes to the phone:** unusual activity, new talkgroup and keyword alerts are on by default; new radios, returning radios and other alert rules can be added. **No more than 20 a hour** (adjustable) and optional **quiet hours** (e.g. 22:00 to 07:00). Alerts still show on the PC during quiet hours and over the limit.
- **SEND TEST MESSAGE** tries the settings before you save them and shows the service's reply if it fails. Failed alerts are reported in the status bar.
- Settings, including tokens and passwords, are stored in the Monitor's settings file in your home folder (`~/.config/SDS100Monitor/`).

**Testing note:** the requests to ntfy, Pushover and Telegram, and email delivery, were checked against local stand-in servers, along with the ignore list, quiet hours and the hourly limit; not yet sent to a real phone or run on Kubuntu's Qt. SEND TEST MESSAGE is the quickest check.

## v1.1.31: Incidents, unit name suggestions and Activity Watch

Built on v1.1.29 (transcription stays in its own window; the v1.1.30 panel was set aside). All three features work from files the Monitor already keeps: reception history, the unit ID log and transcripts. Reception history has no unit column, so each call's radios are matched from the unit ID log by system, channel and time.

**History → Incidents…** joins calls into incidents and shows each one as a timeline.
- Two calls belong together when the same radio is in both, up to **10 min** apart (adjustable), or when they follow each other on a talkgroup within 30 s and a field unit is in one of them (dispatch, then a unit answering). An incident needs **3 calls** (adjustable).
- Dispatch consoles talk with nearly every radio, so they would join everything. A radio heard with 6 or more different radios (today plus the day before) is treated as dispatch, and so is any radio you've named with *Dispatch*, *Console*, *Comm*, *Control*, *911*, *ECC* or *Base*. The window lists which radios it treated as dispatch.
- The list shows start, length, calls, units, talkgroups, notes (*units moved to Fireground 2*, *more than one agency*) and what was said (the first transcribed call, usually the dispatch). Select an incident for its timeline: time, +minutes, talkgroup, units (with your names), length and transcript. Double-click to play a call; right-click for unit names and profiles. Search covers words said, talkgroups and units. EXPORT INCIDENT… saves it as text or CSV. Today's incidents refresh every minute.
- Calls with no unit ID (analog, or ended before the ID arrived) only join when they answer a unit within 30 s, so incidents work best on P25/DMR systems.

**History → Unit Name Suggestions…** learns radio names from transcripts.
- When a radio is the only one on a transcribed call and the speaker starts with a call sign (*Engine 12 on scene*, *Dispatch, Medic 4 en route*, *Engine one two available*), that's a vote for the radio's name. A suggestion needs **2 votes** and **60%** of the radio's call-sign calls; **High** confidence is 4 or more votes and 80% or more.
- A radio that gives several different call signs is marked *probably a dispatcher or a shared radio* and gets no suggestion.
- ACCEPT AS GUESS / ACCEPT AS CONFIRMED names the radio (notes say how many calls it came from); NOT THIS NAME stops that suggestion for good; UNIT PROFILE… opens the radio's profile. The lower list shows the calls behind a suggestion; double-click to listen.
- New suggestions appear in the status bar as calls are transcribed. **Name unnamed radios automatically** (off by default) names High-confidence radios as Guess. Names you've given are never replaced.
- CALL-SIGN WORDS… sets the words that start a call sign (Engine, Medic, Car, Adam, Deputy Chief…). A number must follow, as digits or words.

**Tools → Activity Watch…** learns each talkgroup's normal traffic and alerts when something's different.
- **Unusual activity:** each talkgroup's or channel's calls in the last **15 min** (10/15/30) are compared with its normal for that hour of the day, learned from the last **28 days** (14/28/56/90). Hours when the Monitor wasn't running don't count as quiet. Sensitivity Low/Medium/High alerts at 4×/3×/2× normal (and well above the usual variation), with at least **6 calls**. One alert per talkgroup per 30 min.
- **First heard:** a talkgroup or channel, or a radio, heard for the first time in your history; **back after a quiet spell:** a radio not heard for **30 days** (adjustable). New radios can arrive in bursts (mutual aid, a new fleet), so they give at most one notification a minute; the rest go to the log.
- The window lists everything heard in the last few minutes, most unusual first (calls now, normal for now, state: UNUSUAL / busy / normal / learning), plus a log of activity alerts.
- Alerts start once there are **7 days of history**. Notifications use the Alerts settings (desktop notification, sound) and appear in Alerts → Recent alerts. Normal levels are re-learned each day.

**Testing note:** checked against 20 days of generated traffic (dispatch consoles, field units, a structure-fire incident moving to a fireground talkgroup, transcribed calls) and all the earlier tests; not yet run on your real history or on Kubuntu's Qt. Untested: the windows themselves, and how the thresholds feel with your traffic. The settings above are the knobs to adjust.

## v1.1.29: Transcription fix

- **Fixed:** every call failed with "Couldn't transcribe … unexpected keyword argument 'metadata_errors'". The current faster-whisper release (1.2.1) passes an option to its audio library, PyAV, that PyAV 19 removed, so a fresh install broke on every file. The transcription worker now decodes recordings itself with ffmpeg (already installed for PC audio capture) and gives Whisper the audio directly, so PyAV is no longer used. **No reinstall needed:** install v1.1.29 and press TRANSCRIBE THIS DAY to redo the calls that failed.
- INSTALL ENGINE now also keeps PyAV below version 19, so new installs stay consistent.

## v1.1.28: Transcription

**View → Transcription…** shows what was said on each recorded call, newest at the top, as calls come in.

- **Works on PC AUDIO CAPTURE recordings.** Every new MP3 is transcribed automatically (switch this off with **Transcribe new calls**). **TRANSCRIBE THIS DAY** does a day's older recordings; new calls go ahead of them.
- **Runs on this computer, offline.** It uses Whisper (the faster-whisper engine). No audio leaves the PC and there's no account or cost.
- **One-time setup:** in the Transcription window, SETTINGS… → **INSTALL ENGINE**. This downloads faster-whisper (about 300 MB) into `~/SDS100Monitor/transcribe-engine`, a separate Python environment, so nothing else on the system changes. It needs `sudo apt install python3-venv`. The chosen model downloads the first time it's used (the status line shows progress). Tick **Include NVIDIA GPU support** before installing if you have an NVIDIA card (about 3 GB more). If the GPU won't run, the engine switches to the CPU by itself.
- **Models:** Small (English) is the default and a good balance on a CPU. Base or Tiny are faster on an older PC; Medium is more accurate but slow without a GPU. Large v3 and Distil large v3 are meant for an NVIDIA GPU. Change the model, language and beam size in SETTINGS…; the engine restarts with the new settings.
- **Vocabulary:** list the names and words your agencies use (unit names, stations, streets, codes like 10-4) and Whisper will expect them. The call's channel, department and system names, and your unit names from v1.1.26, are added automatically. This makes the biggest difference to accuracy.
- **The window:** time, channel, talkgroup, units (with your names), length and transcript. Search covers the words said as well as channel, talkgroup and unit. **Only calls with speech** hides recordings where nothing was understood. Double-click or ▶ PLAY to listen. Select a call to read it in large type below the list; fix mistakes there and press **SAVE CORRECTION** (the model column then says "(corrected)"). **TRANSCRIBE AGAIN** redoes one call, e.g. after changing the model or vocabulary. **EXPORT…** saves the current view as CSV, or as plain text with one line per call.
- **Keyword alerts:** Alerts has a new **Transcript** field, e.g. Transcript contains `structure fire`, which gives a notification like *Heard "structure fire" on Fire Dispatch* with what was said. Add one from KEYWORD ALERTS…, or right-click a call → Alert When Transcript Contains… (text you've selected in the transcript is filled in).
- **Files:** `~/SDS100Monitor/audio/YYYY-MM-DD/transcripts_YYYY-MM-DD.csv`, beside the day's MP3s and recordings index (Start, System, Department, Channel, Talkgroup, Unit IDs, Audio Length, Audio File, Transcript, Model, Transcribed). The MP3s and the recordings index aren't changed.
- Whisper sometimes "hears" words in noise; transcripts that are only a known phantom phrase ("Thank you.") and segments Whisper itself marks as probably not speech are dropped. Digital (P25/DMR) voice and weak signals transcribe less well than clear analog audio.

**Testing note:** the worker and the Monitor's queue, saving and keyword alerts were checked with a stand-in for the speech engine; not yet run with the real faster-whisper or on Kubuntu's Qt. Untested: installing the engine, model download progress, GPU use, and transcription accuracy on real scanner audio.

## v1.1.27: Macro keypad

Control the scanner from a cheap USB macro keypad: the "MINI KeyBoard" pads with 1–16 keys and 0–3 knobs that show up as `1189:8890` in `lsusb`. **Tools → Macro Keypad…** sets it up.

- **Works in the background.** The Monitor reads the keypad directly (`/dev/input`), so its keys work while another window is in front. With **Keypad keys go only to the Monitor** (on by default), the keypad stops typing into other programs while the Monitor is running. It goes back to normal when the Monitor closes.
- **One-time setup:** `sudo bash install_keypad_rule.sh` (in the installed folder), then unplug and replug the keypad. This lets your user read and program the keypad without sudo. Without it, the keypad works only while a Monitor window is the active window. The window's SETUP HELP button shows the same steps.
- **PROGRAM KEYPAD…** gives every key and knob action its own code, so each one can do something different: Key 1–12 → F13–F24, Key 13–16 → Ctrl+F13–F16, knob turns and presses → Shift+F13–F21. It uses the keypad's own configuration protocol (the same one as the Windows MINIKeyBoard tool), reads the number of keys and knobs from the pad, and asks before writing. This replaces what the keys did before, such as settings made with minikeyboard.
- **LEARN:** if your keypad is already programmed the way you like (for example with media keys on the knob), click LEARN on a row and press the key. Whatever the key sends is recorded. Two rows can't share the same key.
- **Actions:** scanner control (resume scan, channel/system/department hold, previous/next, temporary avoid and remove avoid, each with or without the confirmation question, weather scan); audio (volume ±, mute, squelch ±, recording on the scanner, PC audio capture on/off); any scanner key, including the knob ◀ / push / ▶; FUNC combinations (attenuator, IF Exchange, display, priority, search keys, and FUNC + hold 4/9/REPLAY); waterfall controls; and opening the waterfall, Scanner Screen or Analyze, bringing the Monitor to the front, or connecting/disconnecting.
- **Defaults:** Key 1 resume scan, 2 channel hold, 3 temporary avoid (asks first), 4 system hold, 5 department hold, 6/7 previous/next, 8 recording, 9 REPLAY, 10 FUNC, 11 MENU, 12 E/YES. Knob 1 is volume (press mutes), knob 2 is squelch, and knob 3 is the scanner's knob. Change any of them in the window; DEFAULT ACTIONS puts them back.
- Press a key on the keypad and the window highlights its row, with what it sent and what it did. The status bar shows every keypad action, unassigned keys, and presses that were ignored because the scanner isn't connected or a dialog is open.
- Settings are remembered (`keypad/…` in the Monitor's settings).

**Testing note:** checked with a simulated keypad (fake device nodes and input events) and the byte-for-byte protocol from the vendor's tool; not yet tried with the real keypad or on Kubuntu's Qt. Untested on hardware: programming the pad, grabbing it, and the fallback that catches keypad codes in the Monitor's own window when `/dev/input` can't be read.

## v1.1.26: Unit names and unit profiles

The SDS100 reports a P25 unit's number (UID) but not the name some radios send over the air (talker alias), and no GPS location. So unit names are now kept by the Monitor itself, with tools to help work out which ID is which.

- **Name This Unit…** Right-click a unit and choose Name This Unit… to give it a name, a status (**Confirmed** or **Guess**) and notes. You can do this from Scanner Information, the Unit ID Log, reception history (a submenu for each unit logged during that reception), Audio Recordings, a unit profile and Analyze → Current Activity. Names are saved in `~/SDS100Monitor/unit_names.csv`, which you can also edit in a spreadsheet.
- **Names show everywhere:** Scanner Information, the Unit ID Log, alerts, the Unit IDs in MP3 tags and the recordings index, and Discovery hits, e.g. `Engine 12 (UID:3239937)`. Guesses carry a ?, e.g. `Medic 4? (UID:3239940)`. A name given in the Monitor wins over a name programmed in the scanner. The unit ID log CSV still records the scanner's own name, so its format is unchanged.
- **Unit profile** (double-click a unit in the Unit ID Log, or History → Unit Profile… and type an ID):
  - **Recordings:** every saved recording that includes the unit, newest first. Double-click or PLAY NEWEST. Units often say who they are on the air, so this is usually the fastest way to identify one. A recording can also include other units that keyed up during the same transmission.
  - **Talkgroups:** where the unit talks, how often and when it was last heard.
  - **Activity:** transmissions by hour of day and by day of week.
  - **Talks With:** other units heard on the same talkgroup or channel within 60 s. A dispatch console talks with almost everyone.
  - **Nearby IDs:** units numbered within 100 of this one, heard or named. Agencies often number their radios in blocks.
  - Name, status and notes can be edited at the top. ALERT WHEN HEARD adds an alert rule for the unit.
- **Unit ID Log:** new Name, Status and Recordings columns, and a filter for All units, Unnamed only, Guesses only or Confirmed only. IMPORT NAMES… reads a CSV with unit ID and name columns (headings such as Unit ID / UID / Radio ID and Name / Alias; without headings, the ID is the first column and the name the second). If an imported unit already has a different name, it asks before replacing it. EXPORT NAMES… and OPEN NAMES FILE are next to it.
- **Unit alerts** with "is exactly" now match on the unit number, so an alert keeps working after the unit is named.

## v1.1.25: Analyze, scanner menu, command console and more status indicators

A new **Tools** menu: Analyze…, Scanner Menu…, Command Console…, plus Scanner Screen… and Scanner Tools…. Each opens in its own window; sizes and positions are remembered.

**Tools → Analyze…** (`AST` / `APR`, Remote Command Specification V2.00)
- **Site:** uses the site the scanner is on (shown with system name and site index), or type a site index. Scan or hold on the trunked system first; the spec says Analyze needs scan mode so the database is loaded.
- **System Status:** signal, decode quality and activity bars (0–100), with system and site names, system/sub/site IDs, WACN, NAC, colour code, RAN, area, attenuator, number of frequencies and decode type.
- **Current Activity:** every channel of the site, updated 5 times a second: LCN, frequency, type (control channel, talkgroup, patch, I-call, encrypted…), talkgroup, unit ID, analog/digital/encrypted, system and site ID. The control channel is blue, new activity green, encrypted red, rows not updated for 5 s grey. Right-click a row to copy it or add an alert for its talkgroup.
- **Activity Log:** decoded control-channel messages with the scanner's time stamp, message and details. Saved to `~/SDS100Monitor/activity_log/activity_log_YYYY-MM-DD.csv` (with PC time, system and site; can be turned off), with a filter box and OPEN FOLDER. Needs a valid scanner clock.
- **LCN Monitor:** each LCN, its frequency and whether it is receiving.
- **LCN Finder:** a 30-cell grid showing each LCN as unknown, level 1–4, found or disabled, with the frequency being checked and the overall condition. Save the results on the scanner when it finishes.
- **START**, **PAUSE / RESUME** (`APR`) and **STOP**. The spec has no stop command, so STOP returns the scanner to scanning (`JPM,SCN_MODE`).

**Tools → Scanner Menu…** (`MNU` / `MSI` / `MSV` / `MSB`)
- **Open a menu:** main menu, Settings, Select lists to monitor, Close Call, Close Call bands, Search options, Weather, Broadcast screen; the current system's, department's, site's or channel's options (index filled in from the scanner); a custom search range or Tone-Out channel by number.
- The window shows the menu title, its items with the current choice ticked, and the current setting. **SELECT** (or double-click) chooses an item; menus that ask for text or a position get an entry box with the allowed length. **BACK** goes up a level, **EXIT MENU** leaves the menus, **REFRESH** re-reads.
- **Follow the scanner** re-reads the menu every second, so the window keeps up when keys are pressed on the scanner or in the Scanner Screen window.
- **SHOW XML** shows the scanner's last menu reply. The spec lists the menu reply's parts without showing how they fit together, so this is there to check against.
- The spec doesn't say what the first ("reserved") field of MSV/MSB should be. The program sends it blank, tries `0` if the scanner refuses, and remembers which worked.

**Tools → Command Console…**
- Type any remote command and press Enter; ↑ / ↓ recall earlier commands (the last 100 are remembered). A drop-down offers read-only commands (MDL, VER, GSI, GST, GCS, DTM, LCR, VOL, SQL, SVC, FQK, MSI, GLT…).
- The log shows → sent, ← replies (refusals in red) and ⋯ XML, with timestamps. Options: show the program's own commands, XML replies, and background status polls (off by default; they arrive several times a second). COPY, SAVE… and CLEAR.
- Commands that change things (POF power off, KEY, AVD, MSV, DTM/LCR/SVC with values, URC) ask once per session before sending. `AST,RAW_DATA_OUTPUT` is refused, because it streams binary data that would flood the connection.
- GLT lists requested from the console come back to the console, without disturbing Scanner Tools or Discovery.

**Status bar indicators: more of them, and clickable**
- Added: signal bars (0–4, as on the scanner's display), squelch open / closed, VOL and SQL levels, scan direction ▲ / ▼, backlight level, and the attenuator shown dimmed as "att" when off. Existing: ATT / G-ATT, KEY LOCK, FUNC, decode type, IFX, ALERT.
- Click an indicator for related actions: signal or decode type → Analyze System Status / Current Activity; ATT → toggle attenuator (FUNC + 4) or global attenuator (FUNC + hold 4); ▲ / ▼ → scan up or down; squelch / VOL → the volume and squelch controls; IFX → toggle IF Exchange (FUNC + 7); ALERT → Alerts or the Scanner Screen; backlight → backlight key or dimmer (FUNC + 5); FUNC → cancel FUNC.
- The status report has no GPS fields, so there's no GPS indicator.

**Testing note:** checked with simulated replies built from the spec's examples. Untested on the SDS100: everything in Analyze (in particular how System Status values arrive; the program reads them from the status report, where the spec defines them), the layout of the menu reply and the MSV/MSB reserved field, and whether Analyze stops cleanly with JPM. The console and SHOW XML are the quickest way to see the real replies if anything looks wrong.

## v1.1.24: Screen mirror, automatic reconnect, number tags and status indicators

**View → Scanner Screen…** opens a live copy of the scanner's display in its own window (size and position remembered; reopens at startup if it was open when you quit).
- Read from the scanner with `GST` (Remote Command Specification V2.00): every text line, large and small lines, highlighted (reverse) and underlined characters, and the scanner's colour mode (colour, black or white background).
- The alert LED is shown as a coloured dot under the screen. The status line says when the scanner is in a menu or direct entry, or in waterfall mode.
- Keys under the screen: SOFT 1–3, MENU, knob ◀ / PUSH / ▶, FUNC, ./NO, E/YES, AVOID and REPLAY, so you can work through the scanner's menus from the PC while watching the result.
- Update rate 4, 2 or 1 per second (default 2), and a Pause box. The screen is only requested while the window is open and not paused.
- Right-click the screen to copy its text or save it as a PNG image.
- If the scanner refuses `GST`, the window switches to `STS`, which gives the same display without the LED.

**Automatic connection** (checkboxes beside CONNECT, remembered):
- **Connect at startup** connects when the program opens.
- **Reconnect automatically** (on by default): if the cable is unplugged, the scanner is turned off or restarted, or it stops answering for 15 seconds, the program keeps trying to reconnect, waiting 5 s, then 10 s, up to 30 s between attempts. It finds the scanner again even if its port name changes (e.g. `/dev/ttyACM0` → `/dev/ttyACM1`). While waiting, the button reads **STOP RECONNECTING**.
- Pressing DISCONNECT never triggers a reconnect. A manual CONNECT that fails still shows the error dialog; automatic attempts report errors in the status bar instead, so dialogs don't pile up.
- With reconnect off, a scanner that stops answering gives a status-bar warning.

**SCANNER CONTROL → GO TO NUMBER TAG:** enter the favorites list, system and channel number tags and press GO (`JNT`), like entering a number tag on the scanner. Leave a tag as — to send it blank (the spec doesn't say whether blanks are allowed; if the scanner refuses, enter all three). The last tags are remembered.

**Status bar indicators** (from the scanner's status report): **ATT** / **G-ATT** (attenuator / global attenuator), **🔒 KEY LOCK**, **FUNC**, the digital mode being decoded (**P25**, **DMR**, **NXDN**…), **IFX** when IF Exchange is on for the current channel, and **● ALERT** in the alert LED's colour. Hover for a description. Nothing is shown when they're off.

**Testing note:** checked with simulated replies only. Untested on the SDS100: the exact `GST` reply (the spec gives no GST example; STS has one), whether `JNT` accepts blank tags, and USB port detection after a replug (it looks for Uniden's USB vendor ID, or "Uniden"/"SDS1" in the device name).

## v1.1.23: Discovery menu and Discovery controls

A new **Discovery** menu, next to History and View:

- **Discovery Control…** opens the Discovery window (its own resizable window; size and divider are remembered).
- **Load Sessions** opens the window and reads the session lists from the scanner.
- **Start Last Session: …** restarts the session you last started from this program.
- **Exit Discovery (Resume Scan)** sends the documented `JPM,SCN_MODE` resume-scan command.

**Discovery window** (commands from Remote Command Specification V2.00):

- **Sessions:** LOAD SESSIONS reads the Conventional (`GLT,CNV_DISCOV`) and Trunk (`GLT,TRN_DISCOV`) session lists, with their settings (limits, modulation, step, delay, logging, compare to database, record duration, time-out, auto store; system and site for trunk sessions). Double-click a session, or select it and press START SELECTED SESSION, to start it (`JPM,CDIS_MODE,<name>` / `JPM,TDIS_MODE,<name>`). **START BY NAME** starts a session by typing its name, in case listing doesn't work on your firmware.
- Sessions are created and changed on the scanner (MENU → Discovery). The remote commands can list and start sessions but not edit them.
- The program confirms from the scanner's status report that Discovery really started. If the scanner refuses (NG), the window lists the likely causes. The spec says the scanner won't enter Discovery while its clock is only temporarily set; SCANNER CONTROL → SET CLOCK FROM PC fixes that.
- **Current Discovery:** type, frequency range, modulation, step, frequency, system, site, talkgroup, unit ID, the scanner's hit count and past time, and signal, from the `ConventionalDiscovery` / `TrunkingDiscovery` status elements.
- **Avoid:** TEMPORARY AVOID and PERMANENT AVOID act on the most recent hit, which the button names (e.g. `TEMPORARY AVOID: 154.4300 MHz`); REMOVE AVOID undoes the last one. They send `AVD,CNV_DISCOV,<frequency>,,n` (frequency in 100 Hz units, as in the spec's AFREQ example) or `AVD,TRN_DISCOV,<TGID>,,n`. The spec doesn't allow hold, next or previous in Discovery, so those aren't offered.
- **Hits heard:** every hit since the program started: last heard, frequency, talkgroup, name, system, site, times heard, air time, the scanner's hit count and unit IDs. Filter box, EXPORT CSV…, CLEAR LIST. Right-click a hit to avoid it, hold on its frequency (conventional; this leaves Discovery), add an alert, or copy it.

**Reception history:** Discovery hits were previously not logged, because they carry no channel element. They are now logged like search hits: department **Discovery**; for conventional hits, system "Conventional Discovery" and the frequency as the channel; for trunk hits, the system name and the talkgroup name (or ID). PC audio capture, alerts and the unit ID log work for Discovery hits too. The CSV format is unchanged.

**Also fixed:** GLT list replies are now matched to whichever window asked (Scanner Tools or Discovery), and a long list's follow-up request no longer jumps ahead of replies already on the way.

**Testing note:** written from the remote command spec and checked with simulated scanner replies; not yet tried on the SDS100. Untested on hardware: the XML of the session lists (the spec gives only the field names), the exact status attributes during Discovery, and the AVD Discovery commands. If something shows up wrong, `gsi_capture.py` (option `r`) can save the scanner's reply to `GLT,CNV_DISCOV`, `GLT,TRN_DISCOV` or `GSI` during Discovery.

## v1.1.22: PC audio capture — one MP3 per transmission

Records the scanner's audio through your PC's sound input and saves each transmission as its own MP3, tagged with the reception details. Audio between transmissions is never saved.

**Setup**
- Connect the SDS100's headphone jack to the PC's line-in or a USB sound card (the SDS100's USB port carries only the serial connection, not audio).
- Install `python3-pyqt6.qtmultimedia` and `ffmpeg` if you don't have them. If either is missing, the panel says which one.
- In **SCANNER CONTROL → PC AUDIO CAPTURE**, choose the input and tick **Record each transmission**. The level meter works without a scanner connection, so you can set the scanner volume first; aim for about −12 to −3 dBFS during speech. Recording follows the scanner's volume knob, so leave it at a fixed setting.

**How transmissions are cut**
- A recording starts and ends with the same receptions that go into Reception History (one per channel or talkgroup change).
- The scanner is polled, so a transmission is noticed up to one polling interval late. **Pre-roll** (default 1.5 s) keeps the audio from just before it was noticed, so the first words aren't cut off. **Post-roll** (default 1.0 s) keeps recording briefly after it ends. When one transmission follows another directly, the first file ends where the next begins, so no audio appears in both.
- Not saved: receptions shorter than the **minimum length** (default 1 s), and recordings whose loudest moment is below the **silence level** (default −50 dBFS; e.g. encrypted calls or a cable unplugged). The panel shows why a reception was skipped.
- Settings (SETTINGS… button): pre-roll, post-roll, minimum length, MP3 bitrate (default 48k), mono, silence level.
- A transmission in progress when you close the program is saved before it exits.

**Files**
- MP3s are saved in `~/SDS100Monitor/audio/YYYY-MM-DD/`, named by start time and channel, e.g. `225412_Sheriff East Dispatch.mp3`.
- **ID3 tags:** title = time + channel, artist = system, album = department, date, genre "Scanner", and a comment with frequency, talkgroup, site, unit IDs, mode and RSSI. The same fields are also stored individually (START, END, DURATION, SYSTEM, DEPARTMENT, CHANNEL, FREQUENCY, TALKGROUP, SITE, UNIT_IDS, MODE, RSSI) as user-defined TXXX tags.
- **CSV index:** `recordings_YYYY-MM-DD.csv` in the same folder, one row per recording: Start, End, Duration (s), System, Department, Channel, Frequency, Talkgroup, Site, Unit IDs, Mode, RSSI (dBm), Audio Length (s), Audio File. Start, End and Duration match the reception history row; Audio Length includes pre- and post-roll. Unit IDs lists every unit heard during the transmission.
- The reception history CSV format is unchanged.

**Playing recordings**
- **History → Audio Recordings…** (or RECORDINGS… in the panel): choose a day, search, double-click to play in your default audio player. New recordings appear while the window is open.
- Right-click a reception in Reception History → **Play Recording**.
- While a transmission is being recorded, the status bar shows a green ● PC AUDIO (separate from the red ● REC for the scanner's own SD-card recording).

**Testing note:** the cutting, pre/post-roll, silence check, MP3 encoding, tags and CSV were tested with generated audio. Live capture from a sound card through Qt Multimedia hasn't yet been tested on Kubuntu with the scanner.

## v1.1.21: Quick Keys fix

- **Fixed: the Quick Keys tab rejected the scanner's replies as "unexpected".** Replies were cut off at 160 characters before reaching the program's features, but a quick-key reply holds 100 values (about 200 characters). Replies are now passed on whole; only the text shown in the status line is shortened. Confirmed with an `FQK` reply captured from the SDS100.

## v1.1.20: Scanner Tools, alerts, charts and unit ID log

**View → Scanner Tools…** opens a window with five tabs (commands from Remote Command Specification V2.00):

- **Lists:** LOAD FAVORITES LISTS, then expand favorites lists → systems → departments / sites → channels or talkgroups. Each level is read from the scanner when you expand it (`GLT`). Right-click any system, department, site, channel or talkgroup to **hold** on it, **temporarily avoid**, **permanently avoid** (asks first), or **remove an avoid** — not just the one currently on screen. The avoid column shows each item's current state; the list refreshes after a change.
- **Quick Keys:** favorites list, system and department quick keys as 10 × 10 grids (green = enabled, grey = disabled, blank = not assigned). Click a key to turn it on or off (`FQK` / `SQK` / `DQK`). Choose which favorites list and system the lower grids show. Favorites list names appear in tooltips once the Lists tab has loaded them.
- **Service Types:** the 30 preset and 10 custom service types as checkboxes (`SVC`). READ, change, then APPLY; ALL ON / ALL OFF.
- **Location:** read and set the scanner's latitude, longitude and range (`LCR`). The spec doesn't define the number format, so the scanner must be read first; changes are sent in the same format and read back to confirm. **Saved places** store locations by name; double-click one to send it to the scanner.
- **Alerts:** rules such as "Channel is Sheriff East Dispatch", "Talkgroup is TGID:44002", "Unit ID contains 3235996" or "Any field contains Fire". A matching reception raises a desktop notification and a sound, at most once per reception and no more often than the repeat interval you choose (default 60 s). Rules can be switched off without deleting them; the last 50 alerts are listed. Quick way to add one: right-click a reception in history → Alert When This Channel / Talkgroup Is Active, or right-click a channel in the Lists tab.

**History → Activity Charts…:** receptions by hour of day, per day (per month for long periods) and the top 15 channels/talkgroups, for the last 7, 30, 90 or 365 days or all history. Filter by system; measure by number of receptions or air time. Hover a bar for its value.

**History → Unit ID Log…:** every radio unit heard is now logged to `~/SDS100Monitor/unit_ids/unit_ids_YYYY-MM-DD.csv` (time, unit ID and name, system, site, department, channel, talkgroup, frequency) — one row each time a different unit transmits. The viewer has a **Units** summary (times heard, first/last heard, main talkgroups) and **All entries**, with a period filter and search. Double-click a unit to see all its transmissions. The reception history CSV format is unchanged.

**Notes:** Only the favorites-list XML is shown as an example in the spec, so lists below that level are read generically, and long lists sent in parts are followed automatically. If anything shows up wrong, the updated `gsi_capture.py` (option `r`) saves the scanner's exact reply to read-only commands such as `GLT,SYS,0`, `FQK` or `LCR`.

## v1.1.19: Audio, battery, recording, clock and tuning

New sections in the **SCANNER CONTROL** panel (which now scrolls), using commands from Remote Command Specification V2.00:

- **Audio:** Volume and Squelch sliders (0–15 on the SDS100). They follow the scanner, so turning its knobs moves the sliders; while you drag a slider, the scanner's reports don't move it back. A change is sent once the slider stops moving (`VOL,n` / `SQL,n`).
- **Battery:** the status bar shows charge level and state (charging, fully charged, no external power…), checked every 30 seconds with `GCS`. Hover for voltage, current and battery temperature. It turns red at 15% or below when not charging, or if the scanner reports a temperature or power fault.
- **Recording:** start/stop button (`URC`), a red ● REC indicator in the status bar while recording, and plain explanations of the scanner's error codes (SD card error, battery too low, session limit, clock lost).
- **Scanner clock:** READ CLOCK shows the scanner's time, its difference from the PC, and whether the scanner reports its clock as valid. SET CLOCK FROM PC reads the scanner's daylight-saving setting first and keeps it, sets the date and time, then reads the clock back to confirm. If the result is about an hour off, it says so.
- **Tune to frequency:** type a frequency and HOLD ON FREQUENCY, or right-click a reception in history → Hold on This Frequency (`QSH`). The spec doesn't say how QSH expects the frequency, so the program tries 100 Hz units first (the older Uniden convention), then MHz if rejected. It confirms from the scanner's report that it really went to the requested frequency, and remembers the format that worked.
- The serial reader now also accepts replies ending in a line feed (GCS replies do).

## v1.1.18: Waterfall in its own window

- **View → Waterfall…** opens the waterfall in its own window, which can be moved, resized and maximized independently of the main window. It is no longer a dockable tab, so it doesn't hide the other panels.
- The live graph is on the left and takes all extra space when the window is enlarged. The controls are in a column on the right, with a draggable divider between them.
- The window's size, position, divider and open/closed state are remembered. If it was open when you quit, it reopens at the next start.
- Graph data is only requested from the scanner while the waterfall window is open.
- The waterfall was removed from the PANEL selector and the dock tabs.

## v1.1.17: Live waterfall graph

- **Live waterfall graph.** While the scanner is in waterfall mode, the panel shows the current signal trace (top) and a scrolling waterfall (bottom), with the marker drawn in green and the lower, center and upper frequencies along the bottom.
  - The data is the scanner's own waterfall graph, requested with `GWF,1,ON`: 240 levels per frame, one frame per request (format confirmed from SDS100 captures, 2026-10-26).
  - Update rate: 4, 2 or 1 frames per second. The graph and rate settings are remembered.
  - Contrast adjusts automatically to the noise floor.
  - The history clears when the span or center frequency changes, so old rows never line up with the wrong frequencies.
- **Click-to-tune.** Hover over the graph to see the frequency; double-click to move the scanner's marker there. It is rounded to the current step and sent as keypad entry + E, the same as the marker-frequency box. Only works while waterfall mode is detected (or the override is ticked).
- **One program at a time on the serial port.** SDS100 Monitor now refuses to connect if another program already has the scanner's port open, and says which one. It also locks the port while connected. Two programs reading the scanner at once split its replies and corrupt both.

## v1.1.16: Waterfall control panel

A new **WATERFALL** panel (from v1.1.18 it opens in its own window from View → Waterfall…). Key functions come from the SDS100/SDS200 Waterfall manual, and key codes and status fields from Remote Command Specification V2.00.

- **Waterfall status:** center frequency, span, range, step, modulation, marker frequency and RF gain, read from the scanner's status report while the waterfall is on screen.
- **Start waterfall:** two ways to start it.
  - *START WATERFALL (JPM)* sends `JPM,WF_MODE,0`. The spec lists WF_MODE but marks its index "Reserve", so this is **untested**; the reply (OK or NG) shows in the panel.
  - *START (FUNC + key)* uses the documented method: assign Waterfall to a search key on the scanner (Menu → Search for → Set Search Key → Search Key n → Waterfall), pick that key, and press START.
- **Display:** SPAN (Soft Key 2), STEP (FUNC + Soft Key 1), HOLD / SWEEP (Soft Key 3), MAX HOLD (FUNC + Soft Key 2), FFT / WF SPLIT (FUNC + 9), RF GAIN (FUNC + 0), EXIT TO SCAN (Soft Key 1).
- **Marker / tuning:** step and fast tuning (knob, FUNC + knob), MARKER TO CENTER (FUNC + Soft Key 3), CONFIRM (E), and a marker-frequency box that types the frequency on the keypad and presses E. Frequencies outside SDS100 coverage are rejected before anything is sent.
- **Safety:** in scan mode the soft keys act as System / Department / Channel hold, so all controls except START are enabled only while the scanner reports waterfall mode. If detection doesn't work on your scanner, a checkbox enables them anyway.
- Waterfall detection and the status fields were confirmed against status reports captured from the SDS100 in v1.1.17.

## v1.1.15

- **Site and Unit ID in Scanner Information.** For trunked calls, the panel now shows the site (e.g. "Greenville County Simulcast") and the unit ID of the radio transmitting. If the unit has a stored name, both are shown, e.g. "Engine 12 (UID:3239937)". Both can be copied from the right-click menu. They are display-only and not written to the history CSV, so the file format is unchanged.
- **Cleanup keeps only the newest version.** The cleanup script now removes every older install, including v9, v24 and earlier 1.1.x builds, unless kept with `--keep` (see above).

## v1.1.14: search, Close Call and trunked frequencies

Based on GSI samples captured from the SDS100 on 2026-10-26.

- **Search and Close Call hits are now logged.** They were previously ignored because the scanner reports them in a `SrchFrequency` element, with no system, department or channel name. In history and statistics:
  - System = the scanner mode (e.g. "Custom Search", "Close Call Only")
  - Department = the search bank name (e.g. "Custom 3"), or "—" for Close Call
  - Channel = the frequency, so statistics show which frequencies were most active
- **Trunked receptions now record the voice frequency.** It comes from the scanner's `SiteFrequency` report; before, trunked calls were logged with "—".
- Hold, avoid and next/previous controls stay unavailable during search hits; they need a stored channel.
- The CSV format is unchanged, so existing history files and the archive browser work as before.

## v1.1.13: bug fixes

- **Command replies are no longer lost.** Replies such as `KEY,OK` that arrived together with a GSI status update were discarded, so the control and keypad panels often showed only `SENT:`. Serial data is now read strictly in arrival order.
- **Saved statistics persist across connections.** Connecting used to reset the statistics to zero, hiding the totals loaded from saved history.
- **Damaged history files no longer crash the program.** An unreadable CSV is now skipped with one warning listing the file, and the other files still load. Files with a byte-order mark now load at startup too.
- **Queued commands are sent before disconnecting.** Commands still waiting when you disconnect or close the program are now sent before the port closes. A key held from the Keypress Protocol Diagnostic is released on disconnect and on program close, not only when the diagnostic window is closed.
- **REMOVE AVOID targets the right channel.** It now removes the avoid from the channel most recently avoided with TEMPORARY AVOID, which the button names. Before, it acted on whichever channel was displayed after the scanner moved on. Both actions ask for confirmation and show the channel name.
- **Diagnostic log survives reconnecting.** The diagnostic window's reply log keeps working after a disconnect/reconnect.
- **Consistent reception durations.** The end of a reception is estimated as one polling interval after it was last seen, whether it ended normally, changed channel, or was cut off by a disconnect.

## v1.1.13: smaller improvements

- Changing the polling interval takes effect immediately while connected.
- The status bar shows the connected scanner's model and firmware (from MDL/VER), with a note if the device does not report itself as an SDS100.
- Right-click menus now work on dock tab bars created by dragging panels into new groups.
- A CSV save failure shows a dialog once per session, then status-bar messages, instead of a dialog after every reception.
- Removed unused code and an outdated long-press explanation.
- The installer refuses to run from inside its own install folder.

## Earlier changes (up to v1.1.12)

These were all labelled v1.1.12 in earlier builds; the individual version numbers were not kept.

**Live monitor and history**
- Reception statistics and history use a draggable vertical splitter; the split is saved between sessions.
- New receptions scroll history to the newest entry; refreshed statistics scroll to the top.
- History → Browse CSV archives (also from Reception History): browse and search any daily CSV or the legacy history, 250 rows per page, export matching rows. Archives are read-only.

**Appearance and right-click menus**
- Decorated dock tab headers: rounded corners, clearer active tab, hover highlights, accent underline.
- Context menus with distinct mouse-over highlighting.
- Right-click the scanner status or an information value to copy fields, hold/resume (when connected), or open history.
- Right-click dock tabs or title areas to detach/reattach, hide, show all, reset, or save the layout.
- Reception History, Statistics and Archive Browser context menus.

**Virtual keypad**
- Right-click any key for normal press, FUNC + press, FUNC + LONG PRESS where available, and a keypad reference.
- Weather Scan uses the documented `JPM,WX_MODE,NORMAL`.
- User-verified FUNC + long-press actions for 4, 8, 9, AVOID and REPLAY send `KEY,F,P` followed by `KEY,<key>,L`. Avoid and Replay long-press actions are labelled user-tested, without claiming an exact result.
- Holding AVOID without FUNC (documented in the physical manual) is not yet enabled.

**Experimental Keypress Protocol Diagnostic**
- Right-click any key → Keypress Protocol Diagnostic. Sends single manual `KEY` commands with modes P/L/H/R, with a preview, an acknowledgement checkbox and extra confirmation for L/H, a reply log, and manual release. L/H/R are not documented in the remote command spec.
- Does not modify firmware or GPS.

The serial protocol and CSV format are unchanged throughout.
