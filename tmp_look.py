import os,json,copy
os.environ.update(REEL_EXTRAS='all',REEL_STYLE='3d')
import motion,main,deep
from PIL import Image
motion.FPS=.36
P=[('space',['chai','coffee','bus'],['chai','coffee','bus stop']),('numbers',['chai','coffee'],['chai','coffee']),('bars',['cat','dog','fish'],['cat','dog','fish']),('steps',['book','gear','bulb'],['examples','practice','answer']),
('loop',['pencil','cross','gear'],['guess','check','adjust']),('gate',['envelope','fire'],['SPAM CHECK','real mail','stopped']),('blank',['chai'],['I','drink','hot','chai']),('spotlight',['bus','rain','clock','key'],['the','was','in','bank']),('sort',['apple','mango','car','bus'],['fruit','vehicles'])]
d=copy.deepcopy(deep.LESSON_EXAMPLE); d.update(kind='lesson',topic='Embedding',term='Embedding'); q=[dict(show=a,items=b,labels=c) for a,b,c in P]
for k,s in enumerate(d['scenes'][:5]):
    s['visual']=q.pop(0)
    if k: s['visual2']=q.pop(0)
r=motion.Reel(d,None,52,look=motion.Look(9))
im=Image.new('RGB',(405*6,720*3)); n=0
for f in range(18):
    im.paste(r.frame(f/motion.FPS).resize((405,720)),(n%6*405,n//6*720)); n+=1
im.save('look.png')
