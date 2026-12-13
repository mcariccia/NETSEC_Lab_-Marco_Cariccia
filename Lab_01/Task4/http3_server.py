import asyncio
from aioquic.asyncio import serve
from aioquic.quic.configuration import QuicConfiguration
from aioquic.h3.connection import H3Connection
from aioquic.h3.events import HeadersReceived, DataReceived
from aioquic.asyncio.protocol import QuicConnectionProtocol

from http.server import HTTPServer, BaseHTTPRequestHandler
import ssl
import hashlib
import http
import threading
from urllib.parse import urlparse, parse_qs

H3_ALPN = ['h3']

def get_ssl_context(certfile, keyfile):
    context = ssl.SSLContext(ssl.PROTOCOL_TLSv1_2)
    context.load_cert_chain(certfile, keyfile)
    context.set_ciphers("@SECLEVEL=1:ALL")
    return context


class MyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        
        if parsed.path == '/':
            self.send_response(200)
            self.send_header('Alt-Svc', b'h3=":4433"')
            self.send_header(b'content-type', b'text/plain')
            self.end_headers()
            self.wfile.write(b'OK')

        elif parsed.path == '/proto':
            self.send_response(200)
            self.send_header(b'content-type', b'text/plain')
            self.end_headers()
            protocol = self.request_version.encode()
            self.wfile.write(protocol)


class HTTP3Server(QuicConnectionProtocol):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.http = H3Connection(self._quic)

        self.stream_headers = {}
        self.stream_buffer = {}

    def quic_event_received(self, event):
        for http_event in self.http.handle_event(event):
            stream_id = http_event.stream_id
            if stream_id is None:
                continue

            if not isinstance(http_event, (HeadersReceived, DataReceived)):
                continue

            if isinstance(http_event, HeadersReceived):
                headers_dict = dict(http_event.headers)
                self.stream_headers[stream_id] = {
                    'method': headers_dict.get(b':method'),
                    'path': headers_dict.get(b':path')
                }
                self.stream_buffer[stream_id] = b''

            elif isinstance(http_event, DataReceived):
                if stream_id in self.stream_buffer:
                    self.stream_buffer[stream_id] += http_event.data

            if http_event.stream_ended:
                self.request(stream_id)

    def request(self, stream_id):
        req = self.stream_headers[stream_id]
        method = req.get('method')
        path = req.get('path')
        body_data = self.stream_buffer.pop(stream_id, b'')

        body_content = None

        if method == b'GET' and path == b'/':
            body_content = b'OK'
        elif method == b'GET' and path == b'/proto':
            body_content = b'HTTP/3'
        elif method == b'POST' and path == b'/hash':
            sha256 = hashlib.sha256(body_data).hexdigest()
            body_content = sha256.encode()

        if body_content is not None:
            self.http.send_headers(
                stream_id = stream_id,
                headers = [(b':status', b'200'), (b'content-type', b'text/plain')],
            )
            self.http.send_data(
                stream_id = stream_id,
                data = body_content,
                end_stream = True
            )
            self.transmit()

            self.stream_headers.pop(stream_id, None)


def tcp_ServerStarting():
    port = HTTPServer(('', 4433), MyHandler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile="cert.pem", keyfile="key.pem")
    port.socket = context.wrap_socket(port.socket, server_side=True)
    port.serve_forever()


async def main():
    t1 = threading.Thread(target=tcp_ServerStarting, daemon=True)
    t1.start()

    configuration = QuicConfiguration(is_client = False, alpn_protocols = H3_ALPN)
    configuration.load_cert_chain(certfile = "cert.pem", keyfile = "key.pem")

    await serve(
        "0.0.0.0",
        4433,
        configuration=configuration,
        create_protocol=HTTP3Server,
    )
    await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())
