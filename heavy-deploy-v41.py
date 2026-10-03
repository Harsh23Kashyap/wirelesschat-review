from pathlib import Path
import runpy,sys,os,subprocess
os.environ["GENERATION_ENABLED"]="true"
root=Path(__file__).parent
subprocess.run([sys.executable,"-m","pip","install","-q","-r",str(root/"requirements.txt")])
sys.path.insert(0,str(root))
runpy.run_path(str(root/'server.py'),run_name='__main__')
