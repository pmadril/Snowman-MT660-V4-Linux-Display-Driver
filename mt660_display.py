#!/usr/bin/env python3
import hid
import json
import psutil
import subprocess
import time

VID = 0x1a2c
PID = 0x4984
RAPL_PATH = "/sys/class/powercap/intel-rapl/intel-rapl:0/energy_uj"
CONFIG_PATH = "/etc/mt660-display.json"

def load_config():
    try:
        with open(CONFIG_PATH, "r") as f:
            data = json.load(f)
            return (
                bool(data.get("fahrenheit", False)),
                bool(data.get("percent", False)),
                str(data.get("source", "cpu")),
            )
    except Exception:
        return False, False, "cpu"

def get_cpu_temp(use_fahrenheit):
    temps = psutil.sensors_temperatures()
    for name in ('coretemp', 'k10temp', 'zenpower', 'dell_smm', 'acpitz'):
        if name in temps and temps[name]:
            val = temps[name][0].current
            if use_fahrenheit:
                val = val * 9 / 5 + 32
            return min(199, max(0, int(round(val))))
    return 0

def get_gpu_metrics(use_fahrenheit, use_percent):
    try:
        out = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=temperature.gpu,power.draw,utilization.gpu",
                "--format=csv,noheader,nounits",
            ],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=1,
        ).strip().splitlines()[0]

        temp_str, power_str, util_str = [x.strip() for x in out.split(",")]
        temp = float(temp_str)
        if use_fahrenheit:
            temp = temp * 9 / 5 + 32
        temp_int = min(199, max(0, int(round(temp))))

        if use_percent:
            second_int = min(100, max(0, int(round(float(util_str)))))
        else:
            second_int = min(199, max(0, int(round(float(power_str)))))

        return temp_int, second_int
    except Exception:
        return 0, 0

def read_energy_uj():
    try:
        with open(RAPL_PATH, "r") as f:
            return int(f.read().strip())
    except Exception:
        return None

def open_interface_zero():
    for dev in hid.enumerate(VID, PID):
        if dev["interface_number"] == 0:
            d = hid.device()
            d.open_path(dev["path"])
            return d
    d = hid.device()
    d.open(VID, PID)
    return d

def main():
    d = open_interface_zero()
    last_energy = read_energy_uj()
    last_time = time.monotonic()
    psutil.cpu_percent(interval=None)

    try:
        while True:
            time.sleep(1)
            use_f, use_pct, source = load_config()
            unit_flags = (0x01 if use_f else 0x00) | (0x10 if use_pct else 0x00)

            if source == "hybrid":
                # Top row = CPU Temp, Bottom row = GPU Temp
                temp = get_cpu_temp(use_f)
                second_val, _ = get_gpu_metrics(use_f, use_pct)
            elif source == "gpu":
                # Top row = GPU Temp, Bottom row = GPU Watts or %
                temp, second_val = get_gpu_metrics(use_f, use_pct)
            else:
                # Top row = CPU Temp, Bottom row = CPU Watts or %
                temp = get_cpu_temp(use_f)
                if use_pct:
                    second_val = min(100, max(0, int(round(psutil.cpu_percent(interval=None)))))
                else:
                    second_val = 0
                    now_energy = read_energy_uj()
                    now_time = time.monotonic()
                    if last_energy is not None and now_energy is not None:
                        dt = now_time - last_time
                        if dt > 0 and now_energy >= last_energy:
                            second_val = min(199, int(round((now_energy - last_energy) / 1_000_000 / dt)))
                    last_energy, last_time = now_energy, now_time

            t_hundreds = temp // 100
            t_tens, t_ones = divmod(temp % 100, 10)

            s_hundreds = second_val // 100
            s_tens, s_ones = divmod(second_val % 100, 10)

            payload = [
                0x07,
                t_hundreds,
                t_tens,
                t_ones,
                unit_flags,
                s_hundreds,
                s_tens,
                s_ones
            ] + [0x00] * 56

            res = d.write(payload)
            if res < 0:
                d.close()
                subprocess.run(["/usr/bin/usbreset", f"{VID:04x}:{PID:04x}"], check=False)
                time.sleep(1)
                d = open_interface_zero()
    except KeyboardInterrupt:
        pass
    finally:
        d.close()

if __name__ == "__main__":
    main()
