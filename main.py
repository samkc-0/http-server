from socket import socket as Socket
from socket import AF_INET, SOCK_STREAM, SOL_SOCKET, SO_REUSEADDR, SO_REUSEPORT
import types
import selectors
from argparse import ArgumentParser
from pathlib import Path
from functools import partial

CHUNK_SIZE = 4096

HOST = "localhost"
PORT = 4221

# Canned Status Lines
OK = "HTTP/1.1 200 OK\r\n"
CREATED = "HTTP/1.1 201 Created\r\n"
NOT_FOUND = "HTTP/1.1 404 Not Found\r\n"

class Response:
    def __init__(self):
        self.__status_line: str = NOT_FOUND
        self.__headers: dict[str, str] = dict()
        self.body: str = ""

    @property
    def status_line(self):
        return self.__status_line

    @status_line.setter
    def status_line(self, value):
        if not value.endswith("\r\n"):
            raise ValueError("Invalid status line, no CRLF")
        self.__status_line = value

    def header(self, key, value):
        self.__headers[key] = value

    def __repr__(self):
        headers = "\r\n".join((
            f"{key}: {value}"
            for key, value
            in self.__headers.items()
        ))

        return f"""{self.__status_line}{headers}\r\n\r\n{self.body}"""


class Request:
    def __init__(self, buffer: bytearray):
        start, body = buffer.decode().split("\r\n\r\n", 1)
        request_line, headers = start.split("\r\n", 1)
        method, path, version = request_line.split(" ")
        self.request_line = request_line
        self.method = method
        self.path = path
        self.version = version
        self.headers = self.parse_headers(headers)
        self.body = self.parse_body(body)

    def parse_headers(self, headers):
        h = dict()
        for line in headers.split("\r\n"):
            if len(line.strip()) == 0:
                continue
            key, value = line.split(": ")
            h[key] = value
        return h

    def parse_body(self, body):
        n = int(self.headers.get("Content-Length", 0))
        return body[:n]


parser = ArgumentParser()
parser.add_argument("-d", "--directory")
args = parser.parse_args()
directory = Path(args.directory) if args.directory else Path(".")


def main():
    if not directory.is_dir():
        print(f"Invalid path: {args.directory}")

    selector = selectors.DefaultSelector()
    with Socket(AF_INET, SOCK_STREAM) as server:
        server.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
        server.setsockopt(SOL_SOCKET, SO_REUSEPORT, 1)
        server.bind((HOST, PORT))
        server.listen()
        server.setblocking(False)
        selector.register(server, selectors.EVENT_READ, data=None)
        while True:
            events = selector.select(timeout=None)
            for key, mask in events:

                # The only socket with data=None is the server,
                # so this is where you accept connections
                if key.data is None:
                    connection, client = server.accept()
                    print(f"Connection from client: {client}")
                    connection.setblocking(False)
                    data = types.SimpleNamespace(
                        addr=client,
                        recv_buffer=bytearray(),
                        send_buffer=bytearray(),
                    )
                    selector.register(
                        connection,
                        selectors.EVENT_READ,
                        data=data
                    )
                    continue

                # Any other event is an existing connection
                try:
                    new_mask = handle_connection(key, mask)
                    if new_mask != key.events:
                        selector.modify(key.fileobj, new_mask, key.data)

                except EOFError as e:
                    print(f"Closing connection to {key.data.addr} due to error: {e}")
                    selector.unregister(key.fileobj)
                    key.fileobj.close()

class Router:
    def __init__(self):
        self.routes = {}

    def make_route(self, path, method="GET", routes=None, handler=None):
        if routes is None:
            routes = self.routes
        head = routes

        for x in path.split("/"):
            if len(x) == 0:
                continue

            k = x if not x.startswith(":") else ":arg:"

            if k not in routes:
                routes[k] = {}
            routes = routes[k]

        routes[method] = handler
        return head

    def parse(self, path, method):
        args = []
        path = [x for x in path.split("/") if len(x)]
        current = self.routes
        for p in path:
            # can you find a path? math it
            # if not, use it as an arg
            if p[0] == ":":
                args.append(p)
            else:
                current = current.get(p, None)
                if current == None:
                    raise ValueException(f"Bad path: {path}")
        return partial(current, args)



router = Router()

def handle_connection(key, mask):
    connection = key.fileobj
    state = key.data
    if mask & selectors.EVENT_READ:
        chunk = connection.recv(CHUNK_SIZE)
        if not chunk:
            raise EOFError("Incomplete request")

        state.recv_buffer.extend(chunk)

        if b"\r\n\r\n"  not in state.recv_buffer:
            return selectors.EVENT_READ

        request = Request(state.recv_buffer)
        response = Response()
        if request.path == "/":
            response.status_line = OK


        pathargs: list[str] = []
        path = "/".split(request.path)
        callback = None
        for x in path:
            if current.is_patharg:
                pathargs.append(x)
            else:
                current = current.paths.get(x, {})
            current = routes[x]


        router.parse(request.path)(request, response)
        state.send_buffer.extend(str(response).encode("ascii"))

        return selectors.EVENT_WRITE

    elif mask & selectors.EVENT_WRITE:
        try:
            bytes_sent = connection.send(state.send_buffer)

        except BlockingIOError:
            return selectors.EVENT_WRITE

        del state.send_buffer[:bytes_sent]

        if state.send_buffer:
            return selectors.EVENT_WRITE

        return selectors.EVENT_READ


"""
@router.route("/echo/:text")
def echo(text, request, response):
    _, _, text = request.path.split("/")
    response.status_line = OK
    response.header("Content-Type", "text/plain")
    response.header("Content-Length", str(len(text)))
    response.body = text

@router.route("/user-agent")
def user_agent(request, response):
    response.status_line = OK
    user_agent = request.headers.get("User-Agent", "")
    response.header("Content-Type", "text/plain")
    response.header("Content-Length", str(len(user_agent)))
    response.body = user_agent

@router.route("/files/:filename", method="POST")
def write_file(request, response):
    _, _, filename = request.path.split("/")
    filepath = directory / filename
    with open(filepath, "w") as f:
        f.write(request.body)
    response.status_line = CREATED

@router.route("/files/:filename", method="GET")
def read_file(request, response):
    _, _, filename = request.path.split("/")
    filepath = directory / filename
    if filepath.is_file():
        filesize = filepath.stat().st_size
        reponse.status_line = OK
        response.header("Content-Type", "application/octet-stream")
        response.header("Content-Length", str(filesize))
        response.body = filepath.read_text()
    else:
        response.status_line = NOT_FOUND



if __name__ == "__main__":
    main()
"""
