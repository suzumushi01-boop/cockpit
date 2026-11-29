import os,runpy
os.environ['T26']='1'
runpy.run_path(os.path.join(os.path.dirname(__file__),'t21.py'),run_name='__main__')
