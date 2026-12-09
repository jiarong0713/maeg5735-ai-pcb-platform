"""Generate a realistic 3,000-component catalog across 24 professional hardware categories (125 parts/category)."""
from __future__ import annotations

import os
import numpy as np
import pandas as pd


FAMILIES = {
    "MCU": [
        ("STM32F103", "ST", 3.3, 14.0, 95.0, 10.0, 10.0, "SPI/I2C/UART/CAN", "Digital", 76),
        ("STM32F407", "ST", 3.3, 28.0, 165.0, 14.0, 14.0, "SPI/I2C/CAN/ETH", "Digital", 88),
        ("STM32G071", "ST", 3.3, 9.5, 42.0, 7.0, 7.0, "SPI/I2C/UART/USB", "Digital", 74),
        ("STM32H743", "ST", 3.3, 52.0, 310.0, 16.0, 16.0, "SPI/CAN/ETH/USB", "Digital", 96),
        ("ESP32-S3", "Espressif", 3.3, 18.0, 180.0, 18.0, 18.0, "WiFi/BLE/SPI/USB", "RF_Digital", 87),
        ("nRF52840", "Nordic", 3.3, 24.0, 28.0, 7.0, 7.0, "BLE/SPI/I2C/USB", "RF_Digital", 85),
        ("GD32F303", "GigaDevice", 3.3, 11.0, 92.0, 10.0, 10.0, "SPI/I2C/CAN/UART", "Digital", 75),
        ("RP2040", "RaspberryPi", 3.3, 8.0, 68.0, 7.0, 7.0, "SPI/I2C/UART/USB", "Digital", 78),
    ],
    "FPGA_SoC": [
        ("ICE40UP5K", "Lattice", 3.3, 38.0, 120.0, 7.0, 7.0, "SPI/I2C/LVDS", "Digital", 84),
        ("GW1N-LV9", "Gowin", 3.3, 32.0, 160.0, 10.0, 10.0, "SPI/LVDS/MIPI", "Digital", 83),
        ("XC7A35T", "AMD-Xilinx", 3.3, 145.0, 480.0, 17.0, 17.0, "PCIe/SPI/LVDS", "Digital", 95),
        ("RK3566", "Rockchip", 3.3, 95.0, 820.0, 19.0, 19.0, "MIPI/USB/ETH/SPI", "Digital", 96),
        ("iMX8M-Mini", "NXP", 3.3, 165.0, 760.0, 14.0, 14.0, "ETH/USB/MIPI/I2C", "Digital", 95),
    ],
    "DSP_AI": [
        ("TMS320F28379D", "TI", 3.3, 72.0, 380.0, 16.0, 16.0, "PWM/ADC/CAN/SPI", "Digital", 94),
        ("K210-NPU", "Canaan", 3.3, 42.0, 320.0, 16.0, 16.0, "DVP/I2S/SPI/UART", "Digital", 89),
        ("HX6537-AI", "Himax", 3.3, 28.0, 65.0, 9.0, 9.0, "MIPI/SPI/I2C", "Digital", 86),
        ("ADSP-21489", "ADI", 3.3, 88.0, 410.0, 14.0, 14.0, "I2S/SPI/SPORT", "Digital", 92),
        ("AX620A", "Axera", 3.3, 82.0, 650.0, 15.0, 15.0, "MIPI/ETH/USB/SPI", "Digital", 95),
    ],
    "Memory_Flash": [
        ("W25Q128JV", "Winbond", 3.3, 5.2, 24.0, 5.3, 5.3, "QSPI/SPI", "Digital", 84),
        ("W25Q256JV", "Winbond", 3.3, 8.5, 28.0, 6.0, 5.0, "QSPI/SPI", "Digital", 88),
        ("AT24C256", "Microchip", 3.3, 2.8, 3.5, 4.9, 3.9, "I2C", "Digital", 76),
        ("MB85RC256V", "Fujitsu", 3.3, 18.0, 5.0, 4.9, 3.9, "I2C", "Digital", 93),
        ("KLM8G1GETF", "Samsung", 3.3, 24.0, 85.0, 11.5, 13.0, "eMMC/SDIO", "Digital", 92),
    ],
    "Memory_RAM": [
        ("APS6404L", "APMemory", 3.3, 6.5, 32.0, 4.9, 3.9, "QSPI/PSRAM", "Digital", 84),
        ("IS42S16160J", "ISSI", 3.3, 18.0, 145.0, 10.2, 22.2, "SDRAM", "Digital", 88),
        ("W9825G6KH", "Winbond", 3.3, 14.5, 130.0, 10.2, 22.2, "SDRAM", "Digital", 87),
        ("IS62WV51216", "ISSI", 3.3, 22.0, 55.0, 10.0, 18.4, "SRAM", "Digital", 89),
        ("MT41K256M16", "Micron", 1.8, 32.0, 260.0, 9.0, 13.5, "DDR3L", "Digital", 95),
    ],
    "Clock_Timing": [
        ("DS3231SN", "ADI-Maxim", 3.3, 19.0, 0.8, 10.3, 7.5, "I2C/SQW", "Digital", 95),
        ("PCF8563T", "NXP", 3.3, 3.2, 0.25, 4.9, 3.9, "I2C", "Digital", 79),
        ("RX8025T", "Epson", 3.3, 8.5, 0.4, 5.0, 3.2, "I2C", "Digital", 91),
        ("Si5351A", "Skyworks", 3.3, 11.0, 22.0, 3.0, 3.0, "I2C/CLK", "Digital", 90),
        ("TG2016SMN", "Epson", 3.3, 6.8, 4.5, 2.0, 1.6, "TCXO/CLK", "Digital", 92),
    ],
    "DCDC_BuckBoost": [
        ("TPS54302", "TI", 3.3, 7.2, 48.0, 2.9, 2.8, "PWR/BUCK", "Power", 88),
        ("MP2315GJ", "MPS", 3.3, 5.0, 42.0, 2.9, 2.8, "PWR/BUCK", "Power", 84),
        ("LM2596S", "TI", 5.0, 4.2, 95.0, 10.0, 9.0, "PWR/BUCK", "Power", 75),
        ("TPS63070", "TI", 3.3, 14.5, 36.0, 3.0, 2.5, "PWR/BUCK-BOOST", "Power", 93),
        ("XL4015E1", "XLSEMI", 5.0, 4.8, 120.0, 10.0, 9.0, "PWR/BUCK", "Power", 78),
    ],
    "LDO_Regulator": [
        ("AMS1117-3.3", "AMS", 3.3, 1.2, 65.0, 6.5, 3.5, "PWR/LDO", "Power", 72),
        ("XC6206P332", "Torex", 3.3, 0.9, 14.0, 2.9, 1.6, "PWR/LDO", "Power", 76),
        ("TPS7A2033", "TI", 3.3, 4.8, 11.0, 2.9, 2.8, "PWR/LDO", "Power", 94),
        ("RT9013-33", "Richtek", 3.3, 1.8, 18.0, 2.9, 2.8, "PWR/LDO", "Power", 83),
        ("LT3045EDD", "ADI", 3.3, 28.0, 15.0, 3.0, 3.0, "PWR/LDO", "Power", 98),
    ],
    "PMIC_BMS": [
        ("BQ25895", "TI", 5.0, 16.5, 48.0, 4.0, 4.0, "I2C/PWR/USB", "Power", 94),
        ("TP4056", "NanJingTop", 5.0, 1.8, 55.0, 4.9, 3.9, "PWR/CHG", "Power", 75),
        ("IP5306", "Injoinic", 5.0, 3.5, 62.0, 4.9, 3.9, "I2C/PWR", "Power", 82),
        ("BQ76940", "TI", 3.3, 28.0, 42.0, 11.0, 6.4, "I2C/BMS", "Power", 95),
        ("MAX17048", "ADI-Maxim", 3.3, 9.8, 0.3, 2.0, 2.0, "I2C/GAUGE", "Power", 93),
    ],
    "Power_MOSFET": [
        ("AO3400A", "AOS", 3.3, 0.9, 18.0, 2.9, 1.6, "PWM/GATE", "Power_High", 79),
        ("IRLZ44N", "Infineon", 5.0, 5.5, 110.0, 10.0, 9.0, "PWM/GATE", "Power_High", 85),
        ("CSD18532Q5B", "TI", 5.0, 8.8, 75.0, 5.0, 6.0, "PWM/GATE", "Power_High", 93),
        ("BSC010N04LS", "Infineon", 5.0, 11.5, 65.0, 5.1, 6.1, "PWM/GATE", "Power_High", 95),
        ("EPC2045-GaN", "EPC", 5.0, 24.0, 42.0, 2.5, 1.5, "PWM/GAN", "Power_High", 97),
    ],
    "ESD_TVS": [
        ("USBLC6-2SC6", "ST", 3.3, 1.4, 0.2, 2.9, 2.8, "ESD/USB", "Protection", 89),
        ("TPD4E05U06", "TI", 3.3, 2.6, 0.1, 2.5, 1.0, "ESD/USB", "Protection", 93),
        ("SMBJ5.0A", "Littelfuse", 5.0, 1.9, 0.3, 4.5, 3.6, "TVS/PWR", "Protection", 87),
        ("PESD2CAN", "Nexperia", 5.0, 2.3, 0.2, 2.9, 1.6, "ESD/CAN", "Protection", 92),
        ("TPS25921A", "TI", 5.0, 7.5, 8.0, 4.9, 3.9, "EFUSE/PWR", "Protection", 94),
    ],
    "Digital_Isolator": [
        ("ADuM1201", "ADI", 3.3, 14.5, 18.0, 4.9, 3.9, "ISO/UART/SPI", "Protection", 94),
        ("ISO7741", "TI", 3.3, 16.8, 22.0, 10.3, 7.5, "ISO/SPI", "Protection", 95),
        ("CA-IS3741HW", "Chipanalog", 3.3, 8.2, 19.0, 10.3, 7.5, "ISO/SPI", "Protection", 90),
        ("NSI8241W1", "Novosense", 3.3, 9.5, 20.0, 10.3, 7.5, "ISO/SPI", "Protection", 91),
        ("TLP291-4", "Toshiba", 3.3, 4.5, 16.0, 10.3, 4.5, "OPTO/GPIO", "Protection", 84),
    ],
    "IMU_Motion": [
        ("MPU6050", "TDK", 3.3, 9.5, 12.0, 4.0, 4.0, "I2C", "Analog_Sensor", 80),
        ("BMI270", "Bosch", 3.3, 14.5, 3.2, 3.0, 2.5, "I2C/SPI", "Analog_Sensor", 92),
        ("ICM-42688-P", "TDK", 3.3, 18.5, 4.5, 3.0, 2.5, "SPI/I2C", "Analog_Sensor", 96),
        ("LSM6DSO", "ST", 3.3, 15.0, 3.8, 3.0, 2.5, "SPI/I2C", "Analog_Sensor", 93),
        ("VL53L1X", "ST", 3.3, 19.5, 28.0, 4.9, 2.5, "I2C/TOF", "Analog_Sensor", 91),
    ],
    "Env_Sensor": [
        ("SHT40-AD1B", "Sensirion", 3.3, 8.8, 0.8, 1.5, 1.5, "I2C", "Analog_Sensor", 92),
        ("BME280", "Bosch", 3.3, 14.2, 1.4, 2.5, 2.5, "I2C/SPI", "Analog_Sensor", 91),
        ("BMP390", "Bosch", 3.3, 11.5, 1.1, 2.0, 2.0, "I2C/SPI", "Analog_Sensor", 93),
        ("SGP40", "Sensirion", 3.3, 21.0, 12.0, 2.4, 2.4, "I2C/GAS", "Analog_Sensor", 90),
        ("TMP117", "TI", 3.3, 15.5, 0.3, 2.0, 2.0, "I2C", "Analog_Sensor", 96),
    ],
    "ADC_DAC": [
        ("ADS1115", "TI", 3.3, 13.5, 1.8, 3.0, 3.0, "I2C/ADC", "Analog_Sensor", 90),
        ("ADS1256", "TI", 5.0, 42.0, 38.0, 9.7, 6.4, "SPI/ADC", "Analog_Sensor", 96),
        ("AD7606B", "ADI", 5.0, 68.0, 110.0, 12.0, 12.0, "SPI/ADC", "Analog_Sensor", 97),
        ("MCP4725", "Microchip", 3.3, 5.5, 1.5, 2.9, 2.8, "I2C/DAC", "Analog_Sensor", 82),
        ("DAC8563", "TI", 3.3, 28.0, 8.5, 3.0, 3.0, "SPI/DAC", "Analog_Sensor", 94),
    ],
    "OpAmp_AFE": [
        ("INA240A1", "TI", 3.3, 14.5, 9.5, 4.9, 3.9, "ADC/INA", "Analog_Sensor", 95),
        ("INA226", "TI", 3.3, 11.0, 1.8, 3.0, 3.0, "I2C/INA", "Analog_Sensor", 93),
        ("OPA2376", "TI", 3.3, 12.0, 4.2, 4.9, 3.9, "ANALOG/OPAMP", "Analog_Sensor", 92),
        ("AD8605", "ADI", 3.3, 10.5, 3.8, 2.9, 2.8, "ANALOG/OPAMP", "Analog_Sensor", 91),
        ("LM358B", "TI", 5.0, 1.2, 5.5, 4.9, 3.9, "ANALOG/OPAMP", "Analog_Sensor", 74),
    ],
    "Motor_Driver": [
        ("DRV8316", "TI", 5.0, 26.0, 320.0, 7.0, 7.0, "PWM/SPI", "Power_High", 94),
        ("DRV8833", "TI", 3.3, 6.5, 160.0, 5.0, 4.4, "PWM/HBRIDGE", "Power_High", 83),
        ("TMC2209", "ADI-Trinamic", 5.0, 19.5, 290.0, 5.0, 5.0, "UART/STEP", "Power_High", 95),
        ("L6234D", "ST", 5.0, 18.0, 360.0, 12.8, 7.5, "PWM/BLDC", "Power_High", 84),
        ("TB6612FNG", "Toshiba", 3.3, 7.8, 180.0, 8.6, 4.4, "PWM/HBRIDGE", "Power_High", 84),
    ],
    "Relay_Switch": [
        ("TPS22918", "TI", 3.3, 3.2, 6.0, 2.9, 2.8, "GPIO/LOADSW", "Power", 88),
        ("AQY212EH", "Panasonic", 3.3, 11.5, 18.0, 6.4, 4.8, "GPIO/SSR", "Power_High", 92),
        ("G3VM-61G1", "Omron", 3.3, 9.8, 15.0, 4.4, 3.9, "GPIO/SSR", "Power_High", 91),
        ("BTS7008-2EPA", "Infineon", 5.0, 18.5, 45.0, 9.9, 6.0, "GPIO/PROFET", "Power_High", 95),
        ("VNQ7050AJ", "ST", 5.0, 16.0, 40.0, 6.0, 4.9, "GPIO/HSD", "Power_High", 93),
    ],
    "RF_WiFi_BLE": [
        ("ESP-WROOM-32", "Espressif", 3.3, 16.5, 220.0, 18.0, 25.5, "WiFi/BLE/UART", "RF", 88),
        ("nRF5340-Mod", "Nordic", 3.3, 34.0, 32.0, 10.0, 10.0, "BLE/SPI/UART", "RF", 93),
        ("CYW43439", "Infineon", 3.3, 24.0, 165.0, 12.0, 12.0, "WiFi/BLE/SDIO", "RF", 91),
        ("CC2652R", "TI", 3.3, 21.0, 38.0, 7.0, 7.0, "Zigbee/BLE/SPI", "RF", 90),
        ("BL602-Mod", "Bouffalo", 3.3, 9.5, 145.0, 15.0, 18.0, "WiFi/BLE/UART", "RF", 82),
    ],
    "RF_LPWAN_GNSS": [
        ("SX1262", "Semtech", 3.3, 24.0, 88.0, 4.0, 4.0, "SPI/LoRa", "RF", 94),
        ("SX1278", "Semtech", 3.3, 16.5, 110.0, 6.0, 6.0, "SPI/LoRa", "RF", 87),
        ("EC200U-CN", "Quectel", 3.3, 46.0, 390.0, 28.0, 32.0, "UART/USB/4G", "RF", 92),
        ("MAX-M10S", "u-blox", 3.3, 52.0, 26.0, 9.7, 10.1, "UART/I2C/GNSS", "RF", 95),
        ("DW3110", "Qorvo", 3.3, 36.0, 95.0, 6.0, 6.0, "SPI/UWB", "RF", 93),
    ],
    "Industrial_Bus": [
        ("TJA1051T", "NXP", 5.0, 5.2, 32.0, 4.9, 3.9, "CAN", "Digital", 91),
        ("SN65HVD230", "TI", 3.3, 6.8, 22.0, 4.9, 3.9, "CAN", "Digital", 90),
        ("MAX3485ESA", "ADI-Maxim", 3.3, 6.2, 26.0, 4.9, 3.9, "RS485", "Digital", 89),
        ("SIT3088E", "Sitcores", 3.3, 2.8, 24.0, 4.9, 3.9, "RS485", "Digital", 84),
        ("MCP2518FD", "Microchip", 3.3, 14.5, 28.0, 4.4, 4.4, "SPI/CAN-FD", "Digital", 94),
    ],
    "USB_Ethernet": [
        ("CH340C", "WCH", 3.3, 3.2, 16.0, 9.9, 3.9, "USB/UART", "Digital", 82),
        ("CP2102N", "SiliconLabs", 3.3, 9.8, 18.0, 5.0, 5.0, "USB/UART", "Digital", 91),
        ("LAN8720A", "Microchip", 3.3, 9.2, 85.0, 4.0, 4.0, "ETH/RMII", "Digital", 90),
        ("W5500", "WIZnet", 3.3, 14.8, 132.0, 7.0, 7.0, "SPI/ETH", "Digital", 92),
        ("TUSB320LAI", "TI", 3.3, 8.5, 5.0, 1.6, 1.6, "USB-C/I2C", "Connector", 93),
    ],
    "Audio_Video": [
        ("ES8311", "Everest", 3.3, 7.5, 24.0, 4.0, 4.0, "I2S/I2C", "Analog_Sensor", 90),
        ("MAX98357A", "ADI-Maxim", 3.3, 9.5, 45.0, 3.0, 3.0, "I2S/AMP", "Analog_Sensor", 91),
        ("INMP441", "TDK", 3.3, 6.5, 4.8, 4.7, 3.8, "I2S/MIC", "Analog_Sensor", 88),
        ("OV2640", "OmniVision", 3.3, 14.0, 125.0, 8.0, 8.0, "DVP/I2C", "Analog_Sensor", 84),
        ("IMX219", "Sony", 3.3, 45.0, 195.0, 8.5, 8.5, "MIPI-CSI/I2C", "Analog_Sensor", 95),
    ],
    "Display_HMI": [
        ("SSD1306-096", "Solomon", 3.3, 12.0, 45.0, 27.0, 19.0, "I2C/SPI/OLED", "Connector", 85),
        ("ST7789-IPS", "Sitronix", 3.3, 22.0, 95.0, 24.0, 28.0, "SPI/LCD", "Connector", 90),
        ("GT911-Touch", "Goodix", 3.3, 6.8, 15.0, 4.0, 4.0, "I2C/TOUCH", "Connector", 88),
        ("USB-C-16P", "HRO", 5.0, 2.2, 0.5, 9.0, 7.5, "USB-C", "Connector", 86),
        ("SWD-10P", "Samtec", 3.3, 3.8, 0.2, 8.0, 5.5, "SWD/JTAG", "Connector", 89),
    ],
}

VARIANTS = [
    ("-A", 0.90, 0.92, -40, 85, 0),
    ("-B", 1.00, 1.00, -40, 85, 2),
    ("-LP", 1.12, 0.76, -40, 85, 3),
    ("-IND", 1.24, 1.02, -40, 105, 5),
    ("-AUTO", 1.48, 1.04, -40, 125, 7),
]


def generate_catalog(output_path: str, total_parts: int = 3000, seed: int = 5735) -> pd.DataFrame:
    """Generate exact total_parts (3,000) across 24 professional categories (125 parts per category)."""
    rng = np.random.default_rng(seed)
    rows: list[dict] = []
    cats = list(FAMILIES.keys())
    base_per_cat = total_parts // len(cats)
    remainder = total_parts % len(cats)
    pid = 1

    for c_idx, cat in enumerate(cats):
        target_n = base_per_cat + (1 if c_idx < remainder else 0)
        fams = FAMILIES[cat]
        for k in range(target_n):
            fam = fams[k % len(fams)]
            var = VARIANTS[(k // len(fams)) % len(VARIANTS)]
            batch = (k // (len(fams) * len(VARIANTS))) + 1
            base_mpn, mfr, volt, base_price, base_pwr, w, h, iface, zone, base_perf = fam
            vsuf, p_mult, pw_mult, tmin, tmax, perf_bonus = var

            jitter_p = float(rng.uniform(0.92, 1.12))
            jitter_pw = float(rng.uniform(0.90, 1.12))
            price = round(max(0.5, base_price * p_mult * jitter_p), 2)
            power = round(max(0.1, base_pwr * pw_mult * jitter_pw), 2)
            area = round(w * h, 2)
            thermal_mw = round(power * (0.72 if zone in ("Power", "Power_High") else 0.48), 2)

            emi_emit = 0.85 if zone in ("Power_High", "RF") else (0.65 if zone in ("Power", "RF_Digital") else 0.35)
            emi_sens = 0.88 if zone in ("Analog_Sensor", "RF") else (0.55 if zone == "Digital" else 0.25)
            perf = int(np.clip(base_perf + perf_bonus + int(rng.integers(-3, 4)), 60, 99))

            mpn = f"{base_mpn}{vsuf}{'' if batch == 1 else f'-R{batch}'}"
            rows.append({
                "id": f"CMP-{pid:04d}",
                "category": cat,
                "mpn": mpn,
                "manufacturer": mfr,
                "voltage_v": volt,
                "price_hkd": price,
                "power_mw": power,
                "width_mm": w,
                "height_mm": h,
                "area_mm2": area,
                "interface": iface,
                "emi_zone": zone,
                "thermal_mw": thermal_mw,
                "emi_emit": round(emi_emit, 2),
                "emi_sens": round(emi_sens, 2),
                "temp_min_c": tmin,
                "temp_max_c": tmax,
                "perf_score": perf,
            })
            pid += 1

    df = pd.DataFrame(rows)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    return df


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "components_3000.csv")
    df_out = generate_catalog(out, total_parts=3000)
    print(f"Generated {len(df_out)} components across {df_out['category'].nunique()} categories -> {out}")
