import html
import json
import os
import signal
import sys
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(os.environ["PORT"])
BACKEND_URL = os.environ["BACKEND_URL"]
BACKEND_HEALTH_URL = os.environ["BACKEND_HEALTH_URL"]
IMAGE_URL = os.environ["IMAGE_URL"]
IMAGE_PATH = os.environ["IMAGE_PATH"]
IMAGE_MAX_AGE = int(os.environ["IMAGE_MAX_AGE"])
is_healthy = True

HTML = """<!DOCTYPE html>
<html>
  <head>
    <meta charset="utf-8">
    <title>Todo app</title>
  </head>
  <body>
    <h1>Todo app</h1>
    <img src="/image" width="600">
    <form method="post" action="/todos">
    <h3>Write new todos here:</h3>
      <input type="text" name="todo" maxlength="140">
      <button type="submit">Send</button>
    </form>
    <form method="post" action="/break">
      <button type="submit" style="background-color: red; color: white;">Break the app</button>
    </form>
    <ul>
{todos}
    </ul>
    <script>
      async function markDone(id) {
        try {
          const response = await fetch("/todos/" + id, { method: "PUT" });
          if (!response.ok) throw new Error(response.status);
          location.reload();
        } catch (error) {
          alert("Could not mark todo as done.");
        }
      }
    </script>
  </body>
</html>
"""


def refresh_image():
    if os.path.exists(IMAGE_PATH) and time.time() - os.path.getmtime(IMAGE_PATH) < IMAGE_MAX_AGE:
        return
    try:
        urllib.request.urlretrieve(IMAGE_URL, IMAGE_PATH + ".tmp")
        os.replace(IMAGE_PATH + ".tmp", IMAGE_PATH)
    except Exception as e:
        print(f"Could not fetch a new image: {e}", flush=True)


def get_todos():
    try:
        with urllib.request.urlopen(BACKEND_URL) as r:
            return json.load(r)
    except Exception as e:
        print(f"Could not fetch todos: {e}", flush=True)
        return []


def render_todo(todo):
    content = html.escape(todo["content"])
    if todo["done"]:
        return f"<li><s>{content}</s> Done</li>"
    return f'<li>{content} <button onclick="markDone({todo["id"]})">Mark done</button></li>'


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/healthz":
            self.send_response(200 if is_healthy else 500)
            self.end_headers()
            return
        if self.path == "/readyz":
            try:
                with urllib.request.urlopen(BACKEND_HEALTH_URL, timeout=2):
                    status = 200
            except (urllib.error.URLError, TimeoutError) as e:
                print(f"Backend is not ready: {e}", flush=True)
                status = 503
            self.send_response(status)
            self.end_headers()
            return
        if self.path == "/":
            refresh_image()
            items = "".join(render_todo(todo) for todo in get_todos())
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML.replace("{todos}", items).encode())
        elif self.path == "/image":
            with open(IMAGE_PATH, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_error(404)

    def do_POST(self):
        global is_healthy
        if self.path != "/break":
            self.send_error(404)
            return
        is_healthy = False
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(
            b"System Failure - The Todo App is currently unhealthy. Please wait for recovery."
        )


signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))

print(f"Server started in port {PORT}", flush=True)
HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
