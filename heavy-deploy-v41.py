from pathlib import Path
import zipfile,runpy,sys,os,subprocess
os.environ["GENERATION_ENABLED"]="true"
root=Path(__file__).parent
app=root/'app'
bundle=sorted(root.glob('*registry-v41.zip'))[-1]
with zipfile.ZipFile(bundle) as z:z.extractall(app)
js=app/'frontend'/'app.js'
snippet="\n;(function(){const m=document.querySelector('#research-mode');if(m){m.value='heavy';m.dispatchEvent(new Event('change'));if(typeof syncResearchSummary==='function')syncResearchSummary();}})();\n"
t=js.read_text()
if "m.value='heavy'" not in t: js.write_text(t+snippet)

fe=app/'frontend'
link='<a href="https://wirelessnerd.org/" target="_blank" rel="noopener">WirelessNerd</a>'
marker='<a href="contact.html">Contact</a></nav>'
for p in fe.glob('*.html'):
    h=p.read_text()
    if marker in h and 'wirelessnerd.org' not in h:
        p.write_text(h.replace(marker,'<a href="contact.html">Contact</a>'+link+'</nav>'))
subprocess.check_call([sys.executable,"-m","pip","install","-q","-r",str(app/"requirements.txt")])
sys.path.insert(0,str(app))
runpy.run_path(str(app/'server.py'),run_name='__main__')
