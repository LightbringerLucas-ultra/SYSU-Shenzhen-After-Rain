"""Composite the original school's two calligraphic lines and the original end title in display space."""
from pathlib import Path
import functools
import numpy as np
import plates as p
import cv2
from layout import root,base
from timeline import info
from snowfall import fade
@functools.lru_cache(19)
def plate(i):
 path=root/'type'/('plate%02d.png'%i)
 a=cv2.imdecode(np.frombuffer(path.read_bytes(),dtype=np.uint8),cv2.IMREAD_UNCHANGED)
 assert a.dtype==np.uint16 and a.shape==(1920,1080,4)
 return a[1432:1660].astype('f')/65535.
@functools.lru_cache(3)
def ending(f):
 path=root/'type'/('T_%04d.png'%min(724,f))
 a=cv2.imdecode(np.frombuffer(path.read_bytes(),dtype=np.uint8),cv2.IMREAD_UNCHANGED)
 if a.dtype==np.uint8:a=a.astype('uint16')*257
 assert a.dtype==np.uint16 and a.shape==(1920,1080,4)
 x,y,w,h=cv2.boundingRect((a[:,:,3]>0).astype(np.uint8))
 return x,y,a[y:y+h,x:x+w].astype('f')/65535.
