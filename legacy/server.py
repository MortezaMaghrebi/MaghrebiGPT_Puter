import json, urllib.request, urllib.error, webbrowser, secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Timer
ROOT=Path(__file__).resolve().parent
PORT=8766
def normalize_models(data):
    out={}
    def walk(value, provider=''):
        if isinstance(value,list):
            for item in value:
                if isinstance(item,str): walk({'id':item},provider)
                else: walk(item,provider)
        elif isinstance(value,dict):
            if isinstance(value.get('id'),str) or isinstance(value.get('puterId'),str):
                m=dict(value); m.setdefault('provider',provider)
                key=m.get('puterId') or m.get('id'); out[key]=m
            else:
                for k,v in value.items():
                    if isinstance(v,(dict,list)): walk(v,provider if k in ('models','data','result') else k)
    walk(data)
    return list(out.values())

class Handler(BaseHTTPRequestHandler):
    def reply(self,status,data,kind='application/json'):
        if not isinstance(data,bytes): data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status); self.send_header('Content-Type',kind); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(data)
    def valid(self):
        return self.headers.get('Host')==f'127.0.0.1:{PORT}' and self.headers.get('Origin',f'http://127.0.0.1:{PORT}')==f'http://127.0.0.1:{PORT}'
    def upstream(self,path,body=None,token=None):
        headers={'Accept':'application/json','User-Agent':'Maghrebi-Puter-Local/2'}
        if token: headers['Authorization']=token
        if body is not None: headers['Content-Type']='application/json'
        req=urllib.request.Request('https://api.puter.com'+path,data=body,headers=headers)
        with urllib.request.urlopen(req,timeout=180) as r: return json.load(r)
    def do_GET(self):
        if not self.valid(): return self.reply(403,{'message':'Invalid host/origin'})
        if self.path=='/': return self.reply(200,(ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
        if self.path=='/api/models':
            errors=[]
            token=self.headers.get('Authorization') or None
            for path in ['/puterai/chat/models','/puterai/models','/puterai/openai/v1/models']:
                try:
                    d=self.upstream(path,token=token)
                    models=normalize_models(d)
                    if not models: raise ValueError('Empty model catalog')
                    return self.reply(200,{'models':models,'source':path})
                except Exception as e: errors.append(path+': '+str(e))
            return self.reply(502,{'message':'; '.join(errors)})
        self.reply(404,{'message':'Not found'})
    def do_POST(self):
        if not self.valid() or self.headers.get('Origin')!=f'http://127.0.0.1:{PORT}': return self.reply(403,{'message':'Invalid origin'})
        if self.path!='/api/chat': return self.reply(404,{'message':'Not found'})
        try:
            n=int(self.headers.get('Content-Length','0')); token=self.headers.get('Authorization','')
            if not token.startswith('Bearer ') or not 0<n<=4000000: return self.reply(400,{'message':'Missing token or invalid body size'})
            body=json.loads(self.rfile.read(n)); args=body['args']; clean={'interface':'puter-chat-completion','driver':'ai-chat','method':'complete','args':{'model':str(args['model']),'max_tokens':min(262144,max(1,int(args['max_tokens']))),'messages':args['messages'],'stream':False}}
            self.reply(200,self.upstream('/drivers/call',json.dumps(clean).encode(),token))
        except urllib.error.HTTPError as e:
            try: data=json.loads(e.read())
            except Exception: data={'message':str(e)}
            self.reply(e.code,data)
        except Exception as e: self.reply(502,{'message':str(e)})
if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',PORT),Handler)
    print(f'Open http://127.0.0.1:{PORT}/ - keep this window open.')
    Timer(0.5,lambda:webbrowser.open(f'http://127.0.0.1:{PORT}/')).start()
    server.serve_forever()
