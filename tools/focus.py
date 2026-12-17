"""Pillow focus effect. Times are seconds relative to a scene. Boxes are pixel bounds."""
from PIL import Image, ImageFilter

def pulse(now,start,end,ramp=.66):
    if ramp<=0 or end<=start:
        raise ValueError('Check cue times')
    def smooth(x):
        x=max(0,min(1,x))
        return x*x*(3-2*x)
    return smooth((now-start)/ramp)*smooth((end-now)/ramp)

def soften(frame,box,strength,*,paper='#fbf7ec',radius=2.35,fade=.19):
    """Modify one inactive region in place. Start each frame from a fresh chart."""
    if strength<=0:
        return
    x,y,X,Y=box
    if not (0<=x<X<=frame.width and 0<=y<Y<=frame.height):
        raise ValueError('Focus box outside frame')
    p=min(1,strength)
    area=frame.crop(box)
    light=Image.blend(area,Image.new(area.mode,area.size,paper),fade*p)
    frame.paste(light.filter(ImageFilter.GaussianBlur(radius*p*frame.width/1080)),box)
