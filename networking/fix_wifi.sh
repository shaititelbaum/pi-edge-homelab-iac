#!/bin/bash
# ==============================================================================
# Self-Healing Linux Wireless Router & Kernel Driver Recovery Script
# Solves USB MediaTek (mt7921u) radio hangs and NetworkManager hijack conflicts
# Executed automatically on @reboot and during interface recovery checks.
# ==============================================================================
set -u

echo "[1/7] Stopping and masking conflicting DNS/DHCP services (dnsmasq)..."
sudo systemctl stop dnsmasq 2>/dev/null
sudo systemctl mask dnsmasq 2>/dev/null

echo "[2/7] Unblocking RFKill wireless states..."
sudo rfkill unblock wifi

echo "[3/7] Hot-reloading MediaTek mt7921u USB kernel module..."
sudo modprobe -r mt7921u
sleep 2
sudo modprobe mt7921u

echo "[4/7] Waiting 5s for USB bus & udev interface re-enumeration..."
sleep 5

echo "[5/7] Decoupling wlan1 from NetworkManager control..."
sudo nmcli device set wlan1 managed no

echo "[6/7] Enforcing iptables NAT MASQUERADE and FORWARD rules (wlan1 -> eth0)..."
sudo iptables -t nat -C POSTROUTING -o eth0 -j MASQUERADE 2>/dev/null || \
    sudo iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE
sudo iptables -C FORWARD -i wlan1 -j ACCEPT 2>/dev/null || \
    sudo iptables -A FORWARD -i wlan1 -j ACCEPT

echo "[7/7] Restarting DHCP (udhcpd) and Access Point (hostapd) daemons..."
sudo systemctl restart udhcpd.service
sudo systemctl restart hostapd.service

echo "Done! Current interface status for wlan1:"
nmcli device status | grep wlan1
