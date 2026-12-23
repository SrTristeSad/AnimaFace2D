"""Synthetic fixture for testing only; reproduces the previous offline PT sample."""
import ctypes as c
from pathlib import Path
import wave
import sys
import espeakng_loader as e

lib=c.CDLL(e.get_library_path())
lib.espeak_Initialize.argtypes=[c.c_int,c.c_int,c.c_char_p,c.c_int]
rate=lib.espeak_Initialize(2,0,str(Path(e.get_data_path()).parent).encode(),0)
language="en-us" if len(sys.argv)>2 and sys.argv[2]=="en-us" else "pt-br"
assert rate>0 and lib.espeak_SetVoiceByName(language.encode())==0
chunks=[]
CB=c.CFUNCTYPE(c.c_int,c.POINTER(c.c_short),c.c_int,c.c_void_p)
@CB
def callback(w,n,event):
    if w and n:chunks.append(c.string_at(w,n*2))
    return 0
lib.espeak_SetSynthCallback(callback)
text=("hello my name is Alex" if language=="en-us" else "Olá, bom dia. Meu nome é Alex. Eu gosto de animação e desenho.").encode()
lib.espeak_Synth.argtypes=[c.c_char_p,c.c_size_t,c.c_uint,c.c_int,c.c_uint,c.c_uint,c.c_void_p,c.c_void_p]
assert lib.espeak_Synth(text,len(text)+1,0,1,0,1,None,None)==0
lib.espeak_Synchronize()
assert chunks
with wave.open(sys.argv[1],"wb") as f:
    f.setnchannels(1);f.setsampwidth(2);f.setframerate(rate);f.writeframes(b"".join(chunks))
