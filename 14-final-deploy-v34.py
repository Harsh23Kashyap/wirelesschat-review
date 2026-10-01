from pathlib import Path
import zipfile,runpy,sys,os,subprocess
os.environ["GENERATION_ENABLED"]="true"
root=Path(__file__).parent
app=root/'app'
bundle=sorted(root.glob('*registry-v34.zip'))[-1]
with zipfile.ZipFile(bundle) as z:z.extractall(app)
subprocess.check_call([sys.executable,"-m","pip","install","-q","-r",str(app/"requirements.txt")])
sys.path.insert(0,str(app))
import faulthandler
faulthandler.dump_traceback_later(45, repeat=True)
print('Starting review server', flush=True)
runpy.run_path(str(app/'server.py'),run_name='__main__')
