import rasterio,numpy as np
for name in ('slope_deg','depression_depth','contributing_area'):
 with rasterio.open('geospatial/outputs/'+name+'_1m.tif') as ds:ds.read(1).astype('<f4').tofile('web/'+name+'.bin')
