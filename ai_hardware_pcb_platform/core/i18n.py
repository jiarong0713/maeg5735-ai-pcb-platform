"""Trilingual UI dictionary: English (en), Simplified Chinese (zh_CN), Traditional Chinese (zh_TW)."""

LANG_OPTIONS = {
    "English": "en",
    "简体中文": "zh_CN",
    "繁體中文": "zh_TW",
}

# 24 professional engineering categories in 4x6 LCSC/DigiKey-style shelves
LCSC_SHELVES = [
    {
        "key": "compute",
        "en": "Compute, Memory & Clock",
        "zh_CN": "主控、存储与时钟",
        "zh_TW": "主控、儲存與時脈",
        "items": ["MCU", "FPGA_SoC", "DSP_AI", "Memory_Flash", "Memory_RAM", "Clock_Timing"],
    },
    {
        "key": "power",
        "en": "Power, BMS & Protection",
        "zh_CN": "电源、电池与防护",
        "zh_TW": "電源、電池與防護",
        "items": ["DCDC_BuckBoost", "LDO_Regulator", "PMIC_BMS", "Power_MOSFET", "ESD_TVS", "Digital_Isolator"],
    },
    {
        "key": "sense",
        "en": "Sensing, Analog & Drive",
        "zh_CN": "传感、模拟与驱动",
        "zh_TW": "感測、類比與驅動",
        "items": ["IMU_Motion", "Env_Sensor", "ADC_DAC", "OpAmp_AFE", "Motor_Driver", "Relay_Switch"],
    },
    {
        "key": "comm",
        "en": "RF, Bus & HMI Interface",
        "zh_CN": "射频、总线与人机交互",
        "zh_TW": "射頻、匯流排與人機互動",
        "items": ["RF_WiFi_BLE", "RF_LPWAN_GNSS", "Industrial_Bus", "USB_Ethernet", "Audio_Video", "Display_HMI"],
    },
]

CATEGORY_LABELS = {
    # Compute, Memory & Clock
    "MCU": {"en": "MCU (ARM / RISC-V)", "zh_CN": "微控制器 (MCU)", "zh_TW": "微控制器 (MCU)"},
    "FPGA_SoC": {"en": "FPGA / Linux SoC", "zh_CN": "FPGA / 嵌入式 SoC", "zh_TW": "FPGA / 嵌入式 SoC"},
    "DSP_AI": {"en": "DSP / Edge NPU", "zh_CN": "DSP / 边缘 AI 加速", "zh_TW": "DSP / 邊緣 AI 加速"},
    "Memory_Flash": {"en": "NOR Flash / EEPROM", "zh_CN": "NOR Flash / EEPROM", "zh_TW": "NOR Flash / EEPROM"},
    "Memory_RAM": {"en": "PSRAM / SDRAM", "zh_CN": "PSRAM / SDRAM 内存", "zh_TW": "PSRAM / SDRAM 記憶體"},
    "Clock_Timing": {"en": "XTAL / TCXO / RTC", "zh_CN": "晶振 / TCXO / RTC", "zh_TW": "晶振 / TCXO / RTC"},
    # Power, BMS & Protection
    "DCDC_BuckBoost": {"en": "DC-DC Buck / Boost", "zh_CN": "DC-DC 开关电源", "zh_TW": "DC-DC 開關電源"},
    "LDO_Regulator": {"en": "Low-Noise LDO", "zh_CN": "低噪稳压器 (LDO)", "zh_TW": "低噪穩壓器 (LDO)"},
    "PMIC_BMS": {"en": "BMS / Li-ion Charger", "zh_CN": "锂电管理 / 充电 IC", "zh_TW": "鋰電管理 / 充電 IC"},
    "Power_MOSFET": {"en": "Power MOSFET / GaN", "zh_CN": "功率 MOSFET / GaN", "zh_TW": "功率 MOSFET / GaN"},
    "ESD_TVS": {"en": "ESD / TVS / eFuse", "zh_CN": "ESD / TVS 浪涌防护", "zh_TW": "ESD / TVS 突波防護"},
    "Digital_Isolator": {"en": "Digital Isolator / Opto", "zh_CN": "数字隔离器 / 光耦", "zh_TW": "數位隔離器 / 光耦"},
    # Sensing, Analog & Drive
    "IMU_Motion": {"en": "IMU / Gyro / ToF", "zh_CN": "惯性传感 (IMU / ToF)", "zh_TW": "慣性感測 (IMU / ToF)"},
    "Env_Sensor": {"en": "Temp / Hum / Gas", "zh_CN": "环境传感 (温湿/气压)", "zh_TW": "環境感測 (溫濕/氣壓)"},
    "ADC_DAC": {"en": "Precision ADC / DAC", "zh_CN": "高精度 ADC / DAC", "zh_TW": "高精度 ADC / DAC"},
    "OpAmp_AFE": {"en": "OpAmp / Current INA", "zh_CN": "精密运放 / 检流 AFE", "zh_TW": "精密運放 / 檢流 AFE"},
    "Motor_Driver": {"en": "BLDC / Stepper Driver", "zh_CN": "电机驱动 (BLDC/步进)", "zh_TW": "馬達驅動 (BLDC/步進)"},
    "Relay_Switch": {"en": "Load Switch / SSR", "zh_CN": "负载开关 / 固态继电器", "zh_TW": "負載開關 / 固態繼電器"},
    # RF, Bus & HMI Interface
    "RF_WiFi_BLE": {"en": "Wi-Fi / BLE / Zigbee", "zh_CN": "短距无线 (WiFi / BLE)", "zh_TW": "短距無線 (WiFi / BLE)"},
    "RF_LPWAN_GNSS": {"en": "LoRa / 4G / GNSS", "zh_CN": "远距无线 (LoRa/4G/GPS)", "zh_TW": "遠距無線 (LoRa/4G/GPS)"},
    "Industrial_Bus": {"en": "CAN / RS485 / Modbus", "zh_CN": "工业总线 (CAN / RS485)", "zh_TW": "工業匯流排 (CAN / RS485)"},
    "USB_Ethernet": {"en": "USB-C / Ethernet PHY", "zh_CN": "高速接口 (USB / 网口)", "zh_TW": "高速介面 (USB / 網口)"},
    "Audio_Video": {"en": "Audio Codec / Camera", "zh_CN": "音视频 (Codec / 镜头)", "zh_TW": "音視訊 (Codec / 鏡頭)"},
    "Display_HMI": {"en": "OLED / Touch / I/O", "zh_CN": "显示与交互 (OLED/触控)", "zh_TW": "顯示與互動 (OLED/觸控)"},
}

PRESET_PROFILES = {
    "balanced": {"en": "Balanced", "zh_CN": "均衡", "zh_TW": "均衡", "weights": (0.30, 0.30, 0.15, 0.25)},
    "cost": {"en": "Cost", "zh_CN": "成本", "zh_TW": "成本", "weights": (0.60, 0.15, 0.10, 0.15)},
    "power": {"en": "Power", "zh_CN": "低耗", "zh_TW": "低耗", "weights": (0.15, 0.60, 0.10, 0.15)},
    "compact": {"en": "Compact", "zh_CN": "紧凑", "zh_TW": "緊湊", "weights": (0.15, 0.20, 0.50, 0.15)},
    "reliability": {"en": "Reliable", "zh_CN": "可靠", "zh_TW": "可靠", "weights": (0.10, 0.15, 0.10, 0.65)},
}

PART_TIER_LABELS = {
    "$": {"en": "$", "zh_CN": "$ 经济", "zh_TW": "$ 經濟"},
    "$$": {"en": "$$", "zh_CN": "$$ 标准", "zh_TW": "$$ 標準"},
    "$$$": {"en": "$$$", "zh_CN": "$$$ 中高", "zh_TW": "$$$ 中高"},
    "$$$$": {"en": "$$$$", "zh_CN": "$$$$ 旗舰", "zh_TW": "$$$$ 旗艦"},
}

EXAMPLE_PROMPTS = {
    "iot": {
        "en": "Battery-powered LoRa temperature sensor with LDO, BMS, RTC clock and ESD protection, 65x45mm",
        "zh_CN": "电池供电的低功耗 LoRa 温湿度节点，带 LDO 稳压、锂电管理、RTC 晶振和防静电保护，65x45mm",
        "zh_TW": "電池供電的低功耗 LoRa 溫濕度節點，帶 LDO 穩壓、鋰電管理、RTC 晶振和防靜電保護，65x45mm",
    },
    "motor": {
        "en": "Industrial BLDC motor controller with DC-DC, CAN bus, digital isolator, power MOSFETs and current INA",
        "zh_CN": "工业级无刷电机控制板，带 DC-DC 电源、CAN 总线、数字隔离、功率 MOSFET 和检流运放",
        "zh_TW": "工業級無刷馬達控制板，帶 DC-DC 電源、CAN 匯流排、數位隔離、功率 MOSFET 和檢流運放",
    },
    "edge": {
        "en": "Edge AI camera node with FPGA/SoC, PSRAM, NOR Flash, audio codec, WiFi and USB-C",
        "zh_CN": "边缘视觉终端，带 FPGA/SoC、PSRAM 内存、Flash 存储、摄像头、WiFi 和 USB-C 接口",
        "zh_TW": "邊緣視覺終端，帶 FPGA/SoC、PSRAM 記憶體、Flash 儲存、攝影機、WiFi 和 USB-C 介面",
    },
    "wearable": {
        "en": "Compact BLE wearable health tracker with MCU, Li-ion BMS, LDO, IMU, OLED display and NOR Flash, 42x35mm",
        "zh_CN": "超紧凑蓝牙穿戴健康手环，带 MCU、锂电充电、LDO、惯性 IMU、OLED 屏幕和 NOR Flash，42x35mm",
        "zh_TW": "超緊湊藍牙穿戴健康手環，帶 MCU、鋰電充電、LDO、慣性 IMU、OLED 螢幕和 NOR Flash，42x35mm",
    },
    "auto": {
        "en": "Automotive GNSS/4G CAN telemetry tracker with MCU, DC-DC, CAN bus, IMU, Flash and ESD surge protection, 75C",
        "zh_CN": "车规级 GNSS/4G 车载追踪终端，带 MCU、DC-DC、CAN 总线、惯性 IMU、Flash 存储和浪涌防护，75℃",
        "zh_TW": "車規級 GNSS/4G 車載追蹤終端，帶 MCU、DC-DC、CAN 匯流排、慣性 IMU、Flash 儲存和突波防護，75℃",
    },
    "medical": {
        "en": "Isolated 24-bit precision analog DAQ with MCU, low-noise LDO, ADC, OpAmp AFE, digital isolator, TCXO clock and USB-C",
        "zh_CN": "隔离型高精度模拟采集板，带 MCU、低噪 LDO、高精度 ADC、精密运放 AFE、数字隔离、TCXO 晶振和 USB-C",
        "zh_TW": "隔離型高精度類比採集板，帶 MCU、低噪 LDO、高精度 ADC、精密運放 AFE、數位隔離、TCXO 晶振和 USB-C",
    },
}

TEXTS = {
    "app_title": {
        "en": "AI Hardware Architecture & PCB Synthesis",
        "zh_CN": "AI 硬件架构与 PCB 智能设计平台",
        "zh_TW": "AI 硬體架構與 PCB 智慧設計平台",
    },
    "prompt_ph": {
        "en": "Describe your hardware requirements...",
        "zh_CN": "输入硬件设计需求...",
        "zh_TW": "輸入硬體設計需求...",
    },
    "parse_btn": {"en": "Generate", "zh_CN": "生成方案", "zh_TW": "生成方案"},
    "ex_iot": {"en": "LoRa Sensor", "zh_CN": "LoRa 传感", "zh_TW": "LoRa 感測"},
    "ex_motor": {"en": "Motor Drive", "zh_CN": "电机控制", "zh_TW": "馬達控制"},
    "ex_edge": {"en": "Edge AI", "zh_CN": "边缘视觉", "zh_TW": "邊緣視覺"},
    "ex_wearable": {"en": "Wearable", "zh_CN": "穿戴健康", "zh_TW": "穿戴健康"},
    "ex_auto": {"en": "Auto Tracker", "zh_CN": "车载追踪", "zh_TW": "車載追蹤"},
    "ex_medical": {"en": "Precision AFE", "zh_CN": "精密采集", "zh_TW": "精密採集"},
    "sec_parts": {"en": "Components (24 Categories)", "zh_CN": "器件要求（24 类细分）", "zh_TW": "元件要求（24 類細分）"},
    "sec_pref": {"en": "Preference", "zh_CN": "方案偏好", "zh_TW": "方案偏好"},
    "need_two_modules": {
        "en": "Select at least 2 component categories.",
        "zh_CN": "请至少勾选 2 类器件。",
        "zh_TW": "請至少勾選 2 類元件。",
    },
    "tab1": {"en": "BOM Selection", "zh_CN": "器件选型", "zh_TW": "元件選型"},
    "tab2": {"en": "Schematic", "zh_CN": "原理图架构", "zh_TW": "原理圖架構"},
    "tab3": {"en": "PCB Layout", "zh_CN": "Layout 指导", "zh_TW": "Layout 指導"},
    "tab4": {"en": "Library", "zh_CN": "器件库", "zh_TW": "元件庫"},
    "cand_best": {"en": "TOP PICK", "zh_CN": "推荐方案", "zh_TW": "推薦方案"},
    "cand_alt": {"en": "OPTION", "zh_CN": "备选方案", "zh_TW": "備選方案"},
    "pick_btn": {"en": "Select Option", "zh_CN": "选用此方案", "zh_TW": "選用此方案"},
    "picked_btn": {"en": "Active", "zh_CN": "当前方案", "zh_TW": "目前方案"},
    "bom_modified": {"en": "Customized BOM", "zh_CN": "已手动替换器件", "zh_TW": "已手動替換元件"},
    "exp_bom": {"en": "Export BOM (.csv)", "zh_CN": "导出 BOM (.csv)", "zh_TW": "匯出 BOM (.csv)"},
    "exp_netlist": {"en": "Netlist (.csv)", "zh_CN": "导出网表 (.csv)", "zh_TW": "匯出網表 (.csv)"},
    "exp_svg": {"en": "Diagram (.svg)", "zh_CN": "导出矢量图 (.svg)", "zh_TW": "匯出向量圖 (.svg)"},
    "exp_pnp": {"en": "Coords (.csv)", "zh_CN": "导出坐标 (.csv)", "zh_TW": "匯出座標 (.csv)"},
    "exp_rules": {"en": "Rules (.txt)", "zh_CN": "导出规范 (.txt)", "zh_TW": "匯出規範 (.txt)"},
    "cost_rel_base": {"en": "Lowest Cost", "zh_CN": "最低成本", "zh_TW": "最低成本"},
    "cost_rel_higher": {"en": "Higher Cost", "zh_CN": "成本偏高", "zh_TW": "成本偏高"},
    "cost_rel_similar": {"en": "Similar Cost", "zh_CN": "成本相近", "zh_TW": "成本相近"},
    "metric_power": {"en": "Power", "zh_CN": "功耗", "zh_TW": "功耗"},
    "metric_area": {"en": "Area", "zh_CN": "占地", "zh_TW": "佔地"},
    "metric_thermal": {"en": "Thermal", "zh_CN": "热风险", "zh_TW": "熱風險"},
    "metric_rel": {"en": "Reliability", "zh_CN": "可靠性", "zh_TW": "可靠性"},
    "col_cost_tier": {"en": "Cost Tier", "zh_CN": "成本档位", "zh_TW": "成本檔位"},
    "schem_view_block": {"en": "Block Diagram", "zh_CN": "系统框图", "zh_TW": "系統方塊圖"},
    "schem_view_power": {"en": "Power Tree", "zh_CN": "电源树", "zh_TW": "電源樹"},
    "schem_view_clock": {"en": "Clock & Reset", "zh_CN": "时钟与复位树", "zh_TW": "時脈與重設樹"},
    "schem_col_pwr": {"en": "POWER & PROTECTION", "zh_CN": "电源与防护", "zh_TW": "電源與防護"},
    "schem_col_mcu": {"en": "CORE COMPUTE", "zh_CN": "核心计算", "zh_TW": "核心計算"},
    "schem_col_periph": {"en": "PERIPHERALS & I/O", "zh_CN": "外设与接口", "zh_TW": "週邊與介面"},
    "schem_legend_pwr": {"en": "Power Rails", "zh_CN": "电源轨", "zh_TW": "電源軌"},
    "schem_legend_sig": {"en": "Signal Buses", "zh_CN": "信号总线", "zh_TW": "訊號匯流排"},
    "schem_notes": {"en": "ERC & Standards Rules", "zh_CN": "电气约束与国际标准规则", "zh_TW": "電氣約束與國際標準規則"},
    "netlist_title": {"en": "Netlist", "zh_CN": "连接网表", "zh_TW": "連接網表"},
    "layout_mode_opt": {"en": "Floorplan", "zh_CN": "布局指导图", "zh_TW": "佈局指導圖"},
    "layout_mode_cmp": {"en": "Compare", "zh_CN": "前后对比", "zh_TW": "前後對比"},
    "layout_show_rats": {"en": "PCB Traces", "zh_CN": "PCB 走线", "zh_TW": "PCB 走線"},
    "layout_before": {"en": "Initial", "zh_CN": "优化前", "zh_TW": "最佳化前"},
    "layout_after": {"en": "PCB Floorplan", "zh_CN": "PCB 布局指导图", "zh_TW": "PCB 佈局指導圖"},
    "layout_rules": {"en": "Datasheet & IPC Layout Rules", "zh_CN": "器件 Datasheet 与 IPC 定制布线指导", "zh_TW": "元件 Datasheet 與 IPC 客製佈線指導"},
    "kpi_hpwl": {"en": "Wirelength", "zh_CN": "走线长度", "zh_TW": "走線長度"},
    "kpi_overlap": {"en": "Overlap", "zh_CN": "重叠面积", "zh_TW": "重疊面積"},
    "kpi_emi": {"en": "EMI Score", "zh_CN": "EMI 冲突", "zh_TW": "EMI 衝突"},
    "kpi_util": {"en": "Utilization", "zh_CN": "板面占比", "zh_TW": "板面佔比"},
    "lib_search_ph": {"en": "Search MPN, Brand, Interface...", "zh_CN": "搜索型号、厂商、接口...", "zh_TW": "搜尋型號、廠商、介面..."},
    "lib_cat": {"en": "Category", "zh_CN": "类别", "zh_TW": "類別"},
    "lib_mfr": {"en": "Brand", "zh_CN": "厂商", "zh_TW": "廠商"},
    "lib_volt": {"en": "Voltage", "zh_CN": "电压", "zh_TW": "電壓"},
    "lib_bus": {"en": "Bus", "zh_CN": "总线", "zh_TW": "匯流排"},
    "lib_tier": {"en": "Cost Tier", "zh_CN": "成本档位", "zh_TW": "成本檔位"},
    "lib_power": {"en": "Power (mW)", "zh_CN": "功耗 (mW)", "zh_TW": "功耗 (mW)"},
    "lib_sort": {"en": "Sort", "zh_CN": "排序", "zh_TW": "排序"},
    "lib_reset": {"en": "Reset", "zh_CN": "重置", "zh_TW": "重設"},
    "lib_upload_exp": {"en": "Import CSV", "zh_CN": "导入 CSV", "zh_TW": "匯入 CSV"},
    "clear_parts": {"en": "Clear", "zh_CN": "清空", "zh_TW": "清空"},
    "selected_cnt": {"en": "Selected", "zh_CN": "已选", "zh_TW": "已選"},
    "swap_cat": {"en": "Category to replace", "zh_CN": "替换品类", "zh_TW": "替換品類"},
    "swap_part": {"en": "Alternative part", "zh_CN": "选择替代型号", "zh_TW": "選擇替代型號"},
    "swap_apply": {"en": "Replace", "zh_CN": "替换器件", "zh_TW": "替換元件"},
    "swap_reset": {"en": "Reset BOM", "zh_CN": "恢复推荐", "zh_TW": "恢復推薦"},
    "algo_expander": {
        "en": "Algorithm Convergence & Surrogate Metrics (NN / GA / SA)",
        "zh_CN": "算法收敛与模型评估（NN 代理 / GA 选型 / SA 布局）",
        "zh_TW": "演算法收斂與模型評估（NN 代理 / GA 選型 / SA 佈局）",
    },
    "algo_nn_title": {"en": "MLP Surrogate Loss (MSE)", "zh_CN": "MLP 代理模型训练/验证 MSE", "zh_TW": "MLP 代理模型訓練/驗證 MSE"},
    "algo_ga_title": {"en": "GA Objective Convergence", "zh_CN": "GA 多目标选型收敛曲线", "zh_TW": "GA 多目標選型收斂曲線"},
    "algo_sa_title": {"en": "SA PCB Floorplan Energy", "zh_CN": "SA 退火布局能量收敛", "zh_TW": "SA 退火佈局能量收斂"},
    "algo_btn_nn": {"en": "Params & Code · NN", "zh_CN": "参数与源码 · NN", "zh_TW": "參數與源碼 · NN"},
    "algo_btn_ga": {"en": "Params & Code · GA", "zh_CN": "参数与源码 · GA", "zh_TW": "參數與源碼 · GA"},
    "algo_btn_sa": {"en": "Params & Code · SA", "zh_CN": "参数与源码 · SA", "zh_TW": "參數與源碼 · SA"},
    "algo_apply_nn": {"en": "Retrain NN", "zh_CN": "应用并重新训练", "zh_TW": "套用並重新訓練"},
    "algo_apply_ga": {"en": "Re-run GA", "zh_CN": "应用并重新演化", "zh_TW": "套用並重新演化"},
    "algo_apply_sa": {"en": "Re-run SA", "zh_CN": "应用并重新退火", "zh_TW": "套用並重新退火"},
    "algo_reset_btn": {"en": "Defaults", "zh_CN": "恢复默认", "zh_TW": "恢復預設"},
    "algo_code_hdr": {"en": "Core Algorithm Source Code", "zh_CN": "核心算法源码", "zh_TW": "核心演算法源碼"},
    "algo_param_hdr": {"en": "Hyperparameters", "zh_CN": "关键超参数调节", "zh_TW": "關鍵超參數調節"},
}


def t(key: str, lang: str) -> str:
    return TEXTS.get(key, {}).get(lang, TEXTS.get(key, {}).get("en", key))


def cat_label(cat: str, lang: str) -> str:
    return CATEGORY_LABELS.get(cat, {}).get(lang, cat)


def part_cost_tier(price: float) -> str:
    if price <= 10.0:
        return "$"
    if price <= 25.0:
        return "$$"
    if price <= 55.0:
        return "$$$"
    return "$$$$"
