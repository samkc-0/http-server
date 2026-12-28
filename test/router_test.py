import pytest
from main import Router
from functools import partial

@pytest.fixture
def router():
    return Router()

def test_make_route(router):
    path = "/a/b/c/"
    h = router.make_route(path)
    assert h == { "a": { "b": { "c": { "GET": None } } } }

def test_make_route_with_args(router):
    path = "/a/b/:id/c"
    h = router.make_route(path)
    assert h == { "a": { "b": { ":arg:": { "c": {"GET": None } } } } }

def test_make_route_with_method(router):
    path = "/a/b/:id/c"
    h = router.make_route(path, method="POST")
    assert h == { "a": { "b": { ":arg:": { "c": {"POST": None } } } } }

def test_make_route_with_handler(router):
    def handler():
        return "hello"

    path = "/a/b/:id/c"
    h = router.make_route(path, method="GET", handler=handler)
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

