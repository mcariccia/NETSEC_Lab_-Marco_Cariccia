from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

last_token = ""

class OnionServer(BaseHTTPRequestHandler):

    def do_GET(self):
        parsed_url = urlparse(self.path)

        if parsed_url.path == '/':
            self.send_response(200)
            self.send_header('Content-Type', 'text/plain')
            self.end_headers()
            
        elif parsed_url.path == '/claim':
            self.send_response(200)
            self.send_header('Content-Type', 'text/plain')
            self.end_headers()
            self.wfile.write(last_token.encode('utf-8'))

        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        global last_token
        parsed_url = urlparse(self.path)

        if parsed_url.path == '/claim':
            length = int(self.headers.get('Content-Length', 0))
            body_bytes = self.rfile.read(length)
            last_token = body_bytes.decode('utf-8')

            self.send_response(200)
            self.send_header('Content-Type', 'text/plain')
            self.end_headers()
            
        else:
            self.send_response(404)
            self.end_headers()

def main():
    httpd = HTTPServer(('0.0.0.0', 8090), OnionServer)
    httpd.serve_forever()

if __name__ == "__main__":
    main()