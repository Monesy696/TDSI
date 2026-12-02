"""Controlled real file-source change, with no raster edits."""
import hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"p01"))
from fixture import make,coords,OLD,HOLD,TRAIN,CHALLENGE
from run import shift,fit,wire,read,unproject
from osgeo import gdal
FIRST=CHALLENGE[0]
SECOND=(27.75,54.75)
def digest(raw):
 return hashlib.sha256(raw).hexdigest()
def opened(path,when):
 gdal.SetConfigOption("GTIFF_POINT_GEO_IGNORE","FALSE" if when=="old" else "TRUE")
 order="INTERNAL" if when=="old" else "WORLDFILE,INTERNAL"
 gdal.SetConfigOption("GDAL_GEOREF_SOURCES",order)
 return gdal.OpenEx(str(path),gdal.OF_RASTER,open_options=["GEOREF_SOURCES="+order])
def sidecar(path,installed):
 # Surveyed half-pixel origin plus one-dimensional skew around row 16.
 _,a,b,_,c,d=installed
 ox,_,_,oy,_,_=installed
 b+=.5;ox-=.5*16
 raw=("\n".join(map(str,(a,c,b,d,ox+(a+b)/2,oy+(c+d)/2)))+"\n").encode()
 p=path.with_suffix(".tfw");p.write_bytes(raw)
 return dict(bytes=len(raw),sha=digest(raw),data=raw.decode())
def world(root,m,override):
 root.mkdir();return make(root,m,1)
