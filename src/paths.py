"""all folders hang from the project root, wherever it is copied to"""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'; OUT = ROOT + 'preview_out/'
def out(): os.makedirs(OUT, exist_ok=True); return OUT
