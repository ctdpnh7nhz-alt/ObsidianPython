from obsidian_sdk import Server

server = Server(port=8000)  # Development only; binds to localhost.
server.page("/", "Hello from a local page")
server.api("/status", online=True)
print("Open http://127.0.0.1:8000, then press Ctrl+C to stop")
server.start()
