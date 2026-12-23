# Snowman-MT660-V4-Linux-Display-Driver
A lightweight Python-based Linux daemon, sleep hook, and GNOME Quick Settings integration to drive the digital LCD display on the Snowman MT660-V4 CPU cooler (VID: 1a2c, PID: 4984) on Ubuntu and Debian-based systems.

This project attends the most fundamental reason of Open Source Software development: "Scratch your own itch". In the current times of AI, this has been made with the help of Gemini (free version). Specially, it helped to understand the communication process with the cooler display, and hack the byte format. Also wrote the Python code under my supervision. I'm a Java senior developer, not fluent in Python library ecosystem. Also helped with English, which is my third language.


## ⚠️ Important Disclaimers

- **Hardware Compatibility**: This project was created and tested specifically with the **Snowman MT660-V4** cooler only
- **Limited Testing**: The driver has only been tested on a specific hardware configuration
- **Hardware Detection**: The device appears in `lsusb` as:
  ```
  ID 1a2c:4984 China Resource Semico Co., Ltd USB Gaming Keyboard
  Manufacturer: SEMICO
  Product: USB Gaming Keyboard
  ```
- **Use at Your Own Risk**: While the driver is designed to be safe, use it at your own discretion
- **Community Contribution**: This is a community-created project, not officially supported by Snowman

## Development Note

This driver was developed by the community specifically for the Snowman MT660-V4 cooler. The hardware identification shows as a "USB Gaming Keyboard" from China Resource Semico Co., Ltd, which is the actual manufacturer of the LCD controller used in the Snowman MT660-V4.  
Snowman MT660-V4 cooler display shows Temperature in Celsius (°C) or Fahrenheit (°F) and Power Load in Watts (W) or Percentage (%), supporting 3-digit values up to 199. 

## Features

- **Live Telemetry**: Displays on the cooler's LCD: CPU temperature (psutil / coretemp / k10temp) and package power in Watts (via Intel/AMD RAPL /sys/class/powercap/intel-rapl) or CPU load %.  
- **Dual Units**: Supports both Celsius (°C) and Fahrenheit (°F) temperature display and Watts (W) and Percentage (%) on load display
- **Keep-alive**: Maintains display connection with periodic updates each second
- **NVIDIA GPU & Hybrid Modes**: Queries nvidia-smi for GPU temperature, wattage, and utilization, plus a Hybrid Mode that shows CPU and GPU temperatures.  
- **GNOME Quick Settings Integration**: Switch between °C/°F, W/%, and CPU/GPU/Hybrid live via /etc/mt660-display.json.  
- **Auto-Recovery**: Automatically executes usbreset 1a2c:4984 if the HID endpoint ever stalls.  
- **Clean Sleep / Suspend Handling**: Blanks the LCD before S3 sleep, prevents USB/PCIe spurious wakeups, and resets/resumes the display upon wake.  

## Requirements

- Python 3.6+
- Linux operating system (tested on Ubuntu)
- Root privileges (required for HID device access)
- Dependencies:
  - `hidapi`
  - `psutil`


## How It Works & USB Communication

The Snowman MT660-V4 digital display connects to a motherboard internal USB 2.0 header and enumerates as a composite USB HID device (1a2c:4984, shared with Ocypus Digital hardware) exposing two HID interfaces:  

• Interface 0 (1-x:1.0): Active display controller endpoint.  
• Interface 1 (1-x:1.1): Secondary vendor-defined interface (writing to Interface 1 will stall the microcontroller's USB endpoint until reset via usbreset).  

On Windows, the official utility: CPU TEMP Monitor.zip (once installed, turns into DeviceDriver.exe), sends a 64-byte USB HID SET_REPORT packet over Control Endpoint 0 every 1 second.  
On Linux, hidapi writes this 64-byte output report directly to Interface 0. Because the LCD controller clears/times out segments if updates stop, the background daemon pushes a status packet every 1 second.

## HID Payload Structure (64 Bytes)

Every packet is a 64-byte array padded with trailing 0x00 bytes. Digits are encoded as individual base-10 integers (one digit per byte), supporting 3-digit values up to 199.

|Byte Index	|Description	|Values / Encoding|
| --- | --- | --- |
|0	|Report ID	|0x07 |(Standard data update)|
|1	|Temperature — Hundreds digit	|0 or 1 (e.g., 1 for 105°F)|
|2	|Temperature — Tens digit	|0–9|
|3	|Temperature — Ones digit	|0–9|
|4	|Unit Bitmask Flags	|0x00 = °C + W  
xxx  
yyy| 
|||0x01 = °F + W| 
|||0x10 = °C + % |
|||0x11 = °F + %|
|5	|Power / Load — Hundreds digit	|0 or 1 (e.g., 1 for 100% or 120W)|
|6	|Power / Load — Tens |digit	0–9|
|7	|Power / Load — Ones |digit	0–9|
|8	|Display Control / Blanking	|0x00 = Normal operation|
|||0x07 = Blank / Turn off LCD segments|
|9–63	|Padding	|0x00|

### Example Packet
```text
07 00 03 08 00 00 02 04 00 ... (55 zero bytes)
```

Where:  
• 07 → Report ID 7  
• 00 03 08 → 38°  
• 00 → Unit flags (°C and W)  
• 00 02 04 → 24W  

The display shows 38° and 24W.

## Installation & Setup (Ubuntu)

### 1. Install Dependencies

```bash
sudo apt update
sudo apt install -y python3-hid python3-psutil usbutils
```
### 2. Configure Udev Rules (Permissions & Wakeup Prevention)

Create /etc/udev/rules.d/99-mt660-cooler.rules to grant hidraw access and prevent the cooler's USB controller from triggering spurious wakes during suspend:
```bash
sudo tee /etc/udev/rules.d/99-mt660-cooler.rules << 'EOF'
SUBSYSTEM=="hidraw", ATTRS{idVendor}=="1a2c", ATTRS{idProduct}=="4984", MODE="0666"
ACTION=="add", SUBSYSTEM=="usb", ATTRS{idVendor}=="1a2c", ATTRS{idProduct}=="4984", TEST=="power/wakeup", ATTR{power/wakeup}="disabled"
EOF

sudo udevadm control --reload-rules && sudo udevadm trigger

```
### 3. Create the Shared Configuration File
```bash
echo '{"fahrenheit": false, "percent": false, "source": "cpu"}' | sudo tee /etc/mt660-display.json
sudo chmod 666 /etc/mt660-display.json

```
### 4. Install the Scripts

Copy the repository scripts into /usr/local/bin/ and make them executable:

```bash
sudo cp mt660_display.py mt660_toggle.py mt660_off.py /usr/local/bin/
sudo chmod +x /usr/local/bin/mt660_display.py /usr/local/bin/mt660_toggle.py /usr/local/bin/mt660_off.py
```
### 5. Enable the Systemd Daemon

Create /etc/systemd/system/mt660-display.service:
```ini
[Unit]
Description=Snowman MT660-V4 Cooler Display Daemon
After=multi-user.target

[Service]
ExecStart=/usr/bin/python3 /usr/local/bin/mt660_display.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```
Enable and start the service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now mt660-display.service
```
### 6. Configure Sleep / Suspend Hook

Install the systemd system-sleep hook so the display turns off on suspend and recovers cleanly on wake:
```bash
sudo tee /usr/lib/systemd/system-sleep/mt660-cooler << 'EOF'
#!/bin/sh
case "$1" in
  pre)
    # Prevent spurious PCIe root port wake on AMD B550 boards (optional)
    grep -q "GPP0.*enabled" /proc/acpi/wakeup && echo GPP0 > /proc/acpi/wakeup
    systemctl stop mt660-display.service
    /usr/bin/python3 /usr/local/bin/mt660_off.py
    ;;
  post)
    sleep 3
    /usr/bin/usbreset 1a2c:4984
    sleep 1
    systemctl start mt660-display.service
    ;;
esac
EOF
sudo chmod +x /usr/lib/systemd/system-sleep/mt660-cooler
```


### GNOME Quick Settings Toggles (Optional)

You can toggle display modes directly from the GNOME Quick Settings panel using the Custom Command Toggle extension (custom-command-toggle@https://github.com):

|Button Name |Command On |Command Off |Suggested Icon |  
| --- | --- | --- | -- |   
|Display Temp in °F	|/usr/local/bin/mt660_toggle.py temp on	|/usr/local/bin/mt660_toggle.py temp off|sensors-temperature-symbolic  
|Display Load in %	|/usr/local/bin/mt660_toggle.py metric on	|/usr/local/bin/mt660_toggle.py metric off|utilities-system-monitor-symbolic  
|CPU/GPU SW	|/usr/local/bin/mt660_toggle.py source gpu	|/usr/local/bin/mt660_toggle.py source cpu|  
|Cooler Hybrid	|/usr/local/bin/mt660_toggle.py source hybrid	|/usr/local/bin/mt660_toggle.py source cpu|  


### Troubleshooting

• Display freezes or stops updating: Run sudo usbreset 1a2c:4984 and restart the service (sudo systemctl restart mt660-display.service). Ensure no other process is writing to HID Interface 1.
• Watts always shows 00W: Verify /sys/class/powercap/intel-rapl/intel-rapl:0/energy_uj exists on your kernel and that mt660-display.service runs as root (required by Linux kernel RAPL security permissions).
If you'd like, I can also generate a single install.sh setup script and a clean repository file tree (mt660_display.py, mt660_toggle.py, mt660_off.py, LICENSE) so users can clone and install your GitHub repo with one command.
