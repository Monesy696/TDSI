import hashlib,random,struct
from osgeo import gdal
gdal.UseExceptions()
WIDTH=64
BASE=((943.,4.,1.,1207.,.5,-3.),(231.,3.,-.75,847.,1.25,-4.))
TRAIN=((0,0),(1,0),(0,1))
CHALLENGE=((16.2,16.2),(19.75,17.75),(31.1,31.3))
OLD=((2.75,12.75),(15.2,15.8),(20.8,28.2),(48.25,44.25))
HOLD=((16.15,46.2),(32.2,47.3),(48.25,32.25),(63.25,16.3),
      (19.75,32.2),(47.05,17.8),(16.8,31.1),(21.75,48.25),
      (21.75,17.75),(35.75,31.75),(47.75,33.75),(54.75,61.75))
def make(root,m,k):
 path=root/f'w{m}{k}.tif'
 gdal.SetConfigOption('GTIFF_POINT_GEO_IGNORE','FALSE')
 ds=gdal.GetDriverByName('GTiff').Create(str(path),WIDTH,WIDTH,1,gdal.GDT_UInt16,
      options=['TILED=YES','BLOCKXSIZE=16','BLOCKYSIZE=16','COMPRESS=NONE'])
 ds.SetGeoTransform(BASE[m]);ds.SetMetadataItem('AREA_OR_POINT','Point' if k else 'Area')
 values=list(range(10000,10000+WIDTH**2))
 random.Random(20261201+m*2+k).shuffle(values)
 ds.GetRasterBand(1).WriteRaster(0,0,WIDTH,WIDTH,struct.pack(f'<{len(values)}H',*values),
                                buf_type=gdal.GDT_UInt16)
 ds.FlushCache();ds=None
 return path,hashlib.sha256(path.read_bytes()).hexdigest()
def xy(gt,x,y):
 return [gt[0]+x*gt[1]+y*gt[2],gt[3]+x*gt[4]+y*gt[5]]
def coords(m,slots):
 return [xy(BASE[m],x,y) for x,y in slots]
def open_ds(path,legacy):
 gdal.SetConfigOption('GTIFF_POINT_GEO_IGNORE','TRUE' if legacy else 'FALSE')
 ds=gdal.Open(str(path),gdal.GA_ReadOnly)
 assert ds.GetRasterBand(1).GetBlockSize()==[16,16]
 return ds
