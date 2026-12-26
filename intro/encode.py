# Grades the rendered frames and encodes the two intro videos (needs opencv-python and ffmpeg).
import glob
import subprocess

import cv2
import numpy as np


def grade(im):
    x=im.astype(np.float32)/255; h,w=x.shape[:2]
    s=cv2.resize(x,(w//4,h//4),interpolation=cv2.INTER_AREA); b=np.clip(s-.62,0,1)*1.6
    g=cv2.GaussianBlur(b,(0,0),w/4*.006)*.55+cv2.GaussianBlur(b,(0,0),w/4*.028)*.5
    x=x+cv2.resize(g,(w,h),interpolation=cv2.INTER_LINEAR)*np.float32([.55,.8,1.05])
    x=np.clip(x,0,1.2); x=x/(1+np.maximum(x-.85,0)*.5)
    x=x*(1+.22*(x-.42)*2*(1-np.abs(2*np.clip(x,0,1)-1)))-.012
    Y,X=np.mgrid[0:h,0:w].astype(np.float32); r=((X/w-.5)**2+(Y/h-.5)**2)*2; x*= (1-.34*r)[...,None]
    return (np.clip(x,0,1)*255).astype(np.uint8)


ims = [grade(cv2.imread(f)) for f in sorted(glob.glob('frames/*.png'))]

# Hold on the garage for about a second with a slow zoom, then play the rest.
frames = []
for i in range(25):
    zoom = 1 + .07 * (1 - i / 25) ** 2
    m = cv2.getRotationMatrix2D((479.5, 299.5), 0, zoom)
    frames.append(cv2.warpAffine(ims[0], m, (960, 600), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE))
frames += ims

for name, x, w in (('wide', 0, 960), ('phone', 240, 480)):
    p = subprocess.Popen(
        f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s {w}x600 -r 24 -i - -an -c:v libx264 -preset veryslow '
        f'-crf 28 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 '
        f'-vf scale=out_color_matrix=bt709:out_range=tv -movflags +faststart ../public/img/{name}.mp4',
        shell=True, stdin=subprocess.PIPE)
    for f in frames:
        p.stdin.write(cv2.cvtColor(f[:, x:x + w], cv2.COLOR_BGR2RGB).tobytes())
    p.stdin.close()
    p.wait()
