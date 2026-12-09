"""Self-Contained Local Natural-Language Hardware Requirement Parser (24 Categories, Zero External API)."""
from __future__ import annotations

import re

VALID_CATEGORIES = [
    "MCU", "FPGA_SoC", "DSP_AI", "Memory_Flash", "Memory_RAM", "Clock_Timing",
    "DCDC_BuckBoost", "LDO_Regulator", "PMIC_BMS", "Power_MOSFET", "ESD_TVS", "Digital_Isolator",
    "IMU_Motion", "Env_Sensor", "ADC_DAC", "OpAmp_AFE", "Motor_Driver", "Relay_Switch",
    "RF_WiFi_BLE", "RF_LPWAN_GNSS", "Industrial_Bus", "USB_Ethernet", "Audio_Video", "Display_HMI",
]


def parse_hardware_requirement(prompt: str, lang: str = "zh_CN") -> dict:
    """Parse trilingual natural-language hardware requirements across 24 professional hardware categories."""
    text = prompt.lower()
    modules: set[str] = set()

    rules = [
        ("MCU", ["mcu", "stm32", "esp32", "nrf", "microcontroller", "controller", "主控", "单片机", "單晶片", "控制板", "节点", "節點"]),
        ("FPGA_SoC", ["fpga", "soc", "xilinx", "lattice", "rk", "linux", "视觉", "視覺", "边缘", "邊緣"]),
        ("DSP_AI", ["dsp", "npu", "ai", "inference", "neural", "算力", "人工智能", "神经网络"]),
        ("Memory_Flash", ["flash", "nor", "eeprom", "fram", "sd", "storage", "logger", "存储", "儲存", "记录", "記錄"]),
        ("Memory_RAM", ["psram", "sdram", "ddr", "sram", "ram", "内存", "記憶體", "缓存"]),
        ("Clock_Timing", ["rtc", "clock", "crystal", "xtal", "tcxo", "timing", "时钟", "時脈", "晶振", "计时", "計時"]),
        ("DCDC_BuckBoost", ["dc-dc", "dcdc", "buck", "boost", "switch", "电源", "電源", "降压", "升压"]),
        ("LDO_Regulator", ["ldo", "low noise", "linear", "低噪", "稳压", "穩壓"]),
        ("PMIC_BMS", ["battery", "bms", "lipo", "lithium", "charger", "pmic", "电池", "電池", "锂电", "鋰電", "充电", "充電"]),
        ("Power_MOSFET", ["mosfet", "mos", "gan", "sic", "igbt", "功率", "开关管"]),
        ("ESD_TVS", ["esd", "tvs", "surge", "protect", "efuse", "industrial", "outdoor", "automotive", "防护", "防護", "保护", "保護", "防静电", "防靜電", "浪涌", "突波", "工业", "工業", "车规", "車規"]),
        ("Digital_Isolator", ["isolat", "opto", "galvanic", "隔离", "隔離", "光耦"]),
        ("IMU_Motion", ["imu", "accel", "gyro", "tof", "lidar", "motion", "wearable", "惯性", "慣性", "陀螺", "测距", "姿态", "手环", "手環"]),
        ("Env_Sensor", ["temp", "humid", "pressure", "gas", "co2", "env", "sensor", "温湿度", "溫濕度", "气压", "環境", "环境", "传感", "感測"]),
        ("ADC_DAC", ["adc", "dac", "converter", "sampling", "daq", "24-bit", "数模", "模数", "采样", "採樣", "采集", "採集"]),
        ("OpAmp_AFE", ["opamp", "ina", "afe", "amplifier", "current sense", "precision", "运放", "運放", "检流", "檢流", "模拟前端", "精密"]),
        ("Motor_Driver", ["motor", "bldc", "foc", "stepper", "servo", "driver", "robot", "电机", "馬達", "步进", "步進", "舵机", "驱动", "驅動"]),
        ("Relay_Switch", ["relay", "ssr", "load switch", "继电器", "繼電器", "负载开关"]),
        ("RF_WiFi_BLE", ["wifi", "wi-fi", "ble", "bluetooth", "zigbee", "thread", "无线", "無線", "蓝牙", "藍牙"]),
        ("RF_LPWAN_GNSS", ["lora", "4g", "lte", "nb-iot", "gps", "gnss", "uwb", "tracker", "定位", "远距", "追踪", "追蹤"]),
        ("Industrial_Bus", ["can", "rs485", "rs-485", "modbus", "profibus", "工业总线", "工業匯流排"]),
        ("USB_Ethernet", ["usb", "type-c", "usb-c", "ethernet", "eth", "rj45", "网口", "網口", "以太网", "乙太網"]),
        ("Audio_Video", ["audio", "codec", "mic", "speaker", "i2s", "camera", "video", "csi", "音频", "音訊", "摄像头", "攝影機", "视频", "視訊"]),
        ("Display_HMI", ["oled", "lcd", "screen", "display", "touch", "hmi", "显示", "顯示", "屏幕", "螢幕", "触控", "觸控"]),
    ]
    for cat, kws in rules:
        if any(kw in text for kw in kws):
            modules.add(cat)

    if not (modules & {"MCU", "FPGA_SoC", "DSP_AI"}):
        modules.add("MCU")
    if not (modules & {"DCDC_BuckBoost", "LDO_Regulator", "PMIC_BMS"}):
        modules.add("DCDC_BuckBoost")
    if len(modules) <= 2:
        modules.update(["Env_Sensor", "ESD_TVS"])

    goal = "balanced"
    max_power = 450
    ambient_temp = 35
    board_w, board_h = 85, 65

    if any(k in text for k in ["compact", "mini", "small", "wearable", "紧凑", "緊湊", "小巧", "迷你", "穿戴", "手环", "手環"]):
        goal = "compact"
        board_w, board_h = 55, 42
        max_power = 260
    elif any(k in text for k in ["low power", "battery", "sleep", "低功耗", "电池", "電池", "续航", "續航", "省电", "省電"]):
        goal = "power"
        max_power = 260
    elif any(k in text for k in ["cheap", "low cost", "budget", "低成本", "便宜", "省钱", "省錢"]):
        goal = "cost"
    elif any(k in text for k in ["industrial", "reliable", "automotive", "high temp", "isolated", "precision", "工业", "工業", "可靠", "稳定", "穩定", "高温", "高溫", "车规", "車規", "隔离", "隔離", "精密"]):
        goal = "reliability"
        ambient_temp = 65

    if modules & {"Motor_Driver", "FPGA_SoC", "DSP_AI"}:
        max_power = max(max_power, 1100)
        board_w, board_h = max(board_w, 95), max(board_h, 75)

    dim_m = re.search(r"(\d{2,3})\s*[xX×*]\s*(\d{2,3})", text)
    if dim_m:
        board_w = max(40, min(180, int(dim_m.group(1))))
        board_h = max(30, min(150, int(dim_m.group(2))))

    mw_m = re.search(r"(\d{2,4})\s*mw", text)
    if mw_m:
        max_power = max(50, min(2000, int(mw_m.group(1))))

    temp_m = re.search(r"(-?\d{1,2})\s*(?:°c|℃|c(?![a-z])|度)", text)
    if temp_m:
        ambient_temp = max(-20, min(85, int(temp_m.group(1))))

    ordered_mods = [c for c in VALID_CATEGORIES if c in modules]
    return {
        "modules": ordered_mods,
        "goal": goal,
        "max_power_mw": max_power,
        "ambient_temp_c": ambient_temp,
        "board_w_mm": board_w,
        "board_h_mm": board_h,
    }
