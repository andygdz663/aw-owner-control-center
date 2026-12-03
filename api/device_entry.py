"""Dedicated device deployment entry: owner operations are unreachable."""
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse,parse_qs
from api.v1_http import Handler

class handler(BaseHTTPRequestHandler):
    reply=Handler.reply
    log_message=Handler.log_message
    def do_GET(self):self.reply(404,{'error':'DEVICE_GATEWAY_ONLY'})
    def do_POST(self):
        op=parse_qs(urlparse(self.path).query).get('op',[''])[0]
        if op not in ('v1-device-enroll','v1-device-preflight','v1-device-inbox','v1-device-receipt','v1-device-activation'):
            return self.reply(404,{'error':'DEVICE_GATEWAY_ONLY'})
        Handler.run(self,True)
