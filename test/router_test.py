import pytest
# from main import route, routes
# from main import Request, Response, Router

def make_path(path, method="GET", routes=None, handler=None):
    if routes is None:
        routes = {}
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

def test_make_path():
    s = "/a/b/c/"
    h = make_path(s)
    assert h == { "a": { "b": { "c": { "GET": None } } } }

def test_make_path_with_args():
    s = "/a/b/:id/c"
    h = make_path(s)
    assert h == { "a": { "b": { ":arg:": { "c": {"GET": None } } } } }

def test_make_path_with_method():
    s = "/a/b/:id/c"
    h = make_path(s, method="POST")
    assert h == { "a": { "b": { ":arg:": { "c": {"POST": None } } } } }

def test_make_path_with_handler():
    def handler():
        return "hello"

    s = "/a/b/:id/c"
    h = make_path(s, method="GET", handler=handler)
    assert h == { "a": { "b": { ":arg:": { "c": {"GET": handler } } } } }


"""
def test_simple_route():
    router = Router()

    def hello(request, response):
        response.body == "hello"

    hello = router.route("/hello", method="GET")(hello)
    assert router.routes == { "hello": { "GET": hello } }
    request, response = Request(), Response()
    router.parse("/hello")(request, response)
    assert "hello" in response.body


def test_route_with_path_args():
    router = Router()

    def echo(text, request, response):
        response.body = text

    request, response = Request(), Response()
    echo = router.route("/echo/:text", method="GET")(echo)
    assert "123" in response.body
"""

