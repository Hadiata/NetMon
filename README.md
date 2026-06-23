# NetMon – Network Monitoring & Diagnostics

![NetMon Screenshot](screenshot.png)

A real-time network monitoring tool with multi-target ping, live charts, traceroute, proxy support, and a clean dark UI.

---

## Features

- ✅ ICMP & TCP ping for multiple hosts  
- ✅ Real-time latency charts with cumulative average and packet loss bands  
- ✅ Per‑target statistics (current, avg, min, max, jitter, loss%)  
- ✅ Traceroute with hop details (via **"Traceroute Selected"** button)  
- ✅ HTTP proxy support (e.g., V2Ray) for filtered domains  
- ✅ Pause/Resume with continuous timeline (no gaps)  
- ✅ Mini dashboard: health score, worst latency, top packet loss  
- ✅ Persistent window layout and proxy settings  
- ✅ Standalone executable build with PyInstaller  

---

## Requirements

- **Python 3.9** or newer  

    pip install -r requirements.txt

---

## Quick Start

1. Clone the repository:

        git clone https://github.com/Hadiata/NetMon.git
        cd NetMon

2. Install requirements:

        pip install -r requirements.txt

3. Run the application:

        python -m src.main

   > **Note:** On Windows, run as **Administrator** if you need ICMP pings.

---

## Build EXE (Windows x64)

    python build_exe.py

The executable will be created in the `dist/` folder.

---

## License

This project is licensed under the **MIT License** – see the [LICENSE](LICENSE) file for details.

---

## Version

**0.0.1** – see `src/version.py`
