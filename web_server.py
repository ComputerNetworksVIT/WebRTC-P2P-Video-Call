# web_server.py
from flask import Flask, render_template
import ssl
import socket

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/call')
def call():
    return render_template('call.html')

if __name__ == '__main__':
    import argparse
    
    # Get local IP
    hostname = socket.gethostname()
    local_ip = socket.gethostbyname(hostname)
    
    parser = argparse.ArgumentParser(description="WebRTC Video Call Web Server")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind")
    parser.add_argument("--port", type=int, default=8443, help="Port to bind")
    parser.add_argument("--certfile", default="certs/cert.pem", help="SSL certificate file")
    parser.add_argument("--keyfile", default="certs/key.pem", help="SSL key file")
    args = parser.parse_args()
    
    # Create SSL context
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(args.certfile, args.keyfile)
    
    print(f"\n{'='*70}")
    print(f"🔒 HTTPS Web Interface Available At:")
    print(f"{'='*70}")
    print(f"   On this PC:     https://localhost:{args.port}")
    print(f"   On your phone:  https://{local_ip}:{args.port}")
    print(f"{'='*70}")
    print(f"\n⚠️  IMPORTANT: You'll see a security warning - this is normal!")
    print(f"   Click 'Advanced' → 'Accept Risk and Continue' (Firefox)")
    print(f"   or 'Advanced' → 'Proceed to site' (Chrome)\n")
    
    app.run(host=args.host, port=args.port, ssl_context=context, debug=False)
