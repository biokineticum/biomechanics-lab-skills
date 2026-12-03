"""SUPPLEMENTARY (not part of the skill): plots, strike summary, skeleton-only GIF. Reads output/joint_angles.csv and output/_skel.npy"""
import numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, cv2, imageio.v2 as iio
from scipy.signal import find_peaks
d=pd.read_csv('output/joint_angles.csv'); sk=np.load('output/_skel.npy')
pv=d.pivot(index='time_s',columns='joint',values='angle_deg')
fig,ax=plt.subplots(2,1,figsize=(11,6),sharex=True)
for j,c in [('right_elbow','C3'),('left_elbow','C0')]: ax[0].plot(pv.index,pv[j],c,label=j,lw=1)
for j,c in [('right_knee','C3'),('left_knee','C0')]: ax[1].plot(pv.index,pv[j],c,label=j,lw=1)
ax[0].set_ylabel('elbow angle, deg (2D)'); ax[1].set_ylabel('knee angle, deg (2D)'); ax[1].set_xlabel('time, s')
for a in ax: a.legend(); a.grid(alpha=.3)
ax[0].set_title('strike2.mp4 – 2D image-plane joint angles (exploratory, not 3D)')
plt.tight_layout(); plt.savefig('joint_angles_over_time.png',dpi=130)
# strike detection: right-elbow extension peaks (approx.)
s=pv['right_elbow'].interpolate(limit=5)
s_win=s.where((s.index>=3)&(s.index<=15.5))  # walk-in/walk-out segments excluded
pk,_=find_peaks(s_win.fillna(0).values,height=140,distance=8,prominence=25)
summ=pd.DataFrame({'time_s':s.index[pk],'right_elbow_max_deg':s.values[pk]}).round(1)
summ.to_csv('strike_peaks_right_elbow.csv',index=False); print(summ); print(d.angle_deg.isna().groupby(d.joint).mean().round(2))
print(pv.describe().round(1).T[['count','min','max']])
# GIF skeleton-only on blank background
import mediapipe as mp
conn=mp.solutions.pose_connections if hasattr(mp.solutions,'pose_connections') else None
C=[(a,b) for a,b in mp.solutions.pose.POSE_CONNECTIONS if a>10 and b>10]  # drop all face landmarks
Wd,Hd=360,640; frames=[]
i0,i1=int(0.12*len(sk)),int(0.95*len(sk))
for k in range(i0,i1,2):
    img=np.full((Hd,Wd,3),255,np.uint8)
    S=sk[k]
    for a,b in C:
        if S[a][2]>=.5 and S[b][2]>=.5:
            cv2.line(img,(int(S[a][0]*Wd),int(S[a][1]*Hd)),(int(S[b][0]*Wd),int(S[b][1]*Hd)),(30,30,200),3)
    for n in range(11,33):
        if S[n][2]>=.5: cv2.circle(img,(int(S[n][0]*Wd),int(S[n][1]*Hd)),4,(0,0,0),-1)
    cv2.putText(img,f't={k/29.956:.2f}s  skeleton only',(8,20),cv2.FONT_HERSHEY_SIMPLEX,.5,(0,0,0),1)
    frames.append(img[:,:,::-1].copy()[:,:,::-1])
iio.mimsave('skeleton_only.gif',frames,duration=2/29.956,loop=0)
# best-strike still
t=summ.time_s.values[np.argmax(summ.right_elbow_max_deg)] if len(summ) else 5
k=int(t*29.956); ang_lbl=f"R elbow {summ.right_elbow_max_deg.max():.0f} deg (2D)"; im=frames[min(max((k-i0)//2,0),len(frames)-1)][:,:,::-1].copy(); cv2.putText(im,ang_lbl,(8,45),cv2.FONT_HERSHEY_SIMPLEX,.5,(0,0,200),1); cv2.imwrite('skeleton_peak_frame.png',im)
