"""Official st.App routes/middleware for a rotated HttpOnly session cookie."""
from http.cookies import SimpleCookie
import secrets
from urllib.parse import urlsplit
from starlette.datastructures import Headers,MutableHeaders
from starlette.responses import JSONResponse,Response
from bmt_server.sessions import REGISTRY


def _parse_host(host,scheme='http'):
    if not isinstance(host,str) or not host or '@' in host or any(ord(c)<=32 or ord(c)==127 for c in host):
        return None,None
    try:
        parsed=urlsplit('//'+host)
        hostname=parsed.hostname
        port=parsed.port
    except ValueError:
        return None,None
    if not hostname or parsed.path or parsed.query or parsed.fragment or parsed.username is not None or parsed.password is not None:
        return None,None
    resolved_port=port if port is not None else (443 if scheme=='https' else 80)
    if not 1<=resolved_port<=65535:
        return None,None
    return hostname,resolved_port


def cookie_name(host,scheme='http'):
    hostname,port=_parse_host(host,scheme)
    if hostname is None:
        raise ValueError('Invalid host header')
    return 'bmt_session_'+str(port)


def binding_cookie_name(host,scheme='http'):
    # Stable browser proof only; never an authentication/restore ticket.
    return cookie_name(host,scheme).replace('bmt_session_','bmt_browser_',1)


def permitted(host,scheme):
    hostname,_=_parse_host(host,scheme)
    return hostname is not None and (scheme=='https' or hostname in ('127.0.0.1','localhost','::1'))


def cookie_header(name,token,secure):
    response=Response()
    response.set_cookie(name,token,max_age=8*60*60,httponly=True,secure=secure,samesite='strict',path='/')
    return response.headers['set-cookie']


class BrowserCookieMiddleware:
    def __init__(self,app):self.app=app
    async def __call__(self,scope,receive,send):
        if scope['type']=='websocket':
            scope=dict(scope)
            scope['headers']=[(k,v) for k,v in scope['headers'] if k.lower()!=b'x-bmt-browser-sessions']
            scope['headers'].append((b'x-bmt-browser-sessions',b'1'))
            return await self.app(scope,receive,send)
        if scope['type']!='http':return await self.app(scope,receive,send)
        headers=Headers(scope=scope);host=headers.get('host','');scheme=scope['scheme']
        document=scope['method']=='GET' and ('text/html' in headers.get('accept','') or headers.get('sec-fetch-dest')=='document')
        replacements=[]
        if document and permitted(host,scheme):
            name=cookie_name(host,scheme);binding_name=binding_cookie_name(host,scheme);cookies=SimpleCookie()
            try:cookies.load(headers.get('cookie',''))
            except Exception:cookies=SimpleCookie()
            binding=cookies.get(binding_name)
            if not binding or not REGISTRY.key(binding.value):
                replacements.append(cookie_header(binding_name,secrets.token_urlsafe(32),scheme=='https'))
            old=cookies.get(name)
            if old and not REGISTRY.known(old.value):
                response=Response()
                response.delete_cookie(name,path='/',httponly=True,secure=scheme=='https',samesite='strict')
                replacements.append(response.headers['set-cookie'])
        async def respond(message):
            if document and message['type']=='http.response.start':
                outgoing=MutableHeaders(scope=message)
                for replacement in replacements:outgoing.append('set-cookie',replacement)
                outgoing['cache-control']='no-store'
            await send(message)
        await self.app(scope,receive,respond)


async def establish_browser_session(request):
    host=request.headers.get('host','');scheme=request.url.scheme
    if not permitted(host,scheme) or request.headers.get('origin')!=scheme+'://'+host:
        return JSONResponse({'ok':False},status_code=403,headers={'Cache-Control':'no-store'})
    name=cookie_name(host,scheme)
    token=REGISTRY.exchange(request.cookies.get(binding_cookie_name(host,scheme)),request.headers.get('x-bmt-session-grant'))
    response=JSONResponse({'ok':bool(token)},status_code=200 if token else 403,headers={'Cache-Control':'no-store'})
    if token:response.headers.append('set-cookie',cookie_header(name,token,scheme=='https'))
    return response
