# Snowman-MT660-V4-Linux-Display-Driver
A lightweight Python-based Linux daemon, sleep hook, and GNOME Quick Settings integration to drive the digital LCD on the Snowman MT660-V4 CPU cooler (VID: 1a2c, PID: 4984) on Ubuntu and Debian-based systems.

<img src="images/SNOWMAN-MT660-V4-Air-Cpu-Cooler-PRODUCT.png" width="400" alt="MT660-V4-Air-Cpu-Cooler"/>

[MT660-V4-manual.pdf](images/MT660-V4-manual.pdf)

This project attends the most fundamental reason of Open Source Software development: "Scratch your own itch".  
In the current times of AI, this has been made with the help of Gemini (free version). Specially, it helped to understand the communication process with the cooler display, and hack the byte format.  
Also wrote the Python code under my supervision. I'm a Java senior developer, not fluent in Python library ecosystem and helped with English, which is my third language.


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

## [TL;DR] Setup  
Users can install or remove everything with few commands:  
### Open a termminal, clone the repository and go into it

```
git clone https://github.com/pmadril/Snowman-MT660-V4-Linux-Display-Driver.git MT660-V4
cd MT660-V4
```
### Run this two commands:
```
chmod +x install.sh
sudo ./install.sh

# To uninstall:
sudo ./install.sh --uninstall
```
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
|0	|Report ID	|0x07 (Standard data update)|
|1	|Temperature — Hundreds digit	|0 or 1 (e.g., 1 for 105°F)|
|2	|Temperature — Tens digit	|0–9|
|3	|Temperature — Ones digit	|0–9|
|4	|Unit Bitmask Flags	|0x00 = °C + W|  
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

## [Long Read] Installation & Setup (Ubuntu)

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
ACTION=="add", SUBSYSTEM=="input", ATTRS{idVendor}=="1a2c", ATTRS{idProduct}=="4984", ENV{LIBINPUT_IGNORE_DEVICE}="1"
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

<img src="images/extensionManager.png" width="400" alt="Extension Manager"/>  

#### Browsing for new extensions:

<img src="images/CustomCommandToggle.png" width="400" alt="Extension Manager"/>  


#### The extension Manager with Custom Command Toggle installed:  

<img src="images/extensionManagerInstalled.png" width="400" alt="Custom Command Toggle Installed"/>


#### Configuring the Custom Command Toggle:  

<img src="images/CustomCommandToggleConfig.png" width="400" alt="Custom Command Toggle Config"/>


#### Custom Command Toggle Settings:  

<img src="images/CCToggleConfig.png" width="400" alt="Custom Command Toggle Settings"/>

#### Custom Command Toggle Settings: Adding a new button  

<img src="images/CCToggleSettingsAddButton.png" width="400" alt="Custom Command Toggle Add Button"/>

#### Configuring a button:  

<img src="images/CCToggleSettingsButton1Config.png" width="400" alt="Button 1 Configuration"/>


#### Configurations for the 4 buttons:

|Button Name |Command On |Command Off |Suggested Icon |  
| --- | --- | --- | -- |   
|Display Temp in °F	|/usr/local/bin/mt660_toggle.py temp on	|/usr/local/bin/mt660_toggle.py temp off|sensors-temperature-symbolic  |
|Display Load in %	|/usr/local/bin/mt660_toggle.py metric on	|/usr/local/bin/mt660_toggle.py metric off|utilities-system-monitor-symbolic|  
|CPU/GPU SW	|/usr/local/bin/mt660_toggle.py source gpu	|/usr/local/bin/mt660_toggle.py source cpu|video-display-symbolic|
|Cooler Hybrid	|/usr/local/bin/mt660_toggle.py source hybrid	|/usr/local/bin/mt660_toggle.py source cpu|sensors-temperature-symbolic|

#### Buttons Installed:  
<img src="images/ButtonsInstalled.png" width="400" alt="Buttons Installed"/>

### Troubleshooting

• Display freezes or stops updating: Run sudo usbreset 1a2c:4984 and restart the service (sudo systemctl restart mt660-display.service). Ensure no other process is writing to HID Interface 1.  

• Watts always shows 00W: Verify /sys/class/powercap/intel-rapl/intel-rapl:0/energy_uj exists on your kernel and that mt660-display.service runs as root (required by Linux kernel RAPL security permissions).  


### Extras: How we get here

When I searched GitHub couldn't find any project supporting this cooler display.  
The most similar are:  
- https://github.com/philling-dev/deepcool-digital-linux
- https://github.com/moyunkz/ocypus-a40-digital-linux

Snowman's official digital display software only supports Windows (.NET Framework 4.7.2+), so on Ubuntu you need to identify the cooler's USB Vendor/Product ID (VID:PID) and send CPU temperature/TDP packets to it via a small Python hidapi / pyusb service (or an existing open-source daemon like deepcool-digital-linux if it uses the same OEM HID controller).

To identify the exact microcontroller inside your MT660-V4 display and give you the right driver or Python script, run these two commands in your Ubuntu terminal with the cooler's USB 2.0 cable plugged into F_USB:

```bash
lsusb
```
and

```bash
sudo dmesg | grep -iE "hid|usb" | tail -n 25
```
 #### Commands Output:
```text
$lsusb
Bus 001 Device 001: ID 1d6b:0002 Linux Foundation 2.0 root hub
...
Bus 001 Device 004: ID 1a2c:4984 China Resource Semico Co., Ltd USB Gaming Keyboard
...
Bus 002 Device 001: ID 1d6b:0003 Linux Foundation 3.0 root hub
```

```text
$sudo dmesg | grep -iE "hid|usb" | tail -n 25
[ 5.410378] usb 1-10: Manufacturer: ITE Tech. Inc.
...
[ 7.529344] hid-generic 0003:1A2C:4984.0003: input,hidraw2: USB HID v1.10 Keyboard [SEMICO USB Gaming Keyboard ] on usb-0000:02:00.0-8/input0
[ 7.529559] input: SEMICO USB Gaming Keyboard Consumer Control as /devices/pci0000:00/0000:00:01.2/0000:02:00.0/usb1/1-8/1-8:1.1/0003:1A2C:4984.0004/input/input5
[ 7.580742] input: SEMICO USB Gaming Keyboard System Control as /devices/pci0000:00/0000:00:01.2/0000:02:00.0/usb1/1-8/1-8:1.1/0003:1A2C:4984.0004/input/input6
[ 7.580837] input: SEMICO USB Gaming Keyboard Keyboard as /devices/pci0000:00/0000:00:01.2/0000:02:00.0/usb1/1-8/1-8:1.1/0003:1A2C:4984.0004/input/input8
[ 7.580977] hid-generic 0003:1A2C:4984.0004: input,hiddev0,hidraw3: USB HID v1.10 Keyboard [SEMICO USB Gaming Keyboard ] on usb-0000:02:00.0-8/input1
...
```
-------------
In the dmesg output, 1a2c:4984 exposed two HID interfaces (hidraw2 and hidraw3, with hidraw3 being the custom HID report interface):

```text
hid-generic 0003:1A2C:4984.0004: input,hiddev0,hidraw3: USB HID v1.10 Keyboard [SEMICO USB Gaming Keyboard ] on usb-0000:02:00.0-8/input1
```

Let's inspect the HID report descriptor of 1a2c:4984 so we know the exact packet length and report ID it expects. 

```bash
sudo xxd /sys/class/hidraw/hidraw3/device/report_descriptor
```

Command output:
```
00000000: 0501 0906 a101 0507 19e0 29e7 1500 2501 ..........)...%.
00000010: 7501 9508 8102 9501 7508 8101 9505 7501 u.......u.....u.
00000020: 0508 1901 2905 9102 9501 7503 9101 9506 ....).....u.....
00000030: 7508 1500 26ff 0005 0719 002a ff00 8100 u...&......*....

```

Look closely at that report_descriptor:  

05 01 (Usage Page: Generic Desktop), 09 06 (Usage: Keyboard), a1 01 (Collection: Application)...  
1a2c:4984 (SEMICO USB Gaming Keyboard) is actually a real keyboard

#### Why hidraw3 Showed a Standard Keyboard Descriptor

• The hex bytes 05 01 09 06 are the textbook USB HID descriptor for a standard PC keyboard (8 modifier keys + 6 keycodes + 5 LEDs).  

Many Chinese budget digital coolers (including Snowman's display-100) are programmed at the factory to emulate a USB HID Keyboard (1a2c:4984).  
See more details in [Ghost Typing](#gosth-typing)

### How We Control MT660-V4 in Ubuntu
#### How the display-100 (1a2c:4984) Protocol Works

Both hidraw2 (input0) and hidraw3 (input1) expose the exact same standard USB HID keyboard descriptor (65 bytes), which tells us exactly how this controller works:

Because 1a2c:4984 declares no vendor-defined usage page—only a standard keyboard 1-byte Output Report (05 08 19 01 29 05 91 02, normally used for NumLock/CapsLock/ScrollLock LEDs) plus standard USB Control Transfers (SET_REPORT).  
The Windows CPU TEMP Monitor app sends temperature and power packets using USB HID SET_REPORT control transfers (or Output reports) directly to 1a2c:4984.

#### Capture One Packet on Windows With Wireshark + USBPcap

Because we already have the working Windows app (CPU TEMP Monitor), we can get the exact byte packet it sends to 1a2c:4984 in 60 seconds:  

- Boot on Windows
- Install Wireshark + USBPcap
- Open Wireshark -> select USBPcap1 (or whichever root hub has 1a2c:4984):  
<img src="images/wireshark-1.png" width="400" alt="Wireshark Select USBPcap"/>

- Filter by usb.idVendor == 0x1a2c (or usb.transfer_type == 0x01):  
  <img src="images/wireshark-2.png" width="400" alt="Wireshark Capturing"/>

- Capture 3 or 4 seconds of data and copy HID Data as a HEX Stream, the single 64-byte (or 8-byte) SET_REPORT request payload that the host sends every second.:   
  <img src="images/wireshark-3.png" width="400" alt="Wireshark Hex Copy"/>

```text
HID DATA: 07000308000002040000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000
```
Because it uses SET_REPORT Request to endpoint 0 (1.2.0), your cooler receives data via a USB HID Feature Report (or Output Report over Control Endpoint 0) rather than a standard interrupt write (device.write).

1. Breakdown of Your Captured Payload

Your 64-byte hex stream (07 00 03 08 00 00 02 04 ...) breaks down like this:
• Byte 0 (0x07): HID Report ID (7)
• Byte 1 (0x00): Header / Command byte
• Bytes 2–7 (03 08 00 00 02 04): Display digits or sensor values (likely encoding 38°C as 03 and 08, plus additional telemetry/mode flags like 02 and 04, or a second metric).

#### Check Your Ryzen 7 5700X Temperature Sensor Path

Run this command to confirm the exact hwmon file for your Ryzen 7 5700X's Tctl temperature in Ubuntu:
```bash
grep -H . /sys/class/hwmon/hwmon*/name /sys/class/hwmon/hwmon*/temp1_input 2>/dev/null
```

Command output:
```
...
/sys/class/hwmon/hwmon2/name:k10temp
...
/sys/class/hwmon/hwmon2/temp1_input:36625
...
```
hwmon output already gave us the exact Ryzen 7 5700X sensor path:  

• /sys/class/hwmon/hwmon2/name = k10temp  
• /sys/class/hwmon/hwmon2/temp1_input = 36625 (36.6°C — great idle temperature on MT660-V4!).  

#### Add the udev Rule Now (Ready for Our Python Script)

Create the udev rule so Python can write to 1a2c:4984 without sudo:
```bash
echo 'SUBSYSTEM=="hidraw", ATTRS{idVendor}=="1a2c", ATTRS{idProduct}=="4984", MODE="0666"' | sudo tee /etc/udev/rules.d/99-mt660-display.rules
sudo udevadm control --reload-rules && sudo udevadm trigger
```

-------------

### "Gosth Typing"
AKA "Driverless Auto-Download Firmware Trick": Are techniques used in USB device firmware to force or facilitate the automatic installation of software, settings, or drivers without the need for external media (such as CDs) or manual downloads.


Three common techniques are:  

- Composite USB Device (CD-ROM / Mass Storage Emulation): the firmware presents itself to the operating system as a Composite Device containing a virtual CD-ROM drive (MSC) along with the main interface.
- HID (Keyboard) Emulation for Automated Download: The firmware identifies itself as a generic HID (Human Interface Device) — specifically a keyboard. Since keyboards are plug-and-play on virtually any operating system, no additional drivers are required.
- Microsoft OS Descriptors (WinUSB + WU): This is the modern and official approach used by manufacturers to allow the device to "download" its own support in Windows without user intervention.

In our case, MT660-V4 identifies in lsusb as:  
```
Bus 001 Device 004: ID 1a2c:4984 China Resource Semico Co., Ltd USB Gaming Keyboard
```

As soon as the device is enumerated by the USB, the firmware injects a quick sequence of keystrokes (shortcuts like Win + R in Windows or Ctrl + Alt + T Linux) to open the terminal/run and execute a command (e.g., `sudo`, `sudo` curl, wgetor ` PowerShellsudo`).  
That downloads and executes the firmware or main software directly from the internet.

The HID protocol sends physical key positions (US-ANSI standard by default), not ASCII characters. If the user's Linux is configured in ABNT2 , characters like /or :may be misspelled (e.g., :becomes Ç)

That was our case (Ubuntu keyboard layout is ABNT2, turning : into ç and / into ;), and as Snowman cooler just has driver support for Windows, it diplay on my terminal this:

```
"rhttpsç;;upgrade-1318931438.cos.ap-beijing.myqcloud.com;display-100;100O;CPU TEMP Monitor.zip"
```
getting "syntax error" as response.

How It Receives Temperature Data (hidraw2 vs hidraw3): Because it presents itself as a composite USB HID keyboard (1a2c:4984), the Windows app communicates with it using USB HID Output Reports (the same channel standard keyboards use to turn CapsLock/NumLock/ScrollLock LEDs on and off, or vendor-defined HID feature/output reports on hidraw2 or hidraw3).

### Stop the "Ghost Typing" in Ubuntu Immediately

So the cooler stops acting like a rogue keyboard and typing into your terminal/desktop, tell Ubuntu's udev system to ignore the keyboard input event (event*) from 1a2c:4984 while keeping hidraw open for our Python script:

```bash
echo 'SUBSYSTEM=="input", ATTRS{idVendor}=="1a2c", ATTRS{idProduct}=="4984", ENV{LIBINPUT_IGNORE_DEVICE}="1"' | sudo tee /etc/udev/rules.d/99-mt660-ignore-kbd.rules
sudo udevadm control --reload-rules && sudo udevadm trigger
```

This rule is already included in 99-mt660-cooler.rules 
