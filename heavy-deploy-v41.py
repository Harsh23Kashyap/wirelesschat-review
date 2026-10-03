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
try:
    css=root/'frontend'/'apple-polish.css'
    if css.exists():
        (fe/'apple-polish.css').write_text(css.read_text())
        ip=fe/'index.html'; ih=ip.read_text()
        if 'apple-polish.css' not in ih:
            ip.write_text(ih.replace('<link rel="stylesheet" href="style.css">','<link rel="stylesheet" href="style.css"><link rel="stylesheet" href="apple-polish.css?v=2">',1))
except Exception as e:print('apple-polish skipped',e)
try:
    cp=app/'core.py'; ct=cp.read_text()
    cap_line="if count>=cap:raise PermissionError('The preview research allowance has been reached.')"
    if cap_line in ct: cp.write_text(ct.replace(cap_line,"pass",1))
    ap=fe/'app.js'; at=ap.read_text()
    old="p.used+' of '+p.limit+' review runs used'"
    if old in at: ap.write_text(at.replace(old,"p.used+' review runs used'",1))
except Exception as e:print('cap removal skipped',e)
try:
    wp=app/'adapters'/'wireless.py'; wt=wp.read_text()
    if "quote(question,safe='')" in wt: wp.write_text(wt.replace("quote(question,safe='')","quote(question.replace('/',' '),safe='')"))
except Exception as e:print('slash fix skipped',e)
subprocess.check_call([sys.executable,"-m","pip","install","-q","-r",str(app/"requirements.txt")])
sys.path.insert(0,str(app))
runpy.run_path(str(app/'server.py'),run_name='__main__')
