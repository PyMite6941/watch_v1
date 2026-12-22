#!/usr/bin/env python3
"""Record what the radar touchpad pack sees, so you can study your own gestures.

    python3 tools/radar/radar_log.py record /dev/ttyACM0 taps.csv   # Mac: /dev/cu.usbmodem..., Windows: COM5
    python3 tools/radar/radar_log.py plot taps.csv                    # draws distance over time (needs matplotlib)

Plug the watch into the computer with USB-C, open the page list (hold MODE) and pick
"Radar test", then start recording and touch your arm. Press Ctrl+C to stop.
Each line of the CSV is one radar reading: time (ms), distance (mm, 0 = nothing),
strength, and the gesture the watch recognised on that reading, if any.
To try other gesture settings on a recording, use the replay tool (see README.md).
Needs pyserial:  python3 -m pip install pyserial
"""
import csv, json, sys, time


def record(port, path):
    import serial  # pyserial
    with serial.Serial(port, 115200, timeout=1) as s, open(path, 'w', newline='') as f:
        out = csv.writer(f)
        out.writerow(['ms', 'mm', 'strength', 'gesture'])
        s.write(b'{"cmd":"stream","ms":1000}\n')   # ask the watch for live data
        print('Recording. Touch your arm; Ctrl+C to stop.')
        last_ask = time.time()
        try:
            while True:
                if time.time() - last_ask > 20:      # ask again now and then, so the watch stays awake
                    s.write(b'{"cmd":"stream","ms":1000}\n')
                    last_ask = time.time()
                line = s.readline().decode(errors='replace').strip()
                if not line.startswith('{'):
                    continue
                try:
                    msg = json.loads(line)
                except ValueError:
                    continue
                if msg.get('ev') != 'radar':
                    continue
                out.writerow([msg['ms'], msg['mm'], msg['str'], msg['g']])
                bar = '#' * (msg['mm'] // 5) if msg['mm'] else ''
                print(f"{msg['mm']:4d} mm {bar:<40} {msg['g']}")
        except KeyboardInterrupt:
            s.write(b'{"cmd":"stream","ms":0}\n')
            print(f'\nSaved {path}')


def plot(path):
    import matplotlib.pyplot as plt
    rows = list(csv.DictReader(open(path)))
    t = [(int(r['ms']) - int(rows[0]['ms'])) / 1000 for r in rows]
    mm = [int(r['mm']) or None for r in rows]          # gaps where nothing was seen
    plt.figure(figsize=(10, 4))
    plt.plot(t, mm, '.-', label='finger distance')
    for x, r in zip(t, rows):
        if r['gesture']:
            plt.axvline(x, color='orange', alpha=0.6)
            plt.text(x, 190, r['gesture'], rotation=90, va='top')
    plt.ylim(0, 200)
    plt.xlabel('seconds')
    plt.ylabel('mm from the watch')
    plt.title(path)
    plt.tight_layout()
    plt.show()


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == 'record':
        record(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 3 and sys.argv[1] == 'plot':
        plot(sys.argv[2])
    else:
        print(__doc__)
