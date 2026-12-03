import http.client,json,threading
from http.server import ThreadingHTTPServer
from api.device_entry import handler

def test_device_entry_cannot_reach_owner_routes():
    server=ThreadingHTTPServer(('127.0.0.1',0),handler);t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
    try:
        for op in ('login','v1-overview','v1-customers','logout','queue-license'):
            c=http.client.HTTPConnection(*server.server_address)
            c.request('POST','/api?op='+op,body='{}',headers={'Content-Type':'application/json'})
            r=c.getresponse();assert r.status==404;assert json.loads(r.read())['error']=='DEVICE_GATEWAY_ONLY';c.close()
    finally:server.shutdown();server.server_close();t.join()
