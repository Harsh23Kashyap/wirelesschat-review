from pathlib import Path
import zipfile,runpy,sys
root=Path(__file__).parent
app=root/'app'
with zipfile.ZipFile(next(root.glob('*wirelesschat-app.zip'))) as z:z.extractall(app)
sys.path.insert(0,str(app))
runpy.run_path(str(app/'server.py'),run_name='__main__')
