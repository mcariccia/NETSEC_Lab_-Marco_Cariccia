from scapy.all import rdpcap
from scapy.layers.bluetooth import ATT_Handle_Value_Notification

pkts = rdpcap("extract.pcap")
pkt_dict = {}

for i, pkt in enumerate(pkts):
    if pkt.haslayer(ATT_Handle_Value_Notification):
        notification = pkt[ATT_Handle_Value_Notification]

        seq = int.from_bytes(notification.value[:2], "little")
        text = notification.value[2:]

        if seq not in pkt_dict:
            pkt_dict[seq] = text

word = b''
for seq in sorted(pkt_dict.keys()):
    word += pkt_dict[seq]

word = str(word)

_, flag= word.split("netsec{", 1)
flag, _ = flag.split("}", 1)

print("netsec{"+flag+"}")
