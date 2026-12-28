import pytest
from main import route, routes
from main import Request, Response

def test_simple_route():

    def hello(request, response):
        response.body == "hello"

    hello = route("/hello", method="GET")(hello)

    router.parse("/hello")(request, response)
    assert "hello" in response.body


