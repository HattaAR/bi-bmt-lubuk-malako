"""Bounded server-side browser sessions, never passwords or cached role decisions."""
from dataclasses import dataclass
import hashlib
import re
import secrets
import threading
import time


@dataclass(frozen=True)
class AuthSession:
    user_id: int
    nonce: str
    issued_at: float
    last_activity: float
    roles_snapshot: frozenset[str]  # Change detection only; never authorization.
    credential_version: str | None = None  # One-way digest for password-reset revocation.


@dataclass
class Ticket:
    context: object | None
    created: float


class BrowserSessions:
    def __init__(self,clock=time.monotonic,limit=4096):
        self.clock=clock;self.limit=limit;self.lock=threading.RLock()
        self.tickets={};self.grants={}

    @staticmethod
    def key(raw):
        return hashlib.sha256(raw.encode()).hexdigest() if isinstance(raw,str) and re.fullmatch(r'[A-Za-z0-9_-]{43}',raw) else None

    def _expired(self,context,now):
        from src.auth.session import IDLE_TIMEOUT_SECONDS,MAX_SESSION_SECONDS
        return now<context.issued_at or now<context.last_activity or now-context.last_activity>=IDLE_TIMEOUT_SECONDS or now-context.issued_at>=MAX_SESSION_SECONDS

    def _prune(self):
        now=self.clock()
        self.tickets={k:t for k,t in self.tickets.items() if not (self._expired(t.context,now) if t.context else now-t.created>=900)}
        self.grants={k:g for k,g in self.grants.items() if now<g[2] and not self._expired(g[1],now)}

    def anonymous(self):
        with self.lock:
            self._prune()
            if len(self.tickets)>=self.limit:self.tickets.pop(next(iter(self.tickets)))
            raw=secrets.token_urlsafe(32);self.tickets[self.key(raw)]=Ticket(None,self.clock());return raw

    def known(self,raw):
        with self.lock:self._prune();return self.key(raw) in self.tickets

    def issue(self,raw,context):
        if not self.key(raw) or not isinstance(context,AuthSession):raise ValueError('Invalid browser session context')
        with self.lock:
            self._prune()
            if len(self.grants)>=self.limit:self.grants.pop(next(iter(self.grants)))
            grant=secrets.token_urlsafe(32);self.grants[self.key(grant)]=(self.key(raw),context,self.clock()+30);return grant

    def exchange(self,raw,grant):
        with self.lock:
            self._prune();record=self.grants.get(self.key(grant))
            if not record or self.key(raw)!=record[0]:return None
            del self.grants[self.key(grant)];self.tickets.pop(self.key(raw),None)
            if len(self.tickets)>=self.limit:self.tickets.pop(next(iter(self.tickets)))
            token=secrets.token_urlsafe(32);self.tickets[self.key(token)]=Ticket(record[1],self.clock());return token

    def restore(self,raw):
        with self.lock:
            self._prune();ticket=self.tickets.get(self.key(raw));return ticket.context if ticket else None

    def sync(self,context):
        with self.lock:
            for ticket in self.tickets.values():
                if ticket.context and ticket.context.nonce==context.nonce:ticket.context=context

    def revoke(self,context):
        if context is None:return
        with self.lock:
            self.tickets={k:t for k,t in self.tickets.items() if not t.context or t.context.nonce!=context.nonce}
            self.grants={k:g for k,g in self.grants.items() if g[1].nonce!=context.nonce}

    def revoke_user(self,user_id):
        if isinstance(user_id,bool) or not isinstance(user_id,int) or user_id<=0:return
        with self.lock:
            self.tickets={k:t for k,t in self.tickets.items() if not t.context or t.context.user_id!=user_id}
            self.grants={k:g for k,g in self.grants.items() if g[1].user_id!=user_id}


REGISTRY=BrowserSessions()



_LIMITER=None
_LIMITER_LOCK=threading.Lock()
def shared_limiter(factory):
    global _LIMITER
    with _LIMITER_LOCK:
        if _LIMITER is None:_LIMITER=factory()
        return _LIMITER
