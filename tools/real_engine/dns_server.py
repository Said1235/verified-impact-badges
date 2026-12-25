"""Tiny test DNS server: every A query answers 127.0.0.1 (used only so the real web module can resolve the local test hostnames)."""
from dnslib import A, QTYPE, RR
from dnslib.server import BaseResolver, DNSServer


class R(BaseResolver):
    def resolve(self, request, handler):
        reply = request.reply()
        if request.q.qtype == QTYPE.A:
            reply.add_answer(RR(request.q.qname, QTYPE.A, rdata=A("127.0.0.1"), ttl=60))
        return reply


DNSServer(R(), port=53, address="127.0.0.1").start()
import time
while True:
    time.sleep(3600)
