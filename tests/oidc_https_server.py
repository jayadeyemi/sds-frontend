#!/usr/bin/env python3

import argparse
import json
import ssl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse


class OidcHandler(BaseHTTPRequestHandler):
    own = ""
    peer = ""

    def log_message(self, *_args):
        return

    def send_json(self, status, payload, headers=None):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/.well-known/openid-configuration":
            split = parse_qs(parsed.query).get("layout", ["same"])[0] == "split"
            endpoint = self.peer if split else self.own
            self.send_json(200, {
                "issuer": self.own,
                "authorization_endpoint": f"{endpoint}/authorize",
                "token_endpoint": f"{endpoint}/token",
                "jwks_uri": f"{endpoint}/jwks",
                "userinfo_endpoint": f"{endpoint}/userinfo",
                "response_types_supported": ["code"],
                "subject_types_supported": ["public"],
                "id_token_signing_alg_values_supported": ["RS256"],
                "token_endpoint_auth_methods_supported": ["client_secret_basic"],
            })
        elif parsed.path == "/jwks":
            self.send_json(200, {"keys": []})
        elif parsed.path == "/userinfo":
            if self.headers.get("Authorization") != "Bearer synthetic-access-token":
                self.send_json(401, {"error": "invalid_token"})
                return
            self.send_json(200, {"sub": "synthetic-user", "email": "synthetic-user@example.invalid"})
        elif parsed.path == "/redirect-start":
            self.send_response(302)
            self.send_header("Location", f"{self.peer}/redirect-target")
            self.send_header("Content-Length", "0")
            self.end_headers()
        elif parsed.path == "/redirect-target":
            self.send_json(200, {
                "authorization": self.headers.get("Authorization", ""),
                "cookie": self.headers.get("Cookie", ""),
            })
        elif parsed.path == "/digest":
            observed = self.headers.get("Authorization", "")
            self.send_json(401, {"error": "authentication_required"}, {
                "WWW-Authenticate": 'Digest realm="fixture", nonce="synthetic", algorithm=SHA-256',
                "X-Observed-Authorization": observed,
            })
        elif parsed.path in ("/authorize", "/ready"):
            self.send_json(200, {"ready": True})
        else:
            self.send_json(404, {"error": "not_found"})

    def do_POST(self):
        if urlparse(self.path).path != "/token":
            self.send_json(404, {"error": "not_found"})
            return
        length = int(self.headers.get("Content-Length", "0"))
        fields = parse_qs(self.rfile.read(length).decode())
        expected = "Basic c3ludGhldGljLWNsaWVudDpzeW50aGV0aWMtc2VjcmV0"
        if self.headers.get("Authorization") != expected or fields.get("code") != ["synthetic-code"]:
            self.send_json(401, {"error": "invalid_client"})
            return
        self.send_json(200, {
            "access_token": "synthetic-access-token",
            "token_type": "Bearer",
            "expires_in": 300,
        })


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--own", required=True)
    parser.add_argument("--peer", required=True)
    parser.add_argument("--cert", required=True)
    parser.add_argument("--key", required=True)
    args = parser.parse_args()
    handler = type("ConfiguredOidcHandler", (OidcHandler,), {"own": args.own, "peer": args.peer})
    server = ThreadingHTTPServer(("0.0.0.0", 8443), handler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(certfile=args.cert, keyfile=args.key)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
