from http.server import HTTPServer, BaseHTTPRequestHandler
import json
from urllib.parse import urlparse, parse_qs

database_notes = {}     
id_counter = 1          


class Server(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed_url = urlparse(self.path)   
        
        query_param = parse_qs(parsed_url.query) 

        if parsed_url.path == '/':          
            self.send_response(200)
            self.send_header('Content-Type', 'text/html')
            self.end_headers()
            self.wfile.write(b'Accesso Completato. Sei nella pagina principale!')

        elif parsed_url.path == '/echo':
            message = query_param.get('msg', [''])[0]
            dict_message = {'msg': message}

            json_string = json.dumps(dict_message)

            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json_string.encode('utf-8'))

        elif parsed_url.path.startswith('/notes/'):
            parts = parsed_url.path.split('/')

            if len(parts) == 3 and parts[2].isdigit():
                note_id = int(parts[2])

                if note_id in database_notes:
                    note = database_notes[note_id]
                    json_string = json.dumps(note)

                    self.send_response(200)
                    self.send_header('Content-Type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json_string.encode('utf-8')) 
                else: 
                    self.send_response(404)
                    self.send_header('Content-Type', 'text/html')
                    self.end_headers()
                    self.wfile.write(b'Errore, id non trovato!')
            else:
                self.send_response(404)
                self.send_header('Content-Type', 'text/html')
                self.end_headers()
                self.wfile.write(b'Errore, id non trovato!')

        else:
            self.send_response(404)
            self.send_header('Content-Type', 'text/html')
            self.end_headers()
            self.wfile.write(b'Accesso Negato. Hai seguito il percorso sbagliato!')
            

    def do_POST(self):
        global id_counter
        parsed_url = urlparse(self.path)

        if parsed_url.path == '/notes':
            content_type = self.headers.get('Content-Type', '')
            if not content_type.startswith('application/json'):
                self.send_response(415)  
                self.end_headers()
                return

            try:
                length = int(self.headers.get('Content-Length', 0))
                body_bytes = self.rfile.read(length)
                body_str = body_bytes.decode('utf-8')
                data = json.loads(body_str)
            except Exception:
                self.send_response(400)
                self.end_headers()
                return
            
            if not isinstance(data, dict) or 'text' not in data or not isinstance(data['text'], str):
                self.send_response(400)
                self.end_headers()
                return

            text = data['text']

            new_id = id_counter
            dict_message = {
                'id': new_id,
                'text': text
            }
            database_notes[new_id] = dict_message
            id_counter += 1  

            dict_response = {"id": new_id}
            json_string = json.dumps(dict_response)

            self.send_response(201) 
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json_string.encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()

    def do_DELETE(self):
        parsed_url = urlparse(self.path)

        if parsed_url.path.startswith('/notes/'):
            parts = parsed_url.path.split('/')
            
            if len(parts) == 3 and parts[2].isdigit():
                note_id = int(parts[2])

                if note_id in database_notes:
                    del database_notes[note_id]
                    self.send_response(204)  
                    self.end_headers()
                else:
                    self.send_response(404)
                    self.end_headers()
            else:
                self.send_response(404)
                self.send_header('Content-Type', 'text/html')
                self.end_headers()
                self.wfile.write(b'Errore, id non trovato!')

    def do_PUT(self):
        parsed_url = urlparse(self.path)

        if parsed_url.path.startswith('/notes'):
            self.send_response(405)  
            self.send_header('Content-Type', 'text/html')
            self.end_headers()
            self.wfile.write(b'Accesso Negato. Usato il comando PUT!')


if __name__ == "__main__":
    port = HTTPServer(('', 8080), Server)
    port.serve_forever()