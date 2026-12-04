"""Per-unit DAB waveforms (INTELEC 2024 IOBC paper, Sec. II-C): find the d1/d2/delta convention
that reproduces the paper's SPS law and TABLE III, by checking transferred current j numerically."""
import numpy as np
N=20000
th=np.linspace(0,2*np.pi,N,endpoint=False)
def pulse(width, shift):
    # quasi-square, +1 for |angle-shift| < width/2, -1 around shift+pi
    a=np.mod(th-shift+np.pi,2*np.pi)-np.pi
    b=np.mod(th-shift,2*np.pi)-np.pi
    return np.where(np.abs(a)<width/2,1.0,0.0)-np.where(np.abs(b)<width/2,1.0,0.0)
def wave(m,d1,d2,dl,conv):
    if conv=="center": vab=m*pulse(d1*np.pi,0); vcd=pulse(d2*np.pi,dl*np.pi/2)
    else:  # leading edges shifted by delta*pi/2
        vab=m*pulse(d1*np.pi,d1*np.pi/2); vcd=pulse(d2*np.pi,dl*np.pi/2+d2*np.pi/2)
    i=np.cumsum(vab-vcd)*(2*np.pi/N); i-=i.mean()
    return vab,vcd,i
def j_of(m,d1,d2,dl,conv):
    vab,vcd,i=wave(m,d1,d2,dl,conv); return np.mean(vab*i)/m, np.sqrt(np.mean(i**2))
def sps(j): return 1-np.sqrt(1-4*j/np.pi)
for conv in ("center","lead"):
    print(conv,"SPS", [round(j_of(m,1,1,sps(j),conv)[0],4) for m,j in ((0.6,0.2),(1.4,0.3))])
