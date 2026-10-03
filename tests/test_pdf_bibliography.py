import unittest,io
from pdf_export import build_pdf,bibliography
from pypdf import PdfReader
class PdfBibliographyTests(unittest.TestCase):
 def test_numbered_linked_sources(self):
  out={'end_output':'Evidence [3].','citations_obj':{'[3] Example':{'title':'A source','url':['https://example.com/paper','javascript:alert(1)']}}}
  b=build_pdf([{'question':'Question','result':{'outputs':{'arxiv':out}}}]);r=PdfReader(io.BytesIO(b));text=''.join(p.extract_text() for p in r.pages)
  self.assertIn('[3] A source',text);self.assertIn('Sources',text)
  urls=[str(a.get_object()['/A'].get('/URI','')) for p in r.pages for a in p.get('/Annots',[]) if '/A' in a.get_object()]
  self.assertIn('https://example.com/paper',urls);self.assertFalse(any('javascript:' in u for u in urls))
 def test_fallback_key_url(self):
  self.assertEqual(bibliography({'citations_obj':{'[2] Title [URL: https://example.com/a]':{'title':'Title'}}})[0][3],['https://example.com/a'])
