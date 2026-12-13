from socketserver import BaseRequestHandler, ThreadingTCPServer

class handler(BaseRequestHandler):
    buffer = b''  

    def handle_set(self, msg) -> bytes:
        parts = msg.strip().split(b' ', 2)
        if len(parts) < 3:
            return b'ERR\n'

        _, key, value = parts
        self.server.store[key] = value  
        return b'OK\n'

    def handle_get(self, msg):
        parts = msg.strip().split(b' ', 1)

        if len(parts) < 2:
            return b'ERR\n'

        _, key = parts

        if key not in self.server.store:
            return b'NOT_FOUND\n'
        return self.server.store[key] + b'\n'

    def handle(self):
        while True:
            chunk = self.request.recv(1024)
            
            self.buffer += chunk  

            while b'\n' in self.buffer:
                msg, self.buffer = self.buffer.split(b'\n', 1)
                msg += b'\n'  
                print(msg)
                
                if msg == b'PING\n':
                    msg = b'PONG\n'
                elif msg[:5] == b'ECHO ':
                    msg = msg[5:]
                elif msg[:4] == b'SET ':
                    msg = self.handle_set(msg)
                elif msg[:4] == b'GET ':
                    msg = self.handle_get(msg)
                else:
                    msg = b'ERR\n'

                self.request.send(msg)


with ThreadingTCPServer(('0.0.0.0', 9001), handler) as server:
    server.store = {}        
    server.serve_forever()   