from socketserver import BaseRequestHandler, ThreadingTCPServer
import json
import zlib

def extract_json():
    with open("extract.json", "r") as f:
        pkts = json.load(f)  
        com = {}  

        for pkt in pkts:
            layers = pkt["_source"]["layers"]
            id_conn = layers["btle"]["btle.access_address"]
            btatt = layers["btatt"]

            valore_hex = btatt.get("btatt.value")
            if not valore_hex:
                continue

            opcode = btatt.get("btatt.opcode")
            data_byte = bytes.fromhex(valore_hex.replace(":", ""))

            com.setdefault(id_conn, {})

            if opcode == "0x0b" and len(data_byte) == 2:
                com[id_conn]["counter"] = data_byte
            elif opcode == "0x1b" and len(data_byte) == 4:
                com[id_conn]["challenge"] = data_byte
            elif opcode == "0x12" and len(data_byte) == 11:
                com[id_conn]["command"] = data_byte
            elif opcode == "0x1b" and len(data_byte) == 11:
                com[id_conn]["status"] = data_byte

        return com




class handler(BaseRequestHandler):
    buffer = b''  

    def handle(self):
        self.com = extract_json()
        
        while True:
            chunk = self.request.recv(1024)
            
            self.buffer += chunk  

            while b'\n' in self.buffer:
                msg, self.buffer = self.buffer.split(b'\n', 1)
                msg += b'\n'  
                
                if msg.startswith(b"NOTIFY 0x0034"):
                    _, _, challenge = msg.split(b" ", 2)
                    challenge = bytes.fromhex(challenge.decode().strip())

                    valid_com = []
                    for data in self.com.values():
                        if len(data) == 4:
                            valid_com.append(data)
                    first_data = valid_com[0]
                    first_7 = b"\x00" + first_data["counter"] + first_data["challenge"]
                    plaintext = first_7 + zlib.crc32(first_7).to_bytes(4, "little")
                    key = bytes(a ^ b for a, b in zip(plaintext, first_data["status"]))

                    text = []
                    for data in valid_com:
                        cmd_plain = bytes(a ^ b for a, b in zip(data["command"], key))
                        op = cmd_plain[0]
                        counter = int.from_bytes(cmd_plain[1:3], "little")
                        text.append((counter, op))

                    text.sort()
                    op_open = text[0][1]

                    if not hasattr(self.server, "counter"):
                        self.server.counter = text[-1][0]
                    self.server.counter += 2
                    new_counter = self.server.counter.to_bytes(2, "little")

                    new_7 = bytes([op_open]) + new_counter + challenge
                    new_plain = new_7 + zlib.crc32(new_7).to_bytes(4, "little")
                    new_cipher = bytes(a ^ b for a, b in zip(new_plain, key))

                    msg = f"WRITE 0x0037 {new_cipher.hex()}\n".encode()
                    self.request.send(msg)


with ThreadingTCPServer(('0.0.0.0', 9101), handler) as server:    
    server.serve_forever()   