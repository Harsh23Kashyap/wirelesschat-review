from urllib.parse import urlencode,quote
import json
from conversation import assemble_context
class WirelessAdapter:
 engine_id='wirelessnerd'
 lanes=('arxiv','tdocs','tstr')
 def source_flags(self,sources):
  if not sources or any(x not in self.lanes for x in sources):raise ValueError('Choose supported sources')
  return {x:x in sources for x in self.lanes}
 def normalize(self,payload):
  outputs=payload.get('outputs')
  if not isinstance(outputs,dict):outputs={'arxiv':payload}
  return {lane:{'answer':str(p.get('end_output') or p.get('final_output') or ''),'citations':p.get('citations_obj') or p.get('citations') or []} for lane,p in outputs.items() if lane in self.lanes and isinstance(p,dict)}
 def contextualize(self,question,prior_turns):
  return assemble_context(question,prior_turns,self.normalize)
 def cache_request(self,question,sources):
  return '/db_get/?'+urlencode({'query':question,**{k:str(v).lower() for k,v in self.source_flags(sources).items()}})
 def acronym_request(self,question):
  return '/detect_acronyms/'+quote(question.replace('/',' '),safe='')
 def similarity_request(self,question,sources):
  return '/db_sim_search/'+quote(question.replace('/',' '),safe='')+'?'+urlencode({k:str(v).lower() for k,v in self.source_flags(sources).items()})
 def unpack_cache(self,result):
  if isinstance(result,list):
   if not result:return None
   raw=result[0][1];return json.loads(raw) if isinstance(raw,str) else raw
  return result or None
 def resolve_intent(self,question,prior_questions):
  # No invented rewrite: explicit context is displayed for review, not silently submitted.
  if prior_questions and any(question.lower().startswith(x) for x in ('what about','how about','and ','why','does it','how does it')):
   return {'needs_review':True,'proposal':prior_questions[-1]+' Follow-up: '+question}
  return {'needs_review':False,'proposal':question}

