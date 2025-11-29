import socket, requests, json, urllib.parse
from flask import Flask, Response

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip

def passIP():
    app = Flask(__name__)

    @app.route('/text/mytext')
    def serve_text():
        return Response("Hello ESP32!", mimetype='text/plain')

    local_ip = str(socket.gethostbyname(socket.getfqdn()))
    print(str(local_ip))
    
    app.run(host='http://192.168.22.32', port=5000, debug=False)


passIP()
