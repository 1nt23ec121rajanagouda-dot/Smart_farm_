# RJ SmartFarm dashboard and ESP32 receiver

This edition extends the supplied eight-page SmartFarm Streamlit source. Demo, CSV and live rover views have independent inputs. One laptop process polls the rover, including while the browser is closed. SQLite preserves accepted raw records across restarts. The Streamlit session refreshes live views every two seconds.

## Start on your laptop

Unzip this package and open the folder containing run.py in Antigravity. Install Python 3.11 or 3.12. While the laptop has internet, run these commands in its terminal (macOS/Linux).

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python run.py

On Windows, use py -3.11 -m venv .venv followed by .venv\Scripts\activate in Command Prompt. The last two commands are the same. The launcher starts the receiver at http://127.0.0.1:8000 and dashboard at http://127.0.0.1:8501. Both are local to this computer. Stop with Ctrl+C. The public Streamlit deployment has no route to the rover AP on your laptop.

## First hardware acceptance run

1. Use the supplied project’s RJ_Rover_Premium sketch on the ESP32 for initial testing. If it is already running, no reflash is necessary. For upload instructions see the original handover. Its Arduino dependencies are Adafruit AS7341, Adafruit BusIO and TinyGPSPlus, with the ESP32 board package.
2. Join WiFi_RC_Car-7630 on the laptop using the password configured in your sketch. Keep this network selected when the computer reports no internet. Open http://192.168.4.1/data on the same laptop. Confirm rover_id, AS7341, movement, spectral_valid and the numeric sample counter. If this URL fails, first check the ESP32 serial monitor at 115200 and the laptop Wi-Fi connection.
3. Open http://127.0.0.1:8501 and choose Live rover. Leave the rover stationary. Look for ESP32 online, a fresh spectrum and a new history row. Compare the same sample ID and ten raw values with the firmware JSON. A missing GPS fix still permits spectral capture. Duplicate, outdated, moving, invalid and saturated readings do not add rows. The 1500 ms age policy and saturation cutoff assume the original exposure settings.
4. Disconnect the laptop from the AP. After the pending request times out the live status should show waiting; the last saved spectrum remains explicitly historical. Reconnect and check that new records resume. Export the hardware history as CSV. It contains the laptop receive timestamp in UTC. Use the API for older records beyond the latest 1,000 displayed in the UI.
5. The original firmware reports GPS at poll time. The optional firmware/RJ_Rover_GPS/RJ_Rover_GPS.ino adds a boot identifier and copies fix, coordinates and fix age when each spectrum completes. Verify and upload this variant locally to enable capture-associated markers. Both sketches expose the same base API. Test outside with a recent fix, then open Stress Map. Coordinates, a tile-free plot and GeoJSON work offline; street-map tiles can require internet. GPS accuracy depends on the fix and does not establish plant identity.
6. For the physical acceptance record, retain the firmware version, a real /data response and exported CSV. Check that the map counts only readings with capture-time coordinates. The GPS variant has not been compiled or flashed in this environment.

## Data and model scope

The live source has eight visible bands (415–680 nm) plus broad clear and NIR, in raw counts. Temperature is deferred. The read-only receiver never sends motion commands. Original-firmware reboot detection uses decreasing counters and cannot distinguish a reboot hidden by a long outage when both counters have advanced. The optional firmware provides explicit per-boot identity.

Live readings display as Unclassified. The historical ML summary and archived threshold results are labelled as references. CSV and demo views can threshold supplied scores. Field classification, calibration, training, verified outcomes and production threshold approval/rollback require further implementation and labelled data. The 0.10 synthetic threshold is not used in the live path.

GET /api/v1/rover/status exposes connection state and latest compatible snapshot. GET /api/v1/samples accepts limit (1–5000) and offset (default zero); newest first. Interactive API docs are at /docs. Storage defaults to data/rover.sqlite3. Stop the receiver before copying this file for backup. RJ_DATABASE can select a different file. Retain location data privately as appropriate.

## Reproduce software tests

    python -m pip install httpx
    python check_source.py
    python -m unittest -v test_receiver test_ui

The receiver tests exercise SQLite and a real loopback HTTP server serving constructed ESP32 payloads. Streamlit AppTest executes page code with a fixture API for live pages. The fixtures are temporary. They do not write to the operational database. See TEST_RESULTS.txt for the execution summary.
