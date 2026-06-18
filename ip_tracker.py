import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
import requests
import threading
import socket
import json
import os
import webbrowser
import subprocess
import time
from datetime import datetime
import folium
import re
import ipaddress

# New dependencies
import speedtest
import psutil
import whois

# Optional imports
try:
    import pystray
    from PIL import Image, ImageDraw
    HAS_TRAY = True
except ImportError:
    HAS_TRAY = False

# Set default appearance
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class IPTrackerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Ultimate Network Suite")
        self.root.geometry("900x850")
        self.root.resizable(True, True)
        
        # Set App Icon
        try:
            icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'icon.ico')
            self.root.iconbitmap(icon_path)
        except Exception:
            pass
        
        # Initialize variables
        self.current_ip = None
        self.history = []
        self.dark_mode = ctk.get_appearance_mode() == "Dark"
        self.auto_refresh_running = False
        self.refresh_interval = 60
        self.tray_icon = None
        self.bandwidth_running = True
        self.last_net_io = psutil.net_io_counters()
        self.last_net_time = time.time()
        
        # Load history
        self.load_history()
        
        # Center window
        self.center_window(900, 850)
        
        # Setup GUI
        self.create_menu()
        self.create_widgets()
        
        # Auto-fetch IP on startup
        self.root.after(500, self.start_fetch_thread)
        self.root.after(1000, self.fetch_network_interfaces)
        
        # Start background tasks
        threading.Thread(target=self.monitor_bandwidth, daemon=True).start()
        
    def center_window(self, width, height):
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Export Data", command=self.export_data)
        file_menu.add_command(label="Export History", command=self.export_history)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="View", menu=view_menu)
        view_menu.add_command(label="Toggle Dark/Light Mode", command=self.toggle_theme)
        
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Tools", menu=tools_menu)
        tools_menu.add_command(label="DNS Lookup", command=self.dns_lookup)
        tools_menu.add_command(label="Compare IPs", command=self.compare_ips)
        
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="Usage Instructions", command=self.show_help)
        help_menu.add_separator()
        help_menu.add_command(label="Terms of Use", command=self.show_terms)
        help_menu.add_command(label="Privacy Policy", command=self.show_privacy)
        help_menu.add_separator()
        help_menu.add_command(label="About", command=self.show_about)

    def create_widgets(self):
        # Status Bar at the bottom
        self.status_frame = ctk.CTkFrame(self.root, fg_color="transparent", height=30)
        self.status_frame.pack(side=ctk.BOTTOM, fill=ctk.X, padx=10, pady=5)
        
        self.status_var = ctk.StringVar(value="Ready.")
        ctk.CTkLabel(self.status_frame, textvariable=self.status_var, font=("Segoe UI", 11, "italic"), text_color="gray").pack(side=ctk.LEFT)
        
        self.info_var = ctk.StringVar(value="")
        ctk.CTkLabel(self.status_frame, textvariable=self.info_var, font=("Segoe UI", 11, "italic"), text_color="gray").pack(side=ctk.RIGHT)

        # Main Tabview
        self.tabview = ctk.CTkTabview(self.root)
        self.tabview.pack(fill=ctk.BOTH, expand=True, padx=10, pady=(10, 0))
        
        self.tab_dashboard = self.tabview.add("Dashboard")
        self.tab_net = self.tabview.add("Network Tools")
        self.tab_sec = self.tabview.add("Security & Info")
        self.tab_history = self.tabview.add("History & Logs")
        
        self.build_dashboard_tab()
        self.build_net_tools_tab()
        self.build_sec_tools_tab()
        self.build_history_tab()

    # ==========================================
    # TAB 1: DASHBOARD
    # ==========================================
    def build_dashboard_tab(self):
        scroll = ctk.CTkScrollableFrame(self.tab_dashboard, fg_color="transparent")
        scroll.pack(fill=ctk.BOTH, expand=True)
        
        title_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        title_frame.pack(fill=ctk.X, pady=(0, 15))
        ctk.CTkLabel(title_frame, text="🌐 What Is My IP?", font=("Segoe UI", 28, "bold"), text_color="#00d2ff").pack(side=ctk.LEFT)
        self.status_indicator = ctk.CTkLabel(title_frame, text="●", text_color="#00ff00", font=("Segoe UI", 18))
        self.status_indicator.pack(side=ctk.RIGHT, padx=5)
        
        btn_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        btn_frame.pack(fill=ctk.X, pady=(0, 15))
        btn_frame.columnconfigure((0,1,2,3), weight=1)
        
        self.fetch_btn = ctk.CTkButton(btn_frame, text="🔍 Get My IP", font=("Segoe UI", 13, "bold"), command=self.start_fetch_thread)
        self.fetch_btn.grid(row=0, column=0, padx=5, sticky="ew")
        self.refresh_btn = ctk.CTkButton(btn_frame, text="🔄 Refresh", font=("Segoe UI", 13, "bold"), command=self.start_fetch_thread)
        self.refresh_btn.grid(row=0, column=1, padx=5, sticky="ew")
        self.copy_btn = ctk.CTkButton(btn_frame, text="📋 Copy IP", font=("Segoe UI", 13, "bold"), command=self.copy_ip)
        self.copy_btn.grid(row=0, column=2, padx=5, sticky="ew")
        self.map_btn = ctk.CTkButton(btn_frame, text="🗺️ Map", font=("Segoe UI", 13, "bold"), command=self.show_map)
        self.map_btn.grid(row=0, column=3, padx=5, sticky="ew")
        
        card = ctk.CTkFrame(scroll, corner_radius=15)
        card.pack(fill=ctk.BOTH, expand=True, pady=5)
        
        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill=ctk.BOTH, expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(content, text="PUBLIC IP ADDRESS", font=("Segoe UI", 11, "bold"), text_color="gray").pack(anchor=ctk.W)
        self.ip_var = ctk.StringVar(value="---.---.---.---")
        ctk.CTkLabel(content, textvariable=self.ip_var, font=("Segoe UI", 26, "bold"), text_color="#00d2ff").pack(anchor=ctk.W, pady=(0, 10))
        
        self.vpn_badge_var = ctk.StringVar(value="")
        self.vpn_badge = ctk.CTkLabel(content, textvariable=self.vpn_badge_var, font=("Segoe UI", 12, "bold"), text_color="#ffcc00")
        self.vpn_badge.pack(anchor=ctk.W, pady=(0, 10))
        
        ctk.CTkLabel(content, text="LOCAL IP ADDRESS", font=("Segoe UI", 11, "bold"), text_color="gray").pack(anchor=ctk.W)
        self.local_ip_var = ctk.StringVar(value="---.---.---.---")
        ctk.CTkLabel(content, textvariable=self.local_ip_var, font=("Segoe UI", 14)).pack(anchor=ctk.W, pady=(0, 10))
        
        ctk.CTkFrame(content, height=2, fg_color=("gray70", "gray30")).pack(fill=ctk.X, pady=10)
        
        self.details_vars = {
            "City": ctk.StringVar(value="---"),
            "Region/State": ctk.StringVar(value="---"),
            "Country": ctk.StringVar(value="---"),
            "ISP": ctk.StringVar(value="---"),
            "Latitude": ctk.StringVar(value="---"),
            "Longitude": ctk.StringVar(value="---"),
            "Timezone": ctk.StringVar(value="---"),
            "ZIP Code": ctk.StringVar(value="---")
        }
        
        grid = ctk.CTkFrame(content, fg_color="transparent")
        grid.pack(fill=ctk.BOTH, expand=True)
        grid.columnconfigure(1, weight=1)
        
        for i, (label, var) in enumerate(self.details_vars.items()):
            ctk.CTkLabel(grid, text=label.upper(), font=("Segoe UI", 11, "bold"), text_color="gray").grid(row=i, column=0, sticky=ctk.W, pady=4)
            ctk.CTkLabel(grid, textvariable=var, font=("Segoe UI", 13)).grid(row=i, column=1, sticky=ctk.W, pady=4, padx=30)

        ctk.CTkFrame(content, height=2, fg_color=("gray70", "gray30")).pack(fill=ctk.X, pady=10)

        self.weather_var = ctk.StringVar(value="Fetching weather...")
        ctk.CTkLabel(content, text="CURRENT WEATHER", font=("Segoe UI", 11, "bold"), text_color="gray").pack(anchor=ctk.W)
        ctk.CTkLabel(content, textvariable=self.weather_var, font=("Segoe UI", 14)).pack(anchor=ctk.W, pady=(5, 0))

        refresh_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        refresh_frame.pack(fill=ctk.X, pady=15)
        ctk.CTkLabel(refresh_frame, text="Auto-refresh:", font=("Segoe UI", 12, "italic"), text_color="gray").pack(side=ctk.LEFT)
        self.refresh_var = ctk.StringVar(value="Off")
        ctk.CTkOptionMenu(refresh_frame, variable=self.refresh_var, values=["Off", "30s", "60s", "120s", "300s"], command=self.set_auto_refresh, width=100).pack(side=ctk.LEFT, padx=10)


    # ==========================================
    # TAB 2: NETWORK TOOLS
    # ==========================================
    def build_net_tools_tab(self):
        scroll = ctk.CTkScrollableFrame(self.tab_net, fg_color="transparent")
        scroll.pack(fill=ctk.BOTH, expand=True)
        
        # ROW 1: Bandwidth & LAN Scanner
        row1 = ctk.CTkFrame(scroll, fg_color="transparent")
        row1.pack(fill=ctk.X, pady=5)
        row1.columnconfigure((0,1), weight=1)
        
        # Bandwidth Card
        bw_card = ctk.CTkFrame(row1, corner_radius=10)
        bw_card.grid(row=0, column=0, padx=5, sticky="nsew")
        ctk.CTkLabel(bw_card, text="📉 Live Bandwidth", font=("Segoe UI", 14, "bold")).pack(pady=(10,5))
        
        self.bw_down_var = ctk.StringVar(value="↓ 0.00 KB/s")
        self.bw_up_var = ctk.StringVar(value="↑ 0.00 KB/s")
        ctk.CTkLabel(bw_card, textvariable=self.bw_down_var, font=("Segoe UI", 16, "bold"), text_color="#00d2ff").pack(pady=(5,2))
        ctk.CTkLabel(bw_card, textvariable=self.bw_up_var, font=("Segoe UI", 16, "bold"), text_color="#00ff00").pack(pady=(2,10))
        
        # LAN Scanner Card
        lan_card = ctk.CTkFrame(row1, corner_radius=10)
        lan_card.grid(row=0, column=1, padx=5, sticky="nsew")
        ctk.CTkLabel(lan_card, text="📡 LAN Scanner", font=("Segoe UI", 14, "bold")).pack(pady=(10,5))
        self.lan_btn = ctk.CTkButton(lan_card, text="Scan Local Network", command=self.run_lan_scan)
        self.lan_btn.pack(pady=5)
        self.lan_text = ctk.CTkTextbox(lan_card, height=100, font=("Courier", 11))
        self.lan_text.pack(fill=ctk.BOTH, expand=True, padx=10, pady=(0,10))
        self.lan_text.insert("0.0", "Press scan to see local devices.")
        self.lan_text.configure(state="disabled")

        # ROW 2: Speedtest & Network Interfaces
        row2 = ctk.CTkFrame(scroll, fg_color="transparent")
        row2.pack(fill=ctk.X, pady=10)
        row2.columnconfigure((0,1), weight=1)
        
        # Speedtest Card
        st_card = ctk.CTkFrame(row2, corner_radius=10)
        st_card.grid(row=0, column=0, padx=5, sticky="nsew")
        ctk.CTkLabel(st_card, text="🚀 Network Speed Test", font=("Segoe UI", 14, "bold")).pack(pady=(10,5))
        
        self.st_ping_var = ctk.StringVar(value="Ping: --- ms")
        self.st_down_var = ctk.StringVar(value="Download: --- Mbps")
        self.st_up_var = ctk.StringVar(value="Upload: --- Mbps")
        ctk.CTkLabel(st_card, textvariable=self.st_ping_var).pack()
        ctk.CTkLabel(st_card, textvariable=self.st_down_var).pack()
        ctk.CTkLabel(st_card, textvariable=self.st_up_var).pack()
        
        self.st_progress = ctk.CTkProgressBar(st_card, width=150, mode="indeterminate")
        self.st_progress.pack(pady=(10, 0))
        self.st_progress.stop()
        self.st_progress.set(0)
        
        self.st_btn = ctk.CTkButton(st_card, text="Run Speedtest", command=self.run_speedtest)
        self.st_btn.pack(pady=10)
        
        # Network Interfaces Card
        net_card = ctk.CTkFrame(row2, corner_radius=10)
        net_card.grid(row=0, column=1, padx=5, sticky="nsew")
        ctk.CTkLabel(net_card, text="🌐 Network Interfaces", font=("Segoe UI", 14, "bold")).pack(pady=(10,5))
        
        self.net_text = ctk.CTkTextbox(net_card, height=120, font=("Courier", 11), wrap="word")
        self.net_text.pack(fill=ctk.BOTH, expand=True, padx=10, pady=(0,10))
        self.net_text.insert("0.0", "Loading interfaces...")
        self.net_text.configure(state="disabled")

        # ROW 3: Visual Traceroute Full Width
        trace_card = ctk.CTkFrame(scroll, corner_radius=10)
        trace_card.pack(fill=ctk.X, padx=5, pady=5)
        ctk.CTkLabel(trace_card, text="🗺️ Visual Traceroute", font=("Segoe UI", 14, "bold")).pack(pady=(10,5))
        
        t_frame = ctk.CTkFrame(trace_card, fg_color="transparent")
        t_frame.pack(fill=ctk.X, padx=10)
        self.trace_ip_entry = ctk.CTkEntry(t_frame, placeholder_text="Target IP or Domain")
        self.trace_ip_entry.pack(side=ctk.LEFT, fill=ctk.X, expand=True, padx=(0,5))
        self.trace_btn = ctk.CTkButton(t_frame, text="Trace", width=60, command=self.run_traceroute)
        self.trace_btn.pack(side=ctk.RIGHT)
        
        self.trace_text = ctk.CTkTextbox(trace_card, height=120, font=("Courier", 11))
        self.trace_text.pack(fill=ctk.BOTH, expand=True, padx=10, pady=10)
        self.trace_text.insert("0.0", "Traces the path packets take to destination.\n(Requires patience)")
        self.trace_text.configure(state="disabled")


    # ==========================================
    # TAB 3: SECURITY & INFO
    # ==========================================
    def build_sec_tools_tab(self):
        scroll = ctk.CTkScrollableFrame(self.tab_sec, fg_color="transparent")
        scroll.pack(fill=ctk.BOTH, expand=True)
        
        # ROW 1: WHOIS & Subnet
        row1 = ctk.CTkFrame(scroll, fg_color="transparent")
        row1.pack(fill=ctk.X, pady=5)
        row1.columnconfigure((0,1), weight=1)
        
        # WHOIS Card
        whois_card = ctk.CTkFrame(row1, corner_radius=10)
        whois_card.grid(row=0, column=0, padx=5, sticky="nsew")
        ctk.CTkLabel(whois_card, text="🕵️ WHOIS Lookup", font=("Segoe UI", 14, "bold")).pack(pady=(10,5))
        w_f = ctk.CTkFrame(whois_card, fg_color="transparent")
        w_f.pack(fill=ctk.X, padx=10)
        self.whois_entry = ctk.CTkEntry(w_f, placeholder_text="e.g. google.com")
        self.whois_entry.pack(side=ctk.LEFT, fill=ctk.X, expand=True, padx=(0,5))
        self.whois_btn = ctk.CTkButton(w_f, text="Search", width=60, command=self.run_whois)
        self.whois_btn.pack(side=ctk.RIGHT)
        self.whois_text = ctk.CTkTextbox(whois_card, height=100, font=("Courier", 11))
        self.whois_text.pack(fill=ctk.BOTH, expand=True, padx=10, pady=10)
        self.whois_text.insert("0.0", "Domain WHOIS details will appear here.")
        self.whois_text.configure(state="disabled")
        
        # Subnet Calculator Card
        sub_card = ctk.CTkFrame(row1, corner_radius=10)
        sub_card.grid(row=0, column=1, padx=5, sticky="nsew")
        ctk.CTkLabel(sub_card, text="🧮 Subnet Calculator", font=("Segoe UI", 14, "bold")).pack(pady=(10,5))
        s_f = ctk.CTkFrame(sub_card, fg_color="transparent")
        s_f.pack(fill=ctk.X, padx=10)
        self.sub_entry = ctk.CTkEntry(s_f, placeholder_text="e.g. 192.168.1.0/24")
        self.sub_entry.pack(side=ctk.LEFT, fill=ctk.X, expand=True, padx=(0,5))
        self.sub_btn = ctk.CTkButton(s_f, text="Calculate", width=60, command=self.run_subnet_calc)
        self.sub_btn.pack(side=ctk.RIGHT)
        self.sub_text = ctk.CTkTextbox(sub_card, height=100, font=("Courier", 11))
        self.sub_text.pack(fill=ctk.BOTH, expand=True, padx=10, pady=10)
        self.sub_text.insert("0.0", "Enter IP/CIDR to calculate subnet.")
        self.sub_text.configure(state="disabled")
        
        # ROW 2: Port Scanner & MAC Lookup
        row2 = ctk.CTkFrame(scroll, fg_color="transparent")
        row2.pack(fill=ctk.X, pady=10)
        row2.columnconfigure((0,1), weight=1)
        
        # Port Scanner Card
        port_card = ctk.CTkFrame(row2, corner_radius=10)
        port_card.grid(row=0, column=0, padx=5, sticky="nsew")
        ctk.CTkLabel(port_card, text="🔌 Port Scanner", font=("Segoe UI", 14, "bold")).pack(pady=(10,5))
        p_frame = ctk.CTkFrame(port_card, fg_color="transparent")
        p_frame.pack(fill=ctk.X, padx=10)
        self.port_ip_entry = ctk.CTkEntry(p_frame, placeholder_text="Enter IP to scan")
        self.port_ip_entry.pack(side=ctk.LEFT, fill=ctk.X, expand=True, padx=(0,5))
        self.port_btn = ctk.CTkButton(p_frame, text="Scan", width=60, command=self.run_port_scan)
        self.port_btn.pack(side=ctk.RIGHT)
        self.port_text = ctk.CTkTextbox(port_card, height=120, font=("Courier", 11))
        self.port_text.pack(fill=ctk.BOTH, expand=True, padx=10, pady=10)
        self.port_text.insert("0.0", "Common ports will be scanned.\n")
        self.port_text.configure(state="disabled")
        
        # MAC Vendor Card
        mac_card = ctk.CTkFrame(row2, corner_radius=10)
        mac_card.grid(row=0, column=1, padx=5, sticky="nsew")
        ctk.CTkLabel(mac_card, text="🏷️ MAC Vendor Lookup", font=("Segoe UI", 14, "bold")).pack(pady=(10,5))
        m_frame = ctk.CTkFrame(mac_card, fg_color="transparent")
        m_frame.pack(fill=ctk.X, padx=10)
        self.mac_entry = ctk.CTkEntry(m_frame, placeholder_text="e.g. 00:1A:2B:3C:4D:5E")
        self.mac_entry.pack(side=ctk.LEFT, fill=ctk.X, expand=True, padx=(0,5))
        self.mac_btn = ctk.CTkButton(m_frame, text="Lookup", width=60, command=self.run_mac_lookup)
        self.mac_btn.pack(side=ctk.RIGHT)
        self.mac_result = ctk.StringVar(value="Manufacturer will appear here.")
        ctk.CTkLabel(mac_card, textvariable=self.mac_result, font=("Segoe UI", 13), wraplength=350).pack(pady=20, padx=10)

        # ROW 3: VPN Check & Data Breach
        row3 = ctk.CTkFrame(scroll, fg_color="transparent")
        row3.pack(fill=ctk.X, pady=5)
        row3.columnconfigure((0,1), weight=1)
        
        # VPN Check Card
        vpn_card = ctk.CTkFrame(row3, corner_radius=10)
        vpn_card.grid(row=0, column=0, padx=5, sticky="nsew")
        ctk.CTkLabel(vpn_card, text="🛡️ VPN / Proxy Checker", font=("Segoe UI", 14, "bold")).pack(pady=(10,5))
        v_frame = ctk.CTkFrame(vpn_card, fg_color="transparent")
        v_frame.pack(fill=ctk.X, padx=10, pady=(0,10))
        self.vpn_ip_entry = ctk.CTkEntry(v_frame, placeholder_text="Enter IP to check")
        self.vpn_ip_entry.pack(side=ctk.LEFT, fill=ctk.X, expand=True, padx=(0,5))
        self.vpn_btn = ctk.CTkButton(v_frame, text="Check", width=80, command=self.run_vpn_check)
        self.vpn_btn.pack(side=ctk.RIGHT)
        self.vpn_result_var = ctk.StringVar(value="Enter an IP to see if it belongs to a known VPN/Proxy.")
        ctk.CTkLabel(vpn_card, textvariable=self.vpn_result_var, font=("Segoe UI", 12), wraplength=350).pack(pady=(0,10), padx=10)
        
        # Data Breach Checker Card
        breach_card = ctk.CTkFrame(row3, corner_radius=10)
        breach_card.grid(row=0, column=1, padx=5, sticky="nsew")
        ctk.CTkLabel(breach_card, text="🔐 Data Breach Check", font=("Segoe UI", 14, "bold")).pack(pady=(10,5))
        b_frame = ctk.CTkFrame(breach_card, fg_color="transparent")
        b_frame.pack(fill=ctk.X, padx=10, pady=(0,10))
        self.breach_entry = ctk.CTkEntry(b_frame, placeholder_text="Email or phone")
        self.breach_entry.pack(side=ctk.LEFT, fill=ctk.X, expand=True, padx=(0,5))
        self.breach_btn = ctk.CTkButton(b_frame, text="Check HIBP", width=80, command=self.run_breach_check)
        self.breach_btn.pack(side=ctk.RIGHT)
        ctk.CTkLabel(breach_card, text="Checks securely using HaveIBeenPwned official site.", font=("Segoe UI", 11, "italic"), text_color="gray").pack(pady=(0,10))

    # ==========================================
    # TAB 4: HISTORY
    # ==========================================
    def build_history_tab(self):
        frame = ctk.CTkFrame(self.tab_history, fg_color="transparent")
        frame.pack(fill=ctk.BOTH, expand=True, pady=10)
        ctk.CTkLabel(frame, text="Historical Logs", font=("Segoe UI", 20, "bold")).pack(anchor=ctk.W, pady=(0,10))
        self.history_text = ctk.CTkTextbox(frame, wrap="word", font=("Courier", 13))
        self.history_text.pack(fill=ctk.BOTH, expand=True)
        self.update_history_display()


    # ==========================================
    # NEW TOOL IMPLEMENTATIONS
    # ==========================================
    def monitor_bandwidth(self):
        while self.bandwidth_running:
            try:
                new_io = psutil.net_io_counters()
                new_time = time.time()
                
                dt = new_time - self.last_net_time
                if dt > 0:
                    down_speed = (new_io.bytes_recv - self.last_net_io.bytes_recv) / dt
                    up_speed = (new_io.bytes_sent - self.last_net_io.bytes_sent) / dt
                    
                    self.root.after(0, self.update_bandwidth_ui, down_speed, up_speed)
                    
                self.last_net_io = new_io
                self.last_net_time = new_time
            except:
                pass
            time.sleep(1)
            
    def update_bandwidth_ui(self, down, up):
        # Format dynamically
        if down < 1024: down_str = f"↓ {down:.0f} B/s"
        elif down < 1048576: down_str = f"↓ {down/1024:.2f} KB/s"
        else: down_str = f"↓ {down/1048576:.2f} MB/s"
            
        if up < 1024: up_str = f"↑ {up:.0f} B/s"
        elif up < 1048576: up_str = f"↑ {up/1024:.2f} KB/s"
        else: up_str = f"↑ {up/1048576:.2f} MB/s"
            
        self.bw_down_var.set(down_str)
        self.bw_up_var.set(up_str)

    def run_lan_scan(self):
        self.lan_btn.configure(state="disabled", text="Scanning...")
        self.lan_text.configure(state="normal")
        self.lan_text.delete("0.0", "end")
        self.lan_text.insert("end", "Running ARP scan on local network...\n\n")
        self.lan_text.configure(state="disabled")
        
        def task():
            try:
                if os.name == 'nt':
                    output = subprocess.check_output("arp -a", shell=True).decode()
                else:
                    output = subprocess.check_output("arp -a", shell=True).decode()
                
                self.append_text(self.lan_text, output)
            except Exception as e:
                self.append_text(self.lan_text, f"Failed to run scan: {e}")
            finally:
                self.lan_btn.configure(state="normal", text="Scan Local Network")
                
        threading.Thread(target=task, daemon=True).start()

    def run_whois(self):
        domain = self.whois_entry.get().strip()
        if not domain: return
        self.whois_btn.configure(state="disabled")
        self.whois_text.configure(state="normal")
        self.whois_text.delete("0.0", "end")
        self.whois_text.insert("end", f"Querying WHOIS for {domain}...\n")
        self.whois_text.configure(state="disabled")
        
        def task():
            try:
                w = whois.whois(domain)
                result = f"Domain: {w.domain_name}\n"
                result += f"Registrar: {w.registrar}\n"
                result += f"Creation Date: {w.creation_date}\n"
                result += f"Expiration Date: {w.expiration_date}\n"
                result += f"Name Servers: {', '.join(w.name_servers) if w.name_servers else 'None'}\n"
                self.append_text(self.whois_text, "\n" + result)
            except Exception as e:
                self.append_text(self.whois_text, f"\nError: {e}")
            finally:
                self.whois_btn.configure(state="normal")
        threading.Thread(target=task, daemon=True).start()

    def run_subnet_calc(self):
        cidr = self.sub_entry.get().strip()
        if not cidr: return
        self.sub_text.configure(state="normal")
        self.sub_text.delete("0.0", "end")
        try:
            net = ipaddress.ip_network(cidr, strict=False)
            result = f"Network: {net.network_address}\n"
            result += f"Broadcast: {net.broadcast_address}\n"
            result += f"Netmask: {net.netmask}\n"
            result += f"Host Range: {net[1]} - {net[-2]}\n"
            result += f"Total Usable Hosts: {net.num_addresses - 2}\n"
            self.sub_text.insert("end", result)
        except Exception as e:
            self.sub_text.insert("end", f"Invalid format: {e}\nTry e.g., 192.168.1.0/24")
        self.sub_text.configure(state="disabled")

    def run_mac_lookup(self):
        mac = self.mac_entry.get().strip()
        if not mac: return
        self.mac_btn.configure(state="disabled")
        self.mac_result.set("Looking up...")
        
        def task():
            try:
                res = requests.get(f"https://api.macvendors.com/{mac}", timeout=5)
                if res.status_code == 200:
                    self.mac_result.set(f"✅ Manufacturer: {res.text}")
                else:
                    self.mac_result.set("❌ Vendor not found or invalid MAC.")
            except:
                self.mac_result.set("⚠️ API Error.")
            finally:
                self.mac_btn.configure(state="normal")
        threading.Thread(target=task, daemon=True).start()

    def run_breach_check(self):
        email = self.breach_entry.get().strip()
        if not email: return
        # Direct user to HIBP official site securely since V3 requires auth
        url = f"https://haveibeenpwned.com/account/{email}"
        webbrowser.open(url)


    # ==========================================
    # EXISTING CORE FEATURES & THREADS
    # ==========================================
    def start_fetch_thread(self):
        self.fetch_btn.configure(state="disabled")
        self.refresh_btn.configure(state="disabled")
        self.status_indicator.configure(text_color="#ffaa00")
        self.status_var.set("Fetching data...")
        self.ip_var.set("Fetching...")
        self.vpn_badge_var.set("")
        self.weather_var.set("Fetching weather...")
        for var in self.details_vars.values(): var.set("---")
        threading.Thread(target=self.fetch_ip_data, daemon=True).start()
        
    def fetch_ip_data(self):
        try:
            try:
                local_ip = socket.gethostbyname(socket.gethostname())
                self.root.after(0, self.update_local_ip, local_ip)
            except:
                self.root.after(0, self.update_local_ip, "Unable to get local IP")
            
            response = requests.get("http://ip-api.com/json/", timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if data.get("status") == "success":
                self.current_ip = data.get("query")
                self.root.after(0, self.update_gui, data)
                self.root.after(0, self.add_to_history, data)
                threading.Thread(target=self.fetch_weather, args=(data.get("city"),), daemon=True).start()
                threading.Thread(target=self.auto_check_vpn, args=(self.current_ip,), daemon=True).start()
            else:
                self.root.after(0, self.show_error, f"API Error: {data.get('message', 'Unknown')}")
        except Exception as e:
            self.root.after(0, self.show_error, f"Connection Error:\n{str(e)}")

    def update_gui(self, data):
        self.ip_var.set(data.get("query", "Unknown"))
        self.details_vars["City"].set(data.get("city", "Unknown"))
        self.details_vars["Region/State"].set(data.get("regionName", "Unknown"))
        self.details_vars["Country"].set(data.get("country", "Unknown"))
        self.details_vars["ISP"].set(data.get("isp", "Unknown"))
        self.details_vars["Latitude"].set(str(data.get("lat", "Unknown")))
        self.details_vars["Longitude"].set(str(data.get("lon", "Unknown")))
        self.details_vars["Timezone"].set(data.get("timezone", "Unknown"))
        self.details_vars["ZIP Code"].set(data.get("zip", "Unknown"))
        self.status_indicator.configure(text_color="#00ff00")
        self.status_var.set(f"✓ Data fetched at {datetime.now().strftime('%H:%M:%S')}")
        self.info_var.set(f"🌍 {data.get('city', 'Unknown')}, {data.get('country', 'Unknown')}")
        self.fetch_btn.configure(state="normal")
        self.refresh_btn.configure(state="normal")

    def update_local_ip(self, ip):
        self.local_ip_var.set(ip)
        
    def show_error(self, message):
        self.ip_var.set("⚠️ Error")
        self.status_indicator.configure(text_color="#ff0000")
        self.status_var.set("Failed to fetch data.")
        messagebox.showerror("Error", message)
        self.fetch_btn.configure(state="normal")
        self.refresh_btn.configure(state="normal")

    def fetch_weather(self, city):
        if not city or city == "Unknown":
            self.weather_var.set("N/A")
            return
        try:
            res = requests.get(f"https://wttr.in/{city}?format=3", timeout=5)
            if res.status_code == 200:
                self.weather_var.set(res.text.strip())
            else:
                self.weather_var.set("Weather unavailable")
        except:
            self.weather_var.set("Weather request failed")

    def auto_check_vpn(self, ip):
        try:
            res = requests.get(f"https://blackbox.ipinfo.app/lookup/{ip}", timeout=5)
            if res.text.strip() == "Y":
                self.vpn_badge_var.set("⚠️ POTENTIAL VPN/PROXY DETECTED")
            else:
                self.vpn_badge_var.set("")
        except: pass

    def run_speedtest(self):
        self.st_btn.configure(state="disabled", text="Connecting...")
        self.st_ping_var.set("Ping: Testing...")
        self.st_down_var.set("Download: --- Mbps")
        self.st_up_var.set("Upload: --- Mbps")
        self.st_progress.configure(mode="indeterminate")
        self.st_progress.start()
        def task():
            try:
                st = speedtest.Speedtest()
                st.get_servers()
                self.st_btn.configure(text="Testing Ping...")
                st.get_best_server()
                ping = st.results.ping
                self.st_ping_var.set(f"Ping: {ping:.1f} ms")
                self.st_btn.configure(text="Testing Download...")
                download = st.download() / 1_000_000
                self.st_down_var.set(f"Download: {download:.2f} Mbps")
                self.st_btn.configure(text="Testing Upload...")
                upload = st.upload() / 1_000_000
                self.st_up_var.set(f"Upload: {upload:.2f} Mbps")
            except Exception as e:
                self.st_ping_var.set("Error running speedtest")
            finally:
                self.st_progress.stop()
                self.st_progress.configure(mode="determinate")
                self.st_progress.set(1.0)
                self.st_btn.configure(state="normal", text="Run Speedtest")
        threading.Thread(target=task, daemon=True).start()

    def run_port_scan(self):
        ip = self.port_ip_entry.get().strip()
        if not ip: return
        self.port_btn.configure(state="disabled")
        self.port_text.configure(state="normal")
        self.port_text.delete("0.0", "end")
        self.port_text.insert("end", f"Scanning {ip}...\n")
        self.port_text.configure(state="disabled")
        def task():
            ports = [21, 22, 23, 25, 53, 80, 110, 135, 139, 143, 443, 445, 3306, 3389, 8080]
            open_ports = []
            for port in ports:
                try:
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(0.5)
                    if sock.connect_ex((ip, port)) == 0:
                        open_ports.append(port)
                        self.append_text(self.port_text, f"Port {port}: OPEN\n")
                    sock.close()
                except: pass
            if not open_ports: self.append_text(self.port_text, "No open common ports found.\n")
            else: self.append_text(self.port_text, "\nScan complete.\n")
            self.port_btn.configure(state="normal")
        threading.Thread(target=task, daemon=True).start()

    def run_traceroute(self):
        target = self.trace_ip_entry.get().strip()
        if not target: return
        self.trace_btn.configure(state="disabled")
        self.trace_text.configure(state="normal")
        self.trace_text.delete("0.0", "end")
        self.trace_text.insert("end", f"Tracing route to {target}...\n")
        self.trace_text.configure(state="disabled")
        def task():
            cmd = ["tracert", "-d", "-h", "15", target] if os.name == "nt" else ["traceroute", "-n", "-m", "15", target]
            try:
                process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                ips_found = []
                for line in process.stdout:
                    self.append_text(self.trace_text, line)
                    match = re.search(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', line)
                    if match:
                        ip = match.group()
                        if not ip.startswith(("192.168", "10.", "172.", "127.")) and ip not in ips_found:
                            ips_found.append(ip)
                process.wait()
                if ips_found:
                    coords = []
                    for ip in ips_found:
                        try:
                            res = requests.get(f"http://ip-api.com/json/{ip}", timeout=2).json()
                            if res.get("status") == "success": coords.append([res["lat"], res["lon"]])
                        except: pass
                    if coords:
                        m = folium.Map(location=coords[0], zoom_start=4)
                        folium.PolyLine(coords, color="red", weight=2.5, opacity=0.8).add_to(m)
                        for i, coord in enumerate(coords): folium.Marker(coord, popup=f"Hop {i+1}: {ips_found[i]}").add_to(m)
                        map_file = f"traceroute_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
                        m.save(map_file)
                        webbrowser.open(map_file)
            except Exception as e: self.append_text(self.trace_text, f"\nError: {str(e)}")
            finally: self.trace_btn.configure(state="normal")
        threading.Thread(target=task, daemon=True).start()

    def run_vpn_check(self):
        ip = self.vpn_ip_entry.get().strip()
        if not ip: return
        self.vpn_btn.configure(state="disabled")
        self.vpn_result_var.set("Checking...")
        def task():
            try:
                res = requests.get(f"https://blackbox.ipinfo.app/lookup/{ip}", timeout=5)
                if res.text.strip() == "Y": self.vpn_result_var.set(f"⚠️ {ip} is a known VPN, Proxy, or Datacenter.")
                else: self.vpn_result_var.set(f"✅ {ip} appears to be a residential/clean IP.")
            except: self.vpn_result_var.set("Error reaching checking service.")
            finally: self.vpn_btn.configure(state="normal")
        threading.Thread(target=task, daemon=True).start()

    def fetch_network_interfaces(self):
        try:
            interfaces = psutil.net_if_addrs()
            stats = psutil.net_if_stats()
            output = ""
            for name, addrs in interfaces.items():
                is_up = stats[name].isup if name in stats else False
                status = "UP" if is_up else "DOWN"
                output += f"--- {name} [{status}] ---\n"
                for addr in addrs:
                    if addr.family == socket.AF_INET: output += f"  IPv4: {addr.address}\n"
                    elif addr.family == psutil.AF_LINK: output += f"  MAC:  {addr.address}\n"
                output += "\n"
            self.net_text.configure(state="normal")
            self.net_text.delete("0.0", "end")
            self.net_text.insert("end", output.strip())
            self.net_text.configure(state="disabled")
        except: pass

    def append_text(self, widget, text):
        widget.configure(state="normal")
        widget.insert("end", text)
        widget.see("end")
        widget.configure(state="disabled")

    # ==========================================
    # HISTORY & DATA EXPORT
    # ==========================================
    def load_history(self):
        try:
            if os.path.exists("ip_history.json"):
                with open("ip_history.json", "r") as f: self.history = json.load(f)
        except: self.history = []
            
    def save_history(self):
        try:
            with open("ip_history.json", "w") as f: json.dump(self.history, f, indent=2)
        except: pass
            
    def add_to_history(self, data):
        entry = {
            "timestamp": datetime.now().isoformat(),
            "ip": data.get("query"),
            "city": data.get("city"),
            "country": data.get("country"),
            "isp": data.get("isp")
        }
        self.history.append(entry)
        if len(self.history) > 100: self.history = self.history[-100:]
        self.save_history()
        self.update_history_display()
        
    def update_history_display(self):
        if hasattr(self, 'history_text'):
            self.history_text.configure(state="normal")
            self.history_text.delete("0.0", "end")
            if self.history:
                self.history_text.insert("0.0", "IP History (Last 100 entries):\n\n")
                for entry in reversed(self.history):
                    self.history_text.insert("end", f"[{entry['timestamp'][:19]}] {entry['ip']} - {entry['city']}, {entry['country']}\n")
            else: self.history_text.insert("0.0", "No history found.")
            self.history_text.configure(state="disabled")

    # ==========================================
    # MISC UTILS
    # ==========================================
    def copy_ip(self):
        ip = self.ip_var.get()
        if ip and ip not in ("---.---.---.---", "Fetching...", "⚠️ Error"):
            self.root.clipboard_clear()
            self.root.clipboard_append(ip)
            self.status_var.set("📋 IP copied to clipboard!")

    def show_map(self):
        lat, lon = self.details_vars["Latitude"].get(), self.details_vars["Longitude"].get()
        if lat in ("---", "Unknown"): return
        try:
            m = folium.Map(location=[float(lat), float(lon)], zoom_start=12)
            folium.Marker([float(lat), float(lon)], popup=self.ip_var.get(), icon=folium.Icon(color='red')).add_to(m)
            map_file = f"ip_location_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            m.save(map_file)
            webbrowser.open(map_file)
        except Exception as e: messagebox.showerror("Map Error", str(e))

    def set_auto_refresh(self, value):
        if value == "Off": self.auto_refresh_running = False
        else:
            self.refresh_interval = int(value.replace("s", ""))
            self.auto_refresh_running = True
            threading.Thread(target=self.auto_refresh_loop, daemon=True).start()
            
    def auto_refresh_loop(self):
        while self.auto_refresh_running:
            time.sleep(self.refresh_interval)
            if self.auto_refresh_running: self.root.after(0, self.start_fetch_thread)

    def toggle_theme(self):
        if self.dark_mode: ctk.set_appearance_mode("Light")
        else: ctk.set_appearance_mode("Dark")
        self.dark_mode = not self.dark_mode

    def dns_lookup(self):
        lookup_window = ctk.CTkToplevel(self.root)
        lookup_window.title("DNS Lookup")
        lookup_window.geometry("550x450")
        lookup_window.transient(self.root)
        frame = ctk.CTkFrame(lookup_window)
        frame.pack(fill=ctk.BOTH, expand=True, padx=20, pady=20)
        ctk.CTkLabel(frame, text="Enter IP or Domain:", font=("Segoe UI", 16, "bold")).pack(anchor=ctk.W)
        entry_frame = ctk.CTkFrame(frame, fg_color="transparent")
        entry_frame.pack(fill=ctk.X, pady=15)
        lookup_entry = ctk.CTkEntry(entry_frame, font=("Segoe UI", 14), placeholder_text="e.g. google.com")
        lookup_entry.pack(side=ctk.LEFT, expand=True, fill=ctk.X, padx=(0, 10))
        result_text = ctk.CTkTextbox(frame, wrap="word", font=("Courier", 13))
        result_text.pack(fill=ctk.BOTH, expand=True, pady=(0, 10))
        def perform_lookup():
            query = lookup_entry.get().strip()
            if not query: return
            try:
                result_text.configure(state="normal")
                result_text.delete("0.0", "end")
                result_text.insert("end", f"Looking up: {query}\n\n")
                try: result_text.insert("end", f"Resolved IP: {socket.gethostbyname(query)}\n")
                except: result_text.insert("end", "Could not resolve to IP\n")
                try:
                    hostname = socket.gethostbyaddr(query)
                    result_text.insert("end", f"Hostname: {hostname[0]}\n")
                    result_text.insert("end", f"Aliases: {', '.join(hostname[1])}\n")
                except: result_text.insert("end", "No reverse DNS record found\n")
            except Exception as e: result_text.insert("end", f"Error: {e}")
            finally: result_text.configure(state="disabled")
        ctk.CTkButton(entry_frame, text="🔍 Lookup", command=perform_lookup, width=100).pack(side=ctk.RIGHT)

    def compare_ips(self):
        compare_window = ctk.CTkToplevel(self.root)
        compare_window.title("Compare IPs")
        compare_window.geometry("650x480")
        compare_window.transient(self.root)
        frame = ctk.CTkFrame(compare_window)
        frame.pack(fill=ctk.BOTH, expand=True, padx=20, pady=20)
        ctk.CTkLabel(frame, text="Compare IP Information", font=("Segoe UI", 18, "bold")).pack(anchor=ctk.W)
        current_info = f"Current IP: {self.ip_var.get()}\nLocation: {self.details_vars['City'].get()}, {self.details_vars['Country'].get()}"
        current_text = ctk.CTkTextbox(frame, wrap="word", font=("Courier", 13), height=80)
        current_text.pack(fill=ctk.X, pady=(10, 10))
        current_text.insert("0.0", current_info)
        current_text.configure(state="disabled")
        compare_frame = ctk.CTkFrame(frame, fg_color="transparent")
        compare_frame.pack(fill=ctk.X, pady=(0, 10))
        compare_entry = ctk.CTkEntry(compare_frame, font=("Segoe UI", 14), placeholder_text="e.g. 1.1.1.1")
        compare_entry.pack(side=ctk.LEFT, expand=True, fill=ctk.X, padx=(0, 10))
        result_text = ctk.CTkTextbox(frame, wrap="word", font=("Courier", 13))
        result_text.pack(fill=ctk.BOTH, expand=True)
        def compare_ip():
            compare_ip = compare_entry.get().strip()
            if not compare_ip: return
            try:
                result_text.configure(state="normal")
                result_text.delete("0.0", "end")
                data = requests.get(f"http://ip-api.com/json/{compare_ip}", timeout=10).json()
                if data.get("status") == "success":
                    result_text.insert("end", f"IP: {data.get('query')}\nLocation: {data.get('city')}, {data.get('country')}\n")
                    if data.get('query') == self.ip_var.get(): result_text.insert("end", "\n✓ This is your current IP!")
                else: result_text.insert("end", f"Error: {data.get('message')}")
            except Exception as e: result_text.insert("end", f"Error: {e}")
            finally: result_text.configure(state="disabled")
        ctk.CTkButton(compare_frame, text="🔍 Compare", command=compare_ip, width=100).pack(side=ctk.RIGHT)

    def export_data(self): messagebox.showinfo("Export", "Check history log!")
    def export_history(self): messagebox.showinfo("Export", "Check history log!")
    
    def show_help(self):
        msg = "Welcome to Ultimate Network Suite!\n\n" \
              "• Dashboard: Shows your public and local IP, alongside weather and map data.\n" \
              "• Network Tools: Monitor bandwidth live, scan local network for connected devices, run a speedtest, view interfaces, or run a visual traceroute.\n" \
              "• Security & Info: Check domain WHOIS data, calculate subnets, run a port scan, lookup MAC vendors, and verify data breaches.\n\n" \
              "Please use these tools responsibly on networks you own or have permission to test."
        messagebox.showinfo("Usage Instructions", msg)

    def show_terms(self):
        msg = "Terms of Use\n\n" \
              "By using this software, you agree to the following terms:\n" \
              "1. Educational & Diagnostic Use Only.\n" \
              "2. You may not use this tool for unauthorized network scanning, DDoS, or malicious activities.\n" \
              "3. The developer (kyte) holds no liability for any misuse or damages caused by this software."
        messagebox.showinfo("Terms of Use", msg)
        
    def show_privacy(self):
        msg = "Privacy Policy\n\n" \
              "1. This application runs entirely locally on your machine.\n" \
              "2. IP History logs are stored locally in 'ip_history.json'.\n" \
              "3. No personal data or search queries are collected by the developer.\n" \
              "4. External APIs (ip-api, wttr.in, macvendors, etc.) may process your queries as per their own policies."
        messagebox.showinfo("Privacy Policy", msg)

    def show_about(self): 
        messagebox.showinfo("About", "Ultimate Network Suite v1.0\nDeveloped by kyte")

if __name__ == "__main__":
    root = ctk.CTk()
    app = IPTrackerApp(root)
    root.mainloop()