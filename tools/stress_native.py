"""Stress a separate native extension build; see TESTING.md for ASan/UBSan invocation."""
import pathlib, random, struct, sys
root=pathlib.Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root))
import _face_native as m
v=(root/'vertices.bin').read_bytes();t=(root/'triangles.bin').read_bytes()
rng=random.Random(20261223)
for i in range(1000):
    width=rng.randint(2,80);height=rng.randint(2,80)
    p=(rng.random(),rng.uniform(-1,1),rng.uniform(-1,1),rng.random(),rng.random(),rng.uniform(-1,1),rng.uniform(-1,1),rng.random(),rng.random())
    dest=m.deform(v,t,p,rng.random(),width/height)
    rgba=rng.randbytes(width*height*4)
    result=m.warp_rgba(rgba,v,dest,t,width,height)
    assert len(result)==len(rgba)
    mode=i%5
    try:
        if mode==0:m.warp_rgba(rgba[:-1],v,dest,t,width,height)
        elif mode==1:m.warp_rgba(rgba,v,dest,struct.pack('=iii',rng.randint(-2**30,-1),0,1),width,height)
        elif mode==2:m.deform(rng.randbytes(len(v)),t,p,1.,1.)
        elif mode==3:m.warp_rgba(rgba,v,dest,t,2**30,2**30)
        else:m.deform(v,t,p[:-1]+(float('nan'),),1.,1.)
    except (ValueError,TypeError):pass
    else:raise AssertionError('Malformed buffer accepted')
print('1000 native renders and 1000 malformed inputs: passed')
