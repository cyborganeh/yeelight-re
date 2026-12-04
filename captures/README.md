# Captures

The sample transactions in this folder are **synthetic examples** that follow the
protocol, not recordings from a physical unit. Use them as a format reference.

To record your own unit:

1. Install Wireshark/tshark.
2. Filter: `tcp.port == 55443 || udp.port == 1982`.
3. Run `yeelight-re` or the app, then save a `.pcapng`.
4. Do not commit pcap files that contain personal data (IP/MAC/name).
5. Add the model, `fw_ver`, and the contents of `support` to the filename/README.

Sample files:

- `ssdp-color2.txt` — discovery response.
- `session-color2.txt` — TCP session: get_prop, power, brightness, RGB, CT, flow, notifications.
- `music-mode.txt` — music mode flow over TCP + UDP.
