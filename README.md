# 🌐 Ultimate Network Suite
**Developed by Kyte | Version 1.0**

![Python](https://img.shields.io/badge/Python-3.x-blue.svg)
![CustomTkinter](https://img.shields.io/badge/GUI-CustomTkinter-00d2ff.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

**Ultimate Network Suite** is a modern, high-performance desktop application designed to be your all-in-one Swiss Army Knife for networking and security. Built with Python and CustomTkinter, it features a sleek dark-mode UI with a rich set of network diagnostics, analysis, and tracking tools.

---

## ✨ Features

### 🖥️ Dashboard
*   **IP Geolocation**: Instantly fetch your Public & Local IP, ISP, Latitude/Longitude, and detailed geographic data.
*   **Weather Integration**: Automatically fetch real-time weather data for your IP's location.
*   **Map Visualization**: Plot your IP coordinates on a high-res interactive Map using Folium.

### 🔌 Network Tools
*   **Live Bandwidth Monitor**: Real-time display of your current download and upload speeds.
*   **LAN Scanner**: Perform an ARP scan to discover devices connected to your local network.
*   **Network Speedtest**: Built-in accurate speed test for measuring ping, download, and upload speeds.
*   **Network Interfaces**: View all active local adapters (Wi-Fi, Ethernet), their IPv4, and MAC addresses.
*   **Visual Traceroute**: Trace the route your packets take to a destination and automatically visualize the geographic hops on an interactive map.

### 🛡️ Security & Info
*   **WHOIS Domain Lookup**: Fetch domain registrar data, creation/expiration dates, and ownership details.
*   **Subnet Calculator**: Calculate network boundaries, broadcast addresses, and usable host ranges from CIDR notations.
*   **Port Scanner**: Check common ports (80, 443, 22, 3389, etc.) for vulnerabilities or open services.
*   **MAC Vendor Lookup**: Instantly determine the hardware manufacturer from any MAC address.
*   **VPN / Proxy Checker**: Detect if an IP address belongs to a known VPN, proxy, or datacenter.
*   **Data Breach Checker**: Securely verify if your email or phone number has been exposed in a known data breach via HaveIBeenPwned.

### 📜 History & Logs
*   **Automated Tracking**: Keep a secure, local JSON history of all IP addresses and locations you track.

---

## 🚀 Installation & Setup

1. **Clone the repository** (or download the source code).
2. **Install Python 3.8+** (Ensure `pip` is added to your PATH).
3. **Install the required dependencies** using the provided `requirements.txt`:
   ```bash
   pip install -r requirements.txt
   ```
4. **Run the application**:
   ```bash
   python ip_tracker.py
   ```

---

## 🛠️ Built With

*   **[CustomTkinter](https://github.com/TomSchimansky/CustomTkinter)** - For the sleek, modern UI.
*   **[ip-api.com](https://ip-api.com/)** - For lightning-fast IP Geolocation.
*   **[speedtest-cli](https://github.com/sivel/speedtest-cli)** - For accurate bandwidth testing.
*   **[psutil](https://github.com/giampaolo/psutil)** - For cross-platform system network utilization.
*   **[Folium](https://python-visualization.github.io/folium/)** - For mapping IP coordinates and traceroute hops.

---

## ⚖️ Disclaimer & Terms of Use

This tool is designed for **educational and diagnostic purposes only**. 
You may not use this tool for malicious activities, unauthorized scanning of networks you do not own, or DDoS attacks. By using this software, you agree to take full responsibility for your actions. 

---

<p align="center">
  <b>Developed with ❤️ by kyte</b>
</p>
