"""Synthetic browser fixture, binds loopback. Never run as hosted backend."""
import sys,os,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server
from urllib.parse import urlparse,parse_qs

def mock(path,token=None,body=None):
 if path=='/auth/send-otp':return {'sent':True}
 if path=='/auth/verify-otp':
  if body.get('otp')!='123456':raise ValueError('Invalid fixture OTP')
  return {'token':'browser-fixture-token'}
 if path.startswith('/db_get/'):
  query=parse_qs(urlparse(path).query)['query'][0]
  return {'outputs':{'arxiv':{'end_output':'Fixture only: '+query+' see [2] and [3]','citations_obj':{'1':{'title':'Fixture source','url':'https://example.com/'},'2':{'title':'Subband full duplex coverage study','authors':['Ana Li','Bo Chen'],'year':'2024','url':'https://arxiv.org/abs/2401.01234','excerpt':'SBFD improves uplink coverage in TDD.'},'3':{'title':'3GPP TR 38.858 study','url':'https://www.3gpp.org/ftp/x','year':'2023'},'4':{'title':'IEEE paper on FD','authors':'Zed Q','year':'2021','url':'https://ieeexplore.ieee.org/document/1'}}},'tdocs':{'end_output':'Fixture TDocs answer'},'tstr':{'end_output':'Fixture TS/TR answer'}}}
 if path.startswith('/db_sim_search/') and os.environ.get('FIXTURE_SIM'):return [['1','What is subband full duplex?']]
 return {}
server.remote=mock
server.ThreadingHTTPServer(('127.0.0.1',18789),server.Handler).serve_forever()
