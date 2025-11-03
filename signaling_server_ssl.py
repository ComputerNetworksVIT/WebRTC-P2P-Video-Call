# signaling_server_ssl.py
import asyncio
import json
import logging
import websockets
import ssl
import socket

logging.basicConfig(level=logging.INFO)
ROOMS = {}
CONN_IDS = {}

async def handler(ws):
    try:
        msg = await ws.recv()
    except websockets.exceptions.ConnectionClosedOK:
        return
    except Exception:
        return

    try:
        data = json.loads(msg)
    except Exception:
        await ws.close()
        return

    if data.get("cmd") != "join" or "room" not in data or "id" not in data:
        await ws.send(json.dumps({"error": "first message must be join with room and id fields"}))
        await ws.close()
        return

    room = data["room"]
    client_id = data["id"]
    logging.info("Client %s joining room %s", client_id, room)

    conns = ROOMS.setdefault(room, [])
    for peer in list(conns):
        peer_id = CONN_IDS.get(peer)
        if peer_id:
            try:
                await ws.send(json.dumps({"type": "existing", "id": peer_id}))
            except websockets.exceptions.ConnectionClosed:
                if peer in ROOMS.get(room, []):
                    ROOMS[room].remove(peer)

    if len(conns) >= 2:
        await ws.send(json.dumps({"error": "room full"}))
        await ws.close()
        return

    for peer in list(conns):
        try:
            await peer.send(json.dumps({"type": "join", "id": client_id}))
        except websockets.exceptions.ConnectionClosed:
            if peer in ROOMS.get(room, []):
                ROOMS[room].remove(peer)

    conns = ROOMS.setdefault(room, [])
    conns.append(ws)
    CONN_IDS[ws] = client_id
    ROOMS[room] = conns

    try:
        await notify_peer_count(room)

        async for raw in ws:
            try:
                message = json.loads(raw)
            except Exception:
                logging.warning("Non-JSON message; ignoring")
                continue

            peers = list(ROOMS.get(room, []))
            for peer in peers:
                if peer is ws:
                    continue
                try:
                    await peer.send(json.dumps(message))
                except websockets.exceptions.ConnectionClosed:
                    logging.info("Peer closed while sending; removing from room %s", room)
                    if peer in ROOMS.get(room, []):
                        ROOMS[room].remove(peer)
    except websockets.exceptions.ConnectionClosed:
        logging.info("Client %s disconnected from room %s", client_id, room)
    finally:
        conns = ROOMS.get(room, [])
        if ws in conns:
            conns.remove(ws)
        if ws in CONN_IDS:
            CONN_IDS.pop(ws)
        if not conns and room in ROOMS:
            ROOMS.pop(room, None)
        else:
            ROOMS[room] = conns
        await notify_peer_count(room)

async def notify_peer_count(room):
    conns = ROOMS.get(room, [])
    payload = json.dumps({"type": "peercount", "count": len(conns)})
    to_remove = []
    for c in list(conns):
        try:
            await c.send(payload)
        except websockets.exceptions.ConnectionClosed:
            logging.info("Peer closed while notifying; scheduling removal from room %s", room)
            to_remove.append(c)

    for c in to_remove:
        if c in conns:
            conns.remove(c)

    if not conns and room in ROOMS:
        ROOMS.pop(room, None)
    else:
        ROOMS[room] = conns

if __name__ == "__main__":
    import argparse

    # Get local IP
    hostname = socket.gethostname()
    local_ip = socket.gethostbyname(hostname)

    parser = argparse.ArgumentParser(description="WebSocket signaling server with SSL")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind")
    parser.add_argument("--port", type=int, default=8765, help="Port to bind")
    parser.add_argument("--certfile", default="certs/cert.pem", help="SSL certificate file")
    parser.add_argument("--keyfile", default="certs/key.pem", help="SSL key file")
    args = parser.parse_args()

    # Create SSL context
    ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ssl_context.load_cert_chain(args.certfile, args.keyfile)

    async def main():
        async with websockets.serve(handler, args.host, args.port, ssl=ssl_context):
            print(f"\n{'='*70}")
            print(f"🔒 Secure Signaling Server (WSS) Started")
            print(f"{'='*70}")
            print(f"   Local:  wss://localhost:{args.port}")
            print(f"   Phone:  wss://{local_ip}:{args.port}")
            print(f"{'='*70}\n")
            await asyncio.Future()

    asyncio.run(main())
