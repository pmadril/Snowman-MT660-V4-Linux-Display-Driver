#!/usr/bin/env bash
set -euo pipefail

# Snowman MT660-V4 Linux Display Driver Installer
# Usage: sudo ./install.sh [--uninstall]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ $EUID -ne 0 ]]; then
    echo "Error: Please run this script with sudo (e.g., sudo ./install.sh)"
    exit 1
fi

if [[ "${1:-}" == "--uninstall" ]]; then
    echo "Uninstalling Snowman MT660-V4 Display Driver..."
    systemctl disable --now mt660-display.service 2>/dev/null || true
    rm -f /etc/systemd/system/mt660-display.service
    rm -f /usr/lib/systemd/system-sleep/mt660-cooler
    rm -f /etc/udev/rules.d/99-mt660-cooler.rules
    rm -f /usr/local/bin/mt660_display.py
    rm -f /usr/local/bin/mt660_toggle.py
    rm -f /usr/local/bin/mt660_off.py
    rm -f /etc/mt660-display.json
    systemctl daemon-reload
    udevadm control --reload-rules && udevadm trigger
    echo "Uninstallation complete."
    exit 0
fi

for file in mt660_display.py mt660_toggle.py mt660_off.py; do
    if [[ ! -f "$SCRIPT_DIR/$file" ]]; then
        echo "Error: $file not found in $SCRIPT_DIR"
        exit 1
    fi
done

echo "=== 1. Installing system dependencies ==="
apt-get update -qq
apt-get install -y python3-hid python3-psutil usbutils

echo "=== 2. Installing udev rules and ignore input kbd ==="
cat << 'EOF' > /etc/udev/rules.d/99-mt660-cooler.rules
SUBSYSTEM=="hidraw", ATTRS{idVendor}=="1a2c", ATTRS{idProduct}=="4984", MODE="0666"
ACTION=="add", SUBSYSTEM=="usb", ATTRS{idVendor}=="1a2c", ATTRS{idProduct}=="4984", TEST=="power/wakeup", ATTR{power/wakeup}="disabled"
ACTION=="add", SUBSYSTEM=="input", ATTRS{idVendor}=="1a2c", ATTRS{idProduct}=="4984", ENV{LIBINPUT_IGNORE_DEVICE}="1"
EOF
udevadm control --reload-rules && udevadm trigger

echo "=== 3. Creating configuration file (/etc/mt660-display.json) ==="
if [[ ! -f /etc/mt660-display.json ]]; then
    echo '{"fahrenheit": false, "percent": false, "source": "cpu"}' > /etc/mt660-display.json
fi
chmod 666 /etc/mt660-display.json

echo "=== 4. Installing Python scripts to /usr/local/bin ==="
install -m 755 "$SCRIPT_DIR/mt660_display.py" /usr/local/bin/mt660_display.py
install -m 755 "$SCRIPT_DIR/mt660_toggle.py" /usr/local/bin/mt660_toggle.py
install -m 755 "$SCRIPT_DIR/mt660_off.py" /usr/local/bin/mt660_off.py

echo "=== 5. Installing systemd service and sleep hook ==="

cat << 'EOF' > /etc/systemd/system/mt660-display.service
[Unit]
Description=Snowman MT660-V4 Cooler Display Daemon
After=multi-user.target

[Service]
ExecStart=/usr/bin/python3 /usr/local/bin/mt660_display.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

cat << 'EOF' > /usr/lib/systemd/system-sleep/mt660-cooler
#!/bin/sh
case "$1" in
  pre)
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

chmod +x /usr/lib/systemd/system-sleep/mt660-cooler

echo "=== 6. Starting service ==="
/usr/bin/usbreset 1a2c:4984 2>/dev/null || true
systemctl daemon-reload
systemctl enable --now mt660-display.service

echo "=== Installation complete! ==="
