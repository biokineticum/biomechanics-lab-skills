"""Reimplementation of the documented Video 2D Joint Angle Extractor pipeline
(MediaPipe solutions.pose, local models, CSV: frame,time_s,joint,angle_deg)
plus SUPPLEMENTARY outputs (plots, privacy-safe skeleton-only GIF) that are NOT part of the skill.
Usage: python extract_2d_angles.py input.mp4 outdir
"""
import sys, os, math, csv
import cv2, numpy as np
import mediapipe as mp
P = mp.solutions.pose.PoseLandmark
JOINTS = {  # name: (a, vertex, c)
 'left_elbow': (P.LEFT_SHOULDER,P.LEFT_ELBOW,P.LEFT_WRIST),
 'right_elbow': (P.RIGHT_SHOULDER,P.RIGHT_ELBOW,P.RIGHT_WRIST),
 'left_shoulder': (P.LEFT_HIP,P.LEFT_SHOULDER,P.LEFT_ELBOW),
 'right_shoulder': (P.RIGHT_HIP,P.RIGHT_SHOULDER,P.RIGHT_ELBOW),
 'left_hip': (P.LEFT_SHOULDER,P.LEFT_HIP,P.LEFT_KNEE),
 'right_hip': (P.RIGHT_SHOULDER,P.RIGHT_HIP,P.RIGHT_KNEE),
 'left_knee': (P.LEFT_HIP,P.LEFT_KNEE,P.LEFT_ANKLE),
 'right_knee': (P.RIGHT_HIP,P.RIGHT_KNEE,P.RIGHT_ANKLE),
}
MIN_VIS = 0.5
def ang(a,b,c):
    v1=a-b; v2=c-b
    n=np.linalg.norm(v1)*np.linalg.norm(v2)
    if n==0: return float('nan')
    return math.degrees(math.acos(np.clip(np.dot(v1,v2)/n,-1,1)))
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
cap = cv2.VideoCapture(src); fps = cap.get(cv2.CAP_PROP_FPS)
W=int(cap.get(3)); H=int(cap.get(4))
rows=[]; skel=[]; i=0
pose = mp.solutions.pose.Pose(static_image_mode=False, model_complexity=1,
        min_detection_confidence=0.5, min_tracking_confidence=0.5)
while True:
    ok, fr = cap.read()
    if not ok: break
    res = pose.process(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
    t = i/fps
    if res.pose_landmarks:
        L = res.pose_landmarks.landmark
        skel.append([(l.x,l.y,l.visibility) for l in L])
        for name,(a,b,c) in JOINTS.items():
            if min(L[a].visibility,L[b].visibility,L[c].visibility) < MIN_VIS:
                val=''
            else:
                pts=[np.array([L[k].x*W, L[k].y*H]) for k in (a,b,c)]  # pixel coords (aspect-correct)
                val=round(ang(*pts),2)
            rows.append((i,round(t,4),name,val))
    else:
        skel.append(None)
        for name in JOINTS: rows.append((i,round(t,4),name,''))
    i+=1
with open(os.path.join(out,'joint_angles.csv'),'w',newline='') as f:
    w=csv.writer(f); w.writerow(['frame','time_s','joint','angle_deg']); w.writerows(rows)
np.save(os.path.join(out,'_skel.npy'), np.array([s if s else [(np.nan,)*3]*33 for s in skel]))
print('frames',i,'fps',fps,'size',W,H,'detected',sum(s is not None for s in skel))
