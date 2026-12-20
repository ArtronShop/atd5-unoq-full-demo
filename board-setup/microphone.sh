#!/usr/bin/env bash
# Makes the UNO Q's built-in microphone usable from Chromium (the recorder page).
#
# Two things stand in the way, both in how the board's sound is set up, not in the page:
#
# 1. The microphone is always connected, but the board has no circuit that tells the codec so: its
#    "Mic Jack" switch stays off. Arduino's UCM file (HiFi.conf) ties the microphone to that switch
#    (JackControl "Mic Jack"), so PipeWire calls the microphone "not available" and Chromium hides it.
#    This script makes a copy of the UCM files without that line and points WirePlumber at the copy.
#
# 2. The codec delivers 16-bit samples in the upper half of a 32-bit word, but PipeWire opens the
#    microphone as S24_32LE and reads the wrong bits (about 256 times too loud). Opening it as S16LE
#    reads it right. (The same cause as playback's 51-imola-audio-format.conf.)
#
# Everything goes in the user's own folders (nothing under /usr or /etc is changed), and it can be
# repeated. Run it as the `arduino` user on the board. Run it again after a system update that
# changes /usr/share/alsa/ucm2. To undo it: run this script with `--remove`.
set -euo pipefail

UCM_COPY="$HOME/.local/share/ucm2-imola"
DROPIN_DIR="$HOME/.config/systemd/user/wireplumber.service.d"
RULES_DIR="$HOME/.config/wireplumber/wireplumber.conf.d"
HIFI="Qualcomm/qcm2290/HiFi.conf"

if [ "${1:-}" = "--remove" ]; then
  rm -rf "$UCM_COPY" "$DROPIN_DIR/imola-mic.conf" "$RULES_DIR/52-imola-mic-format.conf"
  systemctl --user daemon-reload
  systemctl --user restart wireplumber
  echo "Removed. The microphone is hidden from Chromium again."
  exit 0
fi

[ -f "/usr/share/alsa/ucm2/$HIFI" ] || { echo "This is not an UNO Q (no $HIFI)"; exit 1; }
grep -q 'JackControl "Mic Jack"' "/usr/share/alsa/ucm2/$HIFI" || echo "Note: HiFi.conf has no Mic Jack line, the copy will be the same as the original."

# A copy of the UCM tree: links to Arduino's files, except HiFi.conf, which is a real file without the jack check.
rm -rf "$UCM_COPY"
mkdir -p "$UCM_COPY"
cp -rs /usr/share/alsa/ucm2/. "$UCM_COPY"/
rm "$UCM_COPY/$HIFI"
grep -v 'JackControl "Mic Jack"' "/usr/share/alsa/ucm2/$HIFI" > "$UCM_COPY/$HIFI"

mkdir -p "$DROPIN_DIR" "$RULES_DIR"
cat > "$DROPIN_DIR/imola-mic.conf" <<DROPIN
# Written by board-setup/microphone.sh: Arduino's UCM files without the Mic Jack check.
[Service]
Environment=ALSA_CONFIG_UCM2=$UCM_COPY
DROPIN

cat > "$RULES_DIR/52-imola-mic-format.conf" <<'RULE'
# Written by board-setup/microphone.sh: open the built-in microphone as 16-bit (see the script for why).
monitor.alsa.rules = [
  {
    matches = [
      {
        node.name = "~alsa_input.platform-sound.*"
      }
    ]
    actions = {
      update-props = {
        audio.format = "S16LE"
      }
    }
  }
]
RULE

systemctl --user daemon-reload
systemctl --user restart wireplumber   # sound is silent for a moment
sleep 4
wpctl status | sed -n '/Sources:/,/Filters/p' | head -3
