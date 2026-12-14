"""Bound upload request bodies while FastAPI reads them."""
from starlette.responses import JSONResponse

SINGLE_REQUEST_BYTES = 11 * 1024 * 1024
BATCH_REQUEST_BYTES = 22 * 1024 * 1024
UPLOAD_PATHS = {
    '/convert': SINGLE_REQUEST_BYTES,
    '/convert-advanced': SINGLE_REQUEST_BYTES,
    '/convert-batch': BATCH_REQUEST_BYTES,
    '/pdf-tools': BATCH_REQUEST_BYTES,
}

class RequestBodyTooLarge(Exception):
    pass

class UploadBodyLimitMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http' or scope.get('method') != 'POST':
            return await self.app(scope, receive, send)
        limit = UPLOAD_PATHS.get(scope.get('path', ''))
        if limit is None:
            return await self.app(scope, receive, send)
        headers = dict(scope.get('headers', []))
        try:
            declared = int(headers.get(b'content-length', b'-1'))
        except ValueError:
            declared = -1
        if declared > limit:
            return await self._too_large(scope, receive, send)

        total = 0
        async def limited_receive():
            nonlocal total
            message = await receive()
            if message['type'] == 'http.request':
                total += len(message.get('body', b''))
                if total > limit:
                    raise RequestBodyTooLarge()
            return message

        try:
            await self.app(scope, limited_receive, send)
        except RequestBodyTooLarge:
            await self._too_large(scope, receive, send)

    @staticmethod
    async def _too_large(scope, receive, send):
        await JSONResponse(status_code=413, content={'detail': 'Request body exceeds the upload limit.'})(scope, receive, send)
