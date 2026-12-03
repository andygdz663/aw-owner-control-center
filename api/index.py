"""Isolated V1 Vercel entry point. Legacy implementation remains in Git history."""
from http.server import BaseHTTPRequestHandler
from api.v1_http import Handler

# Vercel's /api discovery requires an explicit handler class declaration.
class handler(BaseHTTPRequestHandler):
    do_GET = Handler.do_GET
    do_POST = Handler.do_POST
    run = Handler.run
    reply = Handler.reply
    log_message = Handler.log_message
