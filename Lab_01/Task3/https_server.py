from http.server import HTTPServer, BaseHTTPRequestHandler
import http.cookies
import secrets
import json
from urllib.parse import urlparse, parse_qs
import ssl  
import threading

user_database = {}   
active_sessions = {}  


class SessionManager:
    def __init__(self):
        self.cookie = http.cookies.SimpleCookie()

    def create_session_cookie(self, session_id=None):
        self.cookie["session"] = session_id
        self.cookie["session"]["path"] = "/"
        self.cookie["session"]["secure"] = True
        self.cookie["session"]["httponly"] = True
        self.cookie["session"]["samesite"] = "Lax"
        return self.cookie.output(header="").strip()

    def mock_request(self):
        cookie_header = self.create_session_cookie()
        print(f"Set-Cookie: {cookie_header}")
        parsed = http.cookies.SimpleCookie()
        parsed.load(cookie_header)
        cookie = parsed["session"]
        print(f"Session ID: {cookie.value}")
        print(f"Secure: {cookie['secure']}")
        print(f"HttpOnly: {cookie['httponly']}")
        print(f"SameSite: {cookie['samesite']}")




class Server(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed_url = urlparse(self.path) 

        if parsed_url.path == '/':
            self.send_response(200)
            self.end_headers()

        elif parsed_url.path == '/me':
            cookie_header = self.headers.get('Cookie')

            if not cookie_header:
                self.send_response(401)
                self.end_headers()
                return

            cookie = http.cookies.SimpleCookie(cookie_header)

            if "session" not in cookie:
                self.send_response(401)
                self.end_headers()
                return

            session_id = cookie["session"].value

            if session_id in active_sessions:
                username = active_sessions[session_id]
                json_string = json.dumps(username)
                
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json_string.encode('utf-8'))
            else:
                self.send_response(401)
                self.end_headers()
                return

        elif parsed_url.path == '/whoami':
            cert = self.connection.getpeercert()

            if not cert:
                self.send_response(401)
                self.end_headers()
                return

            common_name = ''
            for root in cert.get('subject', []):
                for key, value in root:
                    if key == 'commonName':
                        common_name = value

            self.send_response(200)
            self.send_header('Content-Type', 'text/plain')
            self.end_headers()
            self.wfile.write(common_name.encode('utf-8'))

    def do_POST(self):
        parsed_url = urlparse(self.path)

        if parsed_url.path == '/login':
            content_type = self.headers.get('Content-Type')
            if not content_type or not content_type.startswith('application/json'):
                self.send_response(415)  
                self.end_headers()
                return
            
            length = int(self.headers.get('Content-Length', 0))
            body_bytes = self.rfile.read(length)
            body_str = body_bytes.decode('utf-8')
            data_json = json.loads(body_str)
        
            user = data_json.get('user')
            password = data_json.get('password')

            if password == 'netsec':
                dict_login = {
                    'user': user,
                    'password': password
                }

                dict_user = {
                    'user': user
                }

                user_database[user] = dict_login

                session_id = secrets.token_hex(16)
                active_sessions[session_id] = dict_user
                
                manager = SessionManager()
                cookie_string = manager.create_session_cookie(session_id)

                json_response = json.dumps(dict_login)

                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Set-Cookie', cookie_string)
                self.end_headers()
                self.wfile.write(json_response.encode('utf-8'))
            else:
                self.send_response(401)  
                self.end_headers()

        else:
            self.send_response(404)
            self.end_headers()


def main_ServerStarting():
    port = HTTPServer(('', 8443), Server)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile="cert.pem", keyfile="key.pem")
    port.socket = context.wrap_socket(port.socket, server_side=True)
    port.serve_forever()

            
def mTLSServerStarting():
    port = HTTPServer(('', 8444), Server)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile="cert.pem", keyfile="key.pem")
    
    context.verify_mode = ssl.CERT_REQUIRED
    context.load_verify_locations(cafile="ca.crt")
    
    port.socket = context.wrap_socket(port.socket, server_side=True)
    port.serve_forever() 


if __name__ == "__main__":
    t1 = threading.Thread(target=main_ServerStarting)
    t2 = threading.Thread(target=mTLSServerStarting)

    t1.start()
    t2.start()