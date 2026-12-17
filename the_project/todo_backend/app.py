import json
import os
import signal
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

import psycopg

PORT = int(os.environ["PORT"])


def query(sql, params=()):
    with psycopg.connect(autocommit=True) as conn:
        cur = conn.execute(sql, params)
        return cur.fetchall() if cur.description else None


def init_db():
    while True:
        try:
            query("CREATE TABLE IF NOT EXISTS todos (id SERIAL PRIMARY KEY, content TEXT NOT NULL)")
            query("ALTER TABLE todos ADD COLUMN IF NOT EXISTS done BOOLEAN NOT NULL DEFAULT FALSE")
            return
        except psycopg.OperationalError as e:
            print(f"Waiting for database: {e}", flush=True)
            time.sleep(2)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")
            return
        if self.path == "/healthz":
            try:
                query("SELECT 1")
            except psycopg.Error as e:
                print(f"Database health check failed: {e}", flush=True)
                self.send_response(503)
                self.end_headers()
                return
            self.send_response(200)
            self.end_headers()
            return
        if self.path != "/todos":
            self.send_error(404)
            return
        todos = [
            {"id": row[0], "content": row[1], "done": row[2]}
            for row in query("SELECT id, content, done FROM todos ORDER BY id")
        ]
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(todos).encode())

    def do_POST(self):
        if self.path != "/todos":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", 0))
        todo = parse_qs(self.rfile.read(length).decode()).get("todo", [""])[0].strip()
        if not todo or len(todo) > 140:
            print(f"Rejected todo ({len(todo)} characters): {todo}", flush=True)
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b"Todo must be 1-140 characters\n")
            return
        query("INSERT INTO todos (content) VALUES (%s)", (todo,))
        print(f"Added todo: {todo}", flush=True)
        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()

    def do_PUT(self):
        prefix = "/todos/"
        todo_id = self.path[len(prefix):] if self.path.startswith(prefix) else ""
        if not todo_id.isdecimal():
            self.send_error(404)
            return
        if not query(
            "UPDATE todos SET done = TRUE WHERE id = %s RETURNING id",
            (int(todo_id),),
        ):
            self.send_error(404)
            return
        self.send_response(204)
        self.end_headers()


signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))

init_db()
print(f"Server started in port {PORT}", flush=True)
HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()