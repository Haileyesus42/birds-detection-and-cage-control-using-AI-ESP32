# Bird Detection & Cage Door Control

Detects birds in a camera feed with YOLO and triggers a cage door through an Arduino over serial.

A Python process runs the detector; when the trigger condition is met it sends an `OPEN_DOOR` command over USB serial, and the Arduino drives a relay (GPIO 2) and a status LED (GPIO 4). The repository also contains the training pipeline and the dataset used to train the model.

---

## How it works

```
 webcam ──► YOLO detector (Python) ──► serial "OPEN_DOOR\n" ──► Arduino ──► relay (door) + LED
```

The Arduino sketch is deliberately dumb: it listens for a newline-terminated command and switches the relay, so the detection logic can change without reflashing the board.

## Hardware

| Connection | Pin | Purpose |
|---|---|---|
| LED | GPIO 4 | Visual state indicator |
| Relay | GPIO 2 | Drives the door motor |
| Arduino | USB | Serial link to the host running detection |

Any Arduino-compatible board works — the sketch is plain `Serial` with no board-specific APIs.

## Repository layout

```
Training_pipeline.ipynb   model training (Ultralytics YOLO)
models/                   trained weights
arduino_listener/         Arduino sketch for the door controller
vs_code/                  host-side scripts (folder test, live webcam)
test/                     test images and ground truth
result_images/            sample detection output
requirements.txt          Python dependencies
```

## Setup

### 1. Python

```bash
pip install -r requirements.txt
```

### 2. Arduino

1. Open `arduino_listener/arduino_listener.ino` in the Arduino IDE.
2. Install the board package for your board.
3. Connect the board over USB, select the port, and upload.
4. Open the Serial Monitor at **115200 baud** — the sketch prints `Status: READY` when it is listening.

## Running

### Test against the dataset

```bash
cd vs_code
python test_from_folder.py
```

A matplotlib window opens with an annotated image and its ground truth. Press `n` for the next random image, `q` to exit.

### Test against a live camera

```bash
cd vs_code
python webcam.py
```

With the Arduino connected and the Serial Monitor open, the door should actuate when a bird is detected.

## Serial protocol

| Command | Effect |
|---|---|
| `OPEN_DOOR` | Energises the relay and turns the LED on |

Commands are newline-terminated and case-sensitive.

## Notes and limitations

- **Serial port is auto-detected** by looking for a device described as `USB` or `FT232` at 115200 baud. A board that enumerates differently will not be found — adjust `setup_serial()` in `vs_code/webcam.py` and `vs_code/test_from_folder.py`.
- **No debounce.** A bird held in frame keeps re-triggering the door; add a cooldown in the host script if the mechanism needs one.
- **The two scripts disagree on which classes count as pet birds** — `[0, 3, 4, 5]` in `test_from_folder.py` versus `[0, 1, 3, 4, 5]` in `webcam.py`. Worth reconciling, since it changes when the door opens.
- **Model weights and the test dataset are committed**, which is why the repository is ~255 MB. Git LFS would be the better home for both.
- **Accuracy depends on the training set in `test/`** — it is a small, single-scene dataset, so expect the detector to generalise poorly to other cages or lighting.
