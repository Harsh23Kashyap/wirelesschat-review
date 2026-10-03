"""Engine-neutral lookup preparation. No research execution or billing."""
from dataclasses import dataclass
from typing import Any
from conversation import assemble_context

@dataclass(frozen=True)
class PreparedLookup:
 engine_id: str
 question: str
 sources: tuple[str, ...]
 request_path: str

class EngineRegistry:
 def __init__(self):self._engines={}
 def register(self,engine):
  if not isinstance(engine.engine_id,str) or not engine.engine_id:raise ValueError('Engine ID required')
  if engine.engine_id in self._engines:raise ValueError('Duplicate engine ID')
  self._engines[engine.engine_id]=engine
 def get(self,engine_id):
  try:return self._engines[engine_id]
  except KeyError:raise ValueError('Unknown research engine') from None
 def prepare(self,engine_id,question,sources,prior_turns,older_summary=""):
  engine=self.get(engine_id)
  if not isinstance(question,str) or not question.strip() or len(question)>2000:raise ValueError('Invalid question')
  if not isinstance(sources,list) or len(sources)!=len(set(sources)):raise ValueError('Invalid sources')
  engine.source_flags(sources)
  effective=assemble_context(question.strip(),prior_turns,engine.normalize,older_summary)
  return PreparedLookup(engine_id,effective,tuple(sources),engine.cache_request(effective,sources))
