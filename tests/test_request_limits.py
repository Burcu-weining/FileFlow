"""Integration tests for limits before multipart parsing.

This file tests the standalone middleware, so it doesn't depend on SlowAPI.
"""
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from api.request_limits import UploadBodyLimitMiddleware


def make_client():
    app = FastAPI()
    app.add_middleware(UploadBodyLimitMiddleware)

    @app.post('/convert')
    async def single(request: Request):
        return {'size': len(await request.body())}

    @app.post('/convert-batch')
    async def batch(request: Request):
        return {'size': len(await request.body())}

    @app.get('/health')
    async def health():
        return {'status': 'healthy'}

    return TestClient(app)


def test_single_request_under_limit():
    response = make_client().post('/convert', content=b'x' * 1024)
    assert response.status_code == 200
    assert response.json()['size'] == 1024


def test_oversized_single_request_rejected():
    response = make_client().post('/convert', content=b'x' * (11 * 1024 * 1024 + 1))
    assert response.status_code == 413


def test_oversized_batch_request_rejected():
    response = make_client().post('/convert-batch', content=b'x' * (22 * 1024 * 1024 + 1))
    assert response.status_code == 413


def test_batch_below_request_limit():
    response = make_client().post('/convert-batch', content=b'x' * 1024)
    assert response.status_code == 200


def test_non_upload_route_unaffected():
    response = make_client().get('/health')
    assert response.status_code == 200


def test_misleading_content_length_does_not_bypass_limit():
    # Exercise the middleware's actual-byte counter with custom ASGI receive.
    import asyncio
    from api.request_limits import UPLOAD_PATHS
    async def consume_body(scope, receive, send):
        await receive()
    app = UploadBodyLimitMiddleware(consume_body)
    events = []
    sent = False
    async def receive():
        nonlocal sent
        if sent:
            return {'type': 'http.request', 'body': b'', 'more_body': False}
        sent = True
        return {'type': 'http.request', 'body': b'x' * (UPLOAD_PATHS['/convert'] + 1), 'more_body': False}
    async def send(message):
        events.append(message)
    scope = {'type': 'http', 'method': 'POST', 'path': '/convert',
             'headers': [(b'content-length', b'1')]}
    asyncio.run(app(scope, receive, send))
    assert any(e.get('status') == 413 for e in events)


def test_real_multipart_upload_is_replayed_correctly():
    """FastAPI's UploadFile parser still works after the body is spooled."""
    from fastapi import UploadFile, File

    app = FastAPI()
    app.add_middleware(UploadBodyLimitMiddleware)

    @app.post('/convert')
    async def receive_file(file: UploadFile = File(...)):
        data = await file.read()
        return {'filename': file.filename, 'data': data.decode('ascii')}

    response = TestClient(app).post('/convert', files={
        'file': ('test.txt', b'hello-fileflow', 'text/plain')
    })
    assert response.status_code == 200
    assert response.json() == {'filename': 'test.txt', 'data': 'hello-fileflow'}


def test_advanced_upload_route_is_covered():
    from api.request_limits import UPLOAD_PATHS
    assert UPLOAD_PATHS['/convert-advanced'] == 11 * 1024 * 1024
    assert UPLOAD_PATHS['/pdf-tools'] == 22 * 1024 * 1024
