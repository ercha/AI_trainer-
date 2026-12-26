#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""正式竞赛考纲扩展题：为 A-E 每个模块补足到 5 道强化训练。

本文件只生成 6.x.4 / 6.x.5 的新增题目与素材；原 6.x.1~3 由主生成器生成。
所有素材均可离线生成，避免训练阶段依赖外部下载。
"""
from __future__ import annotations

import json
import math
import os
import random
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw
from competition_real_exam_workflow import (enhance_task, pre_workflow_code, post_workflow_code, pre_workflow_answers, post_workflow_answers)
from competition_todo_alignment import alignment_answers, alignment_code

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "人工智能训练师三级素材" / "人工智能训练师三级上网素材"
ANS = ROOT / "人工智能训练师三级素材" / "操作题答案"
SEED = 20261020
random.seed(SEED)
np.random.seed(SEED)


def format_code_spacing(text):
    """为 Notebook 代码按逻辑块补充空行，只调整展示，不改变代码内容。"""
    lines=text.strip("\n").split("\n")
    out=[]
    for line in lines:
        stripped=line.strip()
        if not stripped:
            if out and out[-1]!="":
                out.append("")
            continue

        indent=len(line)-len(line.lstrip())
        if out and out[-1]!="":
            prev=out[-1]
            prev_indent=len(prev)-len(prev.lstrip())

            top_level_block=indent==0 and (
                stripped.startswith("class ")
                or stripped.startswith("def ")
                or stripped.startswith("for ")
                or stripped.startswith("while ")
                or stripped.startswith("with ")
                or stripped=="try:"
            )
            leaving_indented_block=(
                indent==0
                and prev_indent>0
                and not stripped.startswith(("elif ","else:","except ","except:","finally:"))
            )
            todo_section=stripped.startswith("# TODO")

            if top_level_block or leaving_indented_block or todo_section:
                out.append("")

        out.append(line.rstrip())

    while out and out[-1]=="":
        out.pop()
    return "\n".join(out)


def code_cell(text):
    text=format_code_spacing(text)
    return {"cell_type":"code","execution_count":None,"metadata":{},"outputs":[],
            "source":[x+"\n" for x in text.split("\n")]}


def md_cell(text):
    return {"cell_type":"markdown","metadata":{},
            "source":[x+"\n" for x in text.strip("\n").split("\n")]}


def write_nb(qid, title, task, cells):
    task = enhance_task(qid, task)
    align = alignment_code(qid)
    cells = [code_cell(pre_workflow_code(qid)), *cells]
    if align:
        cells = [*cells, code_cell(align)]
    cells = [*cells, code_cell(post_workflow_code(qid))]
    nb = {
        "cells":[md_cell(f"# {qid} {title}\n\n{task}\n\n> 按 TODO 编号补全代码。不要删除 TODO 标记。"), *cells],
        "metadata":{"kernelspec":{"display_name":"Python 3 (ipykernel)","language":"python","name":"python3"},
                    "language_info":{"name":"python","version":"3.12"}},
        "nbformat":4,"nbformat_minor":5,
    }
    p = SRC / qid
    p.mkdir(parents=True, exist_ok=True)
    (p / f"{qid}.ipynb").write_text(json.dumps(nb, ensure_ascii=False, indent=1)+"\n", encoding="utf-8")


def write_answer(qid, title, solution):
    ANS.mkdir(parents=True, exist_ok=True)
    parts = [*pre_workflow_answers(qid), solution.strip(), *alignment_answers(qid), *post_workflow_answers(qid)]
    solution = "\n".join(x for x in parts if x)
    (ANS / f"{qid}_答案.md").write_text(
        f"# {qid} {title} - 参考答案\n\n~~~python\n{solution}\n~~~\n",
        encoding="utf-8",
    )


def qdir(qid):
    p = SRC / qid
    p.mkdir(parents=True, exist_ok=True)
    return p


def gen_a4(qid):
    p = qdir(qid)
    d = p / "color_images"
    d.mkdir(exist_ok=True)
    for i in range(12):
        im = Image.new("RGB", (420, 280), (225, 225, 225))
        dr = ImageDraw.Draw(im)
        for j in range(2 + i % 3):
            x = 35 + j * 115 + (i * 13) % 35
            y = 45 + (j % 2) * 100
            dr.rectangle((x, y, x + 65, y + 55), fill=(230, 35, 35))
        for j in range(1 + (i + 1) % 3):
            x = 75 + j * 125
            y = 165 - (j % 2) * 95
            dr.ellipse((x, y, x + 55, y + 55), fill=(35, 80, 230))
        im.save(d / f"colors_{i:02d}.jpg")

    starter = """import cv2
from pathlib import Path
import pandas as pd
import numpy as np

INPUT=Path("color_images")
MASK=Path("red_masks"); VIS=Path("color_vis")
MASK.mkdir(exist_ok=True); VIS.mkdir(exist_ok=True)
rows=[]
for fp in sorted(INPUT.glob("*.jpg")):
    img=cv2.imread(str(fp))
    # TODO 1-1：BGR 转 HSV
    hsv=_____________
    # TODO 1-2：使用 cv2.inRange 提取 HSV 下限 [0,100,80]、上限 [10,255,255] 的低色相红色区域
    low_red=_____________
    # TODO 1-3：用 HSV [170,100,80]～[180,255,255] 提取高色相红色区域，再与低色相区域做 bitwise_or
    high_red=_____________
    mask=cv2.bitwise_or(low_red,high_red)
    kernel=np.ones((5,5),np.uint8)
    # TODO 2-1：使用已有 5×5 核，先开运算再闭运算，默认各执行 1 次
    clean=_____________
    contours,_=cv2.findContours(clean,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    count=0
    for c in contours:
        if cv2.contourArea(c)<500: continue
        x,y,w,h=cv2.boundingRect(c)
        cv2.rectangle(img,(x,y),(x+w,y+h),(0,255,0),2)
        count+=1
    cv2.imwrite(str(MASK/fp.name),clean)
    cv2.imwrite(str(VIS/fp.name),img)
    rows.append({"file":fp.name,"red_objects":count,"red_pixels":int((clean>0).sum())})
pd.DataFrame(rows).to_csv("color_detection.csv",index=False)
pd.DataFrame(rows)
"""
    sol = """cv2.cvtColor(img,cv2.COLOR_BGR2HSV)
cv2.inRange(hsv,np.array([0,100,80]),np.array([10,255,255]))
cv2.inRange(hsv,np.array([170,100,80]),np.array([180,255,255]))
cv2.morphologyEx(cv2.morphologyEx(mask,cv2.MORPH_OPEN,kernel),cv2.MORPH_CLOSE,kernel)"""
    write_nb(qid, "HSV 颜色目标提取与形态学检测",
             "使用 HSV 颜色空间提取红色目标，完成掩膜去噪、轮廓检测、目标框绘制与数量统计。",
             [code_cell(starter)])
    write_answer(qid, "HSV 颜色目标提取与形态学检测", sol)


def gen_a5(qid):
    p = qdir(qid)
    scenes = p / "template_scenes"
    scenes.mkdir(exist_ok=True)
    tpl = Image.new("RGB", (34, 34), (245, 245, 245))
    td = ImageDraw.Draw(tpl)
    td.rectangle((4, 4, 29, 29), outline=(20, 20, 20), width=3)
    td.line((8, 17, 26, 17), fill=(20, 20, 20), width=3)
    td.line((17, 8, 17, 26), fill=(20, 20, 20), width=3)
    tpl.save(p / "template.png")
    truth = []
    for i in range(12):
        im = Image.new("RGB", (360, 240), (180 + i, 195, 205))
        dr = ImageDraw.Draw(im)
        for k in range(6):
            x = 10 + (k * 51 + i * 7) % 300
            y = 12 + (k * 37 + i * 11) % 180
            dr.ellipse((x, y, x + 18, y + 18), outline=(70, 80, 90), width=2)
        x = 25 + (i * 23) % 285
        y = 35 + (i * 17) % 150
        im.paste(tpl, (x, y))
        im.save(scenes / f"scene_{i:02d}.png")
        truth.append({"file":f"scene_{i:02d}.png","x":x,"y":y,"w":34,"h":34})
    pd.DataFrame(truth).to_csv(p / "ground_truth.csv", index=False)

    starter = """import cv2
from pathlib import Path
import pandas as pd

INPUT=Path("template_scenes")
OUT=Path("template_vis"); OUT.mkdir(exist_ok=True)
template=cv2.imread("template.png",cv2.IMREAD_GRAYSCALE)
th,tw=template.shape[:2]
rows=[]
for fp in sorted(INPUT.glob("*.png")):
    img=cv2.imread(str(fp))
    gray=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
    # TODO 1-1：使用 TM_CCOEFF_NORMED 做模板匹配
    result=_____________
    # TODO 1-2：取得最大匹配分数和位置
    min_val,max_val,min_loc,max_loc=_____________
    x,y=max_loc
    cv2.rectangle(img,(x,y),(x+tw,y+th),(0,255,0),2)
    cv2.imwrite(str(OUT/fp.name),img)
    rows.append({"file":fp.name,"x":x,"y":y,"score":float(max_val)})
pred=pd.DataFrame(rows)
truth=pd.read_csv("ground_truth.csv")
merged=pred.merge(truth,on="file",suffixes=("_pred","_true"))
merged["center_error"]=((merged.x_pred-merged.x_true)**2+(merged.y_pred-merged.y_true)**2)**0.5
merged.to_csv("template_detection.csv",index=False)
merged
"""
    sol = """cv2.matchTemplate(gray,template,cv2.TM_CCOEFF_NORMED)
cv2.minMaxLoc(result)"""
    write_nb(qid, "OpenCV 模板匹配目标检测",
             "使用 matchTemplate 在复杂背景中定位指定目标，输出匹配分数、目标框与定位误差。",
             [code_cell(starter)])
    write_answer(qid, "OpenCV 模板匹配目标检测", sol)


def gen_b4(qid):
    p = qdir(qid)
    rng = np.random.default_rng(SEED + 4)
    n = 720
    x1 = rng.normal(0, 1, n)
    x2 = rng.normal(0, 1, n)
    x3 = rng.normal(0, 1, n)
    x4 = rng.normal(0, 1, n)
    score = 1.4*x1 - 1.0*x2 + 0.7*x3*x4 + rng.normal(0, 0.65, n)
    y = (score > 0).astype(int)
    pd.DataFrame({"f1":x1,"f2":x2,"f3":x3,"f4":x4,"target":y}).to_csv(p/"classification.csv",index=False)

    starter = """import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier
from sklearn.metrics import accuracy_score,recall_score,f1_score,confusion_matrix

df=pd.read_csv("classification.csv")
X=df.drop(columns="target"); y=df["target"]
X_train,X_test,y_train,y_test=train_test_split(X,y,test_size=.2,random_state=42,stratify=y)
# TODO 1-1：建立 LogisticRegression(max_iter=1000)、默认 SVC()、KNeighborsClassifier(n_neighbors=7) 三个分类器
models=_____________
rows=[]
for name,model in models.items():
    pipe=Pipeline([("scaler",StandardScaler()),("model",model)])
    pipe.fit(X_train,y_train)
    pred=pipe.predict(X_test)
    # TODO 2-1：准确率
    acc=_____________
    # TODO 2-2：召回率
    recall=_____________
    # TODO 2-3：F1
    f1=_____________
    tn,fp,fn,tp=confusion_matrix(y_test,pred).ravel()
    rows.append({"model":name,"accuracy":acc,"recall":recall,"f1":f1,
                 "tn":tn,"fp":fp,"fn":fn,"tp":tp})
result=pd.DataFrame(rows).sort_values("f1",ascending=False)
result.to_csv("classifier_comparison.csv",index=False)
result
"""
    sol = """{"LogisticRegression":LogisticRegression(max_iter=1000),"SVM":SVC(),"KNN":KNeighborsClassifier(n_neighbors=7)}
accuracy_score(y_test,pred)
recall_score(y_test,pred)
f1_score(y_test,pred)"""
    write_nb(qid, "逻辑回归、SVM 与 KNN 分类器对比",
             "对同一二分类数据完成标准化、训练、预测，并使用准确率、召回率、F1 和混淆矩阵比较三种分类器。",
             [code_cell(starter)])
    write_answer(qid, "逻辑回归、SVM 与 KNN 分类器对比", sol)


def gen_b5(qid):
    p = qdir(qid)
    rng = np.random.default_rng(SEED + 5)
    centers = np.array([[-3,-2,0,1],[0,3,2,-1],[3,-1,-2,2]], dtype=float)
    X = np.vstack([rng.normal(c, .7, size=(150,4)) for c in centers])
    noise = rng.uniform(-6,6,size=(30,4))
    X = np.vstack([X,noise])
    pd.DataFrame(X,columns=["x1","x2","x3","x4"]).to_csv(p/"cluster_features.csv",index=False)

    starter = """import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans,AgglomerativeClustering,DBSCAN
from sklearn.mixture import GaussianMixture
from sklearn.metrics import silhouette_score
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE

df=pd.read_csv("cluster_features.csv")
# TODO 1-1：标准化
X=_____________
# TODO 1-2：建立 KMeans(k=3,random_state=42,n_init=10)、Agglomerative(k=3)、DBSCAN(eps=0.8,min_samples=6)、GMM(n_components=3,random_state=42)
models=_____________
rows=[]; labels_all={}
for name,model in models.items():
    labels=model.fit_predict(X)
    labels_all[name]=labels
    valid=labels!=-1
    unique=np.unique(labels[valid])
    score=silhouette_score(X[valid],labels[valid]) if valid.sum()>2 and len(unique)>1 else float("nan")
    rows.append({"model":name,"clusters":len(unique),"silhouette":score,"noise":int((labels==-1).sum())})
comparison=pd.DataFrame(rows)
comparison.to_csv("cluster_comparison.csv",index=False)

# TODO 2-1：PCA 降到二维
pca_xy=_____________
# TODO 2-2：使用 TSNE(n_components=2,random_state=42,perplexity=30,init=pca,learning_rate=auto) 降到二维
tsne_xy=_____________
out=df.copy()
out["kmeans"]=labels_all["KMeans"]
out["dbscan"]=labels_all["DBSCAN"]
out["pca_x"],out["pca_y"]=pca_xy[:,0],pca_xy[:,1]
out["tsne_x"],out["tsne_y"]=tsne_xy[:,0],tsne_xy[:,1]
out.to_csv("cluster_results.csv",index=False)
fig,ax=plt.subplots(1,2,figsize=(11,4))
ax[0].scatter(pca_xy[:,0],pca_xy[:,1],c=labels_all["KMeans"],s=12); ax[0].set_title("PCA")
ax[1].scatter(tsne_xy[:,0],tsne_xy[:,1],c=labels_all["KMeans"],s=12); ax[1].set_title("t-SNE")
plt.tight_layout(); plt.savefig("pca_tsne.png",dpi=150)
comparison
"""
    sol = """StandardScaler().fit_transform(df)
{"KMeans":KMeans(n_clusters=3,random_state=42,n_init=10),"Agglomerative":AgglomerativeClustering(n_clusters=3),"DBSCAN":DBSCAN(eps=.8,min_samples=6),"GMM":GaussianMixture(n_components=3,random_state=42)}
PCA(n_components=2).fit_transform(X)
TSNE(n_components=2,random_state=42,perplexity=30,init="pca",learning_rate="auto").fit_transform(X)"""
    write_nb(qid, "多聚类算法与 PCA/t-SNE 可视化",
             "比较 K-Means、层次聚类、DBSCAN、高斯混合模型，并使用 PCA 与 t-SNE 对高维样本进行二维可视化。",
             [code_cell(starter)])
    write_answer(qid, "多聚类算法与 PCA/t-SNE 可视化", sol)


def gen_c4(qid):
    p = qdir(qid)
    imgs = p/"detection_images"; imgs.mkdir(exist_ok=True)
    anns=[]; preds=[]
    yolo_dir=p/"yolo_labels"; yolo_dir.mkdir(exist_ok=True)
    rng=np.random.default_rng(SEED+34)
    for i in range(10):
        im=Image.new("RGB",(128,128),(35,45,55))
        dr=ImageDraw.Draw(im)
        x1=int(rng.integers(12,55)); y1=int(rng.integers(12,55))
        w=int(rng.integers(35,55)); h=int(rng.integers(30,50))
        x2=min(x1+w,120); y2=min(y1+h,120)
        dr.rectangle((x1,y1,x2,y2),fill=(220,150,40))
        name=f"det_{i:02d}.png"; im.save(imgs/name)
        anns.append({"file":name,"x1":x1,"y1":y1,"x2":x2,"y2":y2})
        cx=((x1+x2)/2)/128; cy=((y1+y2)/2)/128
        nw=(x2-x1)/128; nh=(y2-y1)/128
        (yolo_dir/f"{Path(name).stem}.txt").write_text(f"0 {cx:.6f} {cy:.6f} {nw:.6f} {nh:.6f}\n")
        dx=int(rng.integers(-5,6)); dy=int(rng.integers(-5,6))
        preds.append({"file":name,"x1":max(0,x1+dx),"y1":max(0,y1+dy),
                      "x2":min(127,x2+dx),"y2":min(127,y2+dy),"score":float(rng.uniform(.75,.98))})
    pd.DataFrame(anns).to_csv(p/"annotations.csv",index=False)
    pd.DataFrame(preds).to_csv(p/"baseline_predictions.csv",index=False)

    starter = """import json
import cv2
import pandas as pd
import torch
from torchvision.transforms.functional import to_tensor
from torchvision.models.detection import fasterrcnn_mobilenet_v3_large_320_fpn

ann=pd.read_csv("annotations.csv")

def read_yolo_label(image_file):
    cls,cx,cy,w,h=map(float,open("yolo_labels/"+image_file.replace(".png",".txt")).read().split())
    # TODO 1-1：按输入图片 128×128，将归一化中心点 cx/cy 和宽高 w/h 转成像素 xyxy
    return _____________

yolo_boxes=[read_yolo_label(x) for x in ann.file]
# TODO 1-2：使用 fasterrcnn_mobilenet_v3_large_320_fpn，weights=None、weights_backbone=None、num_classes=2、min_size=max_size=128
model=_____________
model.train()
row=ann.iloc[0]
img=cv2.cvtColor(cv2.imread("detection_images/"+row.file),cv2.COLOR_BGR2RGB)
x=to_tensor(img)
target={"boxes":torch.tensor([[row.x1,row.y1,row.x2,row.y2]],dtype=torch.float32),
        "labels":torch.tensor([1],dtype=torch.int64)}
# TODO 1-3：使用 torch.optim.SGD(model.parameters(),lr=0.001,momentum=0.9)
optimizer=_____________
losses=model([x],[target])
# TODO 1-4：合计检测损失
loss=_____________
optimizer.zero_grad(); loss.backward(); optimizer.step()

def iou(a,b):
    ix1=max(a[0],b[0]); iy1=max(a[1],b[1]); ix2=min(a[2],b[2]); iy2=min(a[3],b[3])
    # TODO 2-1：交集面积
    inter=_____________
    area_a=max(0,a[2]-a[0])*max(0,a[3]-a[1]); area_b=max(0,b[2]-b[0])*max(0,b[3]-b[1])
    return inter/max(area_a+area_b-inter,1e-9)

pred=pd.read_csv("baseline_predictions.csv")
m=ann.merge(pred,on="file",suffixes=("_true","_pred"))
m["iou"]=[iou([r.x1_true,r.y1_true,r.x2_true,r.y2_true],[r.x1_pred,r.y1_pred,r.x2_pred,r.y2_pred]) for _,r in m.iterrows()]
ap50=float((m.iou>=.5).mean())
metrics={"training_loss":float(loss.detach()),"AP50":ap50,"mean_iou":float(m.iou.mean())}
open("detection_metrics.json","w").write(json.dumps(metrics,indent=2))
r=m.iloc[0]; vis=cv2.imread("detection_images/"+r.file)
cv2.rectangle(vis,(int(r.x1_true),int(r.y1_true)),(int(r.x2_true),int(r.y2_true)),(0,255,0),2)
cv2.rectangle(vis,(int(r.x1_pred),int(r.y1_pred)),(int(r.x2_pred),int(r.y2_pred)),(0,0,255),2)
cv2.imwrite("detection_preview.png",vis)
metrics
"""
    sol = """[(cx-w/2)*128,(cy-h/2)*128,(cx+w/2)*128,(cy+h/2)*128]
fasterrcnn_mobilenet_v3_large_320_fpn(weights=None,weights_backbone=None,num_classes=2,min_size=128,max_size=128)
torch.optim.SGD(model.parameters(),lr=0.001,momentum=0.9)
sum(losses.values())
max(0,ix2-ix1)*max(0,iy2-iy1)"""
    write_nb(qid, "YOLO 标注、Faster R-CNN 目标检测与 AP50",
             "掌握 YOLO 归一化标注格式与 xyxy 转换，并使用 torchvision Faster R-CNN 完成检测模型构建、一次训练更新、IoU/AP50 和可视化。",
             [code_cell(starter)])
    write_answer(qid, "YOLO 标注、Faster R-CNN 目标检测与 AP50", sol)


def gen_c5(qid):
    p=qdir(qid)
    imgs=p/"seg_images"; masks=p/"seg_masks"; imgs.mkdir(exist_ok=True); masks.mkdir(exist_ok=True)
    rng=np.random.default_rng(SEED+35)
    for i in range(48):
        im=Image.new("L",(64,64),20); mk=Image.new("L",(64,64),0)
        di=ImageDraw.Draw(im); dm=ImageDraw.Draw(mk)
        x=int(rng.integers(8,30)); y=int(rng.integers(8,30)); w=int(rng.integers(18,30)); h=int(rng.integers(18,30))
        di.ellipse((x,y,x+w,y+h),fill=200); dm.ellipse((x,y,x+w,y+h),fill=255)
        noise=rng.normal(0,10,(64,64)).astype(np.int16)
        arr=np.clip(np.array(im,dtype=np.int16)+noise,0,255).astype(np.uint8)
        Image.fromarray(arr).save(imgs/f"seg_{i:03d}.png"); mk.save(masks/f"seg_{i:03d}.png")

    starter = """import json
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import torch
from torch import nn
from torch.utils.data import TensorDataset,DataLoader
from torchvision.models.segmentation import deeplabv3_resnet50
from PIL import Image

X=np.stack([np.array(Image.open(p),dtype=np.float32)/255 for p in sorted(Path("seg_images").glob("*.png"))])[:,None]
Y=np.stack([np.array(Image.open(p),dtype=np.float32)/255 for p in sorted(Path("seg_masks").glob("*.png"))])[:,None]
loader=DataLoader(TensorDataset(torch.tensor(X),torch.tensor(Y)),batch_size=8,shuffle=True)

class TinyUNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.e1=nn.Sequential(nn.Conv2d(1,16,3,padding=1),nn.ReLU(),nn.Conv2d(16,16,3,padding=1),nn.ReLU())
        self.pool=nn.MaxPool2d(2)
        self.e2=nn.Sequential(nn.Conv2d(16,32,3,padding=1),nn.ReLU())
        # TODO 1-1：使用 ConvTranspose2d(in_channels=32,out_channels=16,kernel_size=2,stride=2) 实现 2 倍上采样
        self.up=_____________
        self.out=nn.Conv2d(32,1,1)
    def forward(self,x):
        e1=self.e1(x); e2=self.e2(self.pool(e1)); u=self.up(e2)
        # TODO 1-2：按通道维 dim=1 拼接 u 与 e1，形成 32 通道特征
        z=_____________
        return self.out(z)

model=TinyUNet()
# TODO 1-3：二值分割 logits 使用 nn.BCEWithLogitsLoss() 计算损失
criterion=_____________
optimizer=torch.optim.Adam(model.parameters(),lr=0.003)
for epoch in range(4):
    for x,y in loader:
        optimizer.zero_grad(); logits=model(x); loss=criterion(logits,y); loss.backward(); optimizer.step()

with torch.no_grad():
    pred=(torch.sigmoid(model(torch.tensor(X[:8])))>.5).float()
    truth=torch.tensor(Y[:8])
    inter=(pred*truth).sum().item(); union=((pred+truth)>0).sum().item()
    iou=inter/max(union,1)
# TODO 1-4：使用 deeplabv3_resnet50(weights=None,weights_backbone=None,num_classes=2) 创建离线模型
deeplab=_____________
deeplab.eval()
with torch.inference_mode():
    deeplab_shape=list(deeplab(torch.tensor(np.repeat(X[:1],3,axis=1)))["out"].shape)
json.dump({"mean_iou":iou,"deeplab_output_shape":deeplab_shape},open("segmentation_metrics.json","w"),indent=2)
fig,ax=plt.subplots(2,3,figsize=(8,5))
for i in range(3):
    ax[0,i].imshow(X[i,0],cmap="gray"); ax[0,i].axis("off")
    ax[1,i].imshow(pred[i,0],cmap="gray"); ax[1,i].axis("off")
plt.tight_layout(); plt.savefig("segmentation_preview.png",dpi=150)

# 轻量 GAN：学习 16×16 掩膜分布，训练少量步骤用于熟悉生成流程
real=torch.nn.functional.interpolate(torch.tensor(Y),size=(16,16)).flatten(1)
G=nn.Sequential(nn.Linear(32,128),nn.ReLU(),nn.Linear(128,256),nn.Sigmoid())
D=nn.Sequential(nn.Linear(256,64),nn.LeakyReLU(.2),nn.Linear(64,1),nn.Sigmoid())
# TODO 2-1：GAN 判别器输出已使用 Sigmoid，使用 nn.BCELoss()
bce=_____________
go=torch.optim.Adam(G.parameters(),lr=.002); do=torch.optim.Adam(D.parameters(),lr=.002)
for step in range(40):
    idx=torch.randint(0,len(real),(16,)); rb=real[idx]
    z=torch.randn(16,32); fake=G(z)
    do.zero_grad(); dl=bce(D(rb),torch.ones(16,1))+bce(D(fake.detach()),torch.zeros(16,1)); dl.backward(); do.step()
    go.zero_grad(); fake=G(torch.randn(16,32)); gl=bce(D(fake),torch.ones(16,1)); gl.backward(); go.step()
with torch.no_grad(): samples=G(torch.randn(9,32)).reshape(-1,16,16).numpy()
fig,ax=plt.subplots(3,3,figsize=(5,5))
for a,s in zip(ax.ravel(),samples): a.imshow(s,cmap="gray"); a.axis("off")
plt.tight_layout(); plt.savefig("gan_samples.png",dpi=150)
print({"IoU":iou,"G_loss":float(gl.detach()),"D_loss":float(dl.detach())})
"""
    sol = """nn.ConvTranspose2d(32,16,2,stride=2)
torch.cat([u,e1],dim=1)
nn.BCEWithLogitsLoss()
deeplabv3_resnet50(weights=None,weights_backbone=None,num_classes=2)
nn.BCELoss()"""
    write_nb(qid, "U-Net/DeepLab 语义分割与轻量 GAN 图像生成",
             "在本地合成数据上完成 U-Net 跳跃连接与 IoU 评估，掌握 DeepLabV3 离线模型调用，并训练轻量 GAN 生成掩膜样本。",
             [code_cell(starter)])
    write_answer(qid, "U-Net/DeepLab 语义分割与轻量 GAN 图像生成", sol)


def gen_d4(qid):
    p=qdir(qid)
    ner_rows=[
        ("张伟今天到北京大学参加会议","张伟|北京大学"),
        ("李娜从上海前往杭州阿里巴巴园区","李娜|上海|杭州|阿里巴巴"),
        ("王强在深圳腾讯公司负责项目","王强|深圳|腾讯"),
        ("陈晨计划去南京大学交流","陈晨|南京大学"),
        ("刘洋在广州参加华为技术论坛","刘洋|广州|华为"),
    ]
    pd.DataFrame(ner_rows,columns=["text","expected"]).to_csv(p/"ner_texts.csv",index=False)
    pairs=[
        ("我 喜欢 苹果","i like apples"),("我 喜欢 音乐","i like music"),
        ("他 学习 Python","he studies python"),("她 学习 人工智能","she studies ai"),
        ("我们 去 学校","we go school"),("他们 去 北京","they go beijing"),
        ("今天 天气 很好","today weather good"),("机器 学习 很 有趣","machine learning is interesting"),
    ]
    pd.DataFrame(pairs,columns=["zh","en"]).to_csv(p/"translation_pairs.csv",index=False)

    starter = """import json
import pandas as pd
import numpy as np
import jieba.posseg as pseg
import torch
from torch import nn
from nltk.translate.bleu_score import sentence_bleu,SmoothingFunction

ner=pd.read_csv("ner_texts.csv")
def extract_entities(text):
    # TODO 1-1：jieba 词性标注
    words=_____________
    # nr 人名、ns 地名、nt 机构
    return [w.word for w in words if w.flag in {"nr","ns","nt"}]
ner["entities"]=ner.text.apply(lambda s:"|".join(extract_entities(s)))
ner.to_csv("ner_results.csv",index=False)

pairs=pd.read_csv("translation_pairs.csv")
PAD,BOS,EOS=0,1,2
src_chars=sorted(set("".join(pairs.zh.tolist()).replace(" ","")))
tgt_words=sorted(set(" ".join(pairs.en.tolist()).split()))
src_stoi={c:i+3 for i,c in enumerate(src_chars)}
tgt_stoi={w:i+3 for i,w in enumerate(tgt_words)}
tgt_itos={i:w for w,i in tgt_stoi.items()}

max_src=max(len(x.replace(" ","")) for x in pairs.zh)+1
max_tgt=max(len(x.split()) for x in pairs.en)+2

def encode_src(s):
    ids=[src_stoi[c] for c in s.replace(" ","")]+[EOS]
    return ids+[PAD]*(max_src-len(ids))

def encode_tgt(s):
    ids=[BOS]+[tgt_stoi[w] for w in s.split()]+[EOS]
    return ids+[PAD]*(max_tgt-len(ids))

src=torch.tensor([encode_src(s) for s in pairs.zh],dtype=torch.long)
tgt=torch.tensor([encode_tgt(s) for s in pairs.en],dtype=torch.long)

class Translator(nn.Module):
    def __init__(self):
        super().__init__()
        d=32
        self.src_emb=nn.Embedding(len(src_stoi)+3,d,padding_idx=PAD)
        self.tgt_emb=nn.Embedding(len(tgt_stoi)+3,d,padding_idx=PAD)
        self.src_pos=nn.Embedding(max_src,d)
        self.tgt_pos=nn.Embedding(max_tgt,d)
        # TODO 2-1：创建 nn.Transformer(d_model=32,nhead=4,num_encoder_layers=2,num_decoder_layers=2,dim_feedforward=64,batch_first=True)
        self.tr=_____________
        self.fc=nn.Linear(d,len(tgt_stoi)+3)
    def forward(self,src_ids,tgt_ids):
        sp=torch.arange(src_ids.size(1)).unsqueeze(0)
        tp=torch.arange(tgt_ids.size(1)).unsqueeze(0)
        se=self.src_emb(src_ids)+self.src_pos(sp)
        te=self.tgt_emb(tgt_ids)+self.tgt_pos(tp)
        mask=nn.Transformer.generate_square_subsequent_mask(tgt_ids.size(1))
        z=self.tr(se,te,tgt_mask=mask)
        return self.fc(z)

torch.manual_seed(42)
model=Translator()
# TODO 2-2：交叉熵损失，忽略 PAD
loss_fn=_____________
opt=torch.optim.Adam(model.parameters(),lr=.01)
for epoch in range(350):
    opt.zero_grad()
    logits=model(src,tgt[:,:-1])
    loss=loss_fn(logits.reshape(-1,logits.size(-1)),tgt[:,1:].reshape(-1))
    loss.backward(); opt.step()

def greedy_decode(src_one):
    out=[BOS]
    for _ in range(max_tgt-1):
        y=torch.tensor([out],dtype=torch.long)
        with torch.no_grad():
            nxt=int(model(src_one,y)[0,-1].argmax())
        if nxt==EOS: break
        if nxt!=PAD: out.append(nxt)
    return " ".join(tgt_itos[i] for i in out[1:] if i in tgt_itos)

rows=[]
smooth=SmoothingFunction().method1
for i in range(len(pairs)):
    prediction=greedy_decode(src[i:i+1])
    ref=pairs.iloc[i].en.split(); hyp=prediction.split()
    # TODO 3-1：使用 sentence_bleu 的 2-gram 权重 weights=(0.5,0.5)，并使用题目给定 smooth 平滑器
    bleu=_____________
    rows.append({"source":pairs.iloc[i].zh,"reference":pairs.iloc[i].en,
                 "prediction":prediction,"bleu2":bleu})
out=pd.DataFrame(rows)
out.to_csv("translation_results.csv",index=False)
print("平均 BLEU-2",out.bleu2.mean())
"""
    sol = """list(pseg.cut(text))
nn.Transformer(d_model=32,nhead=4,num_encoder_layers=2,num_decoder_layers=2,dim_feedforward=64,batch_first=True)
nn.CrossEntropyLoss(ignore_index=PAD)
sentence_bleu([ref],hyp,weights=(0.5,0.5),smoothing_function=smooth)"""
    write_nb(qid, "命名实体识别与 Transformer 翻译/BLEU",
             "使用 jieba 词性完成中文实体提取，并构建真正的 encoder-decoder Transformer，通过 teacher forcing 训练、greedy decoding 生成英文短句并计算 BLEU-2。",
             [code_cell(starter)])
    write_answer(qid, "命名实体识别与 Transformer 翻译/BLEU", sol)


def gen_d5(qid):
    p=qdir(qid)
    tasks=[
        {"task":"summary","prompt":"学校上线新的AI实训平台，支持课程资源、在线练习、自动评分和学习分析，请生成一句摘要。",
         "reference":"学校上线支持练习、评分和学习分析的AI实训平台"},
        {"task":"summary","prompt":"图书馆延长开放时间并新增自助借还设备，方便学生晚间学习，请生成一句摘要。",
         "reference":"图书馆延长开放并新增自助借还设备"},
        {"task":"dialogue","prompt":"学生：我的校园卡丢了怎么办？请用客服口吻回复。",
         "reference":"请尽快挂失校园卡，并到服务中心补办"},
        {"task":"dialogue","prompt":"学生：忘记教务系统密码怎么办？请用客服口吻回复。",
         "reference":"请通过密码找回功能重置，无法处理时联系教务服务中心"},
        {"task":"poem","prompt":"以校园秋天为主题写两句短诗。",
         "reference":"秋风轻过校园路，金叶满阶伴书声"},
    ]
    pd.DataFrame(tasks).to_csv(p/"generation_tasks.csv",index=False)

    starter = """import os,json,requests
import pandas as pd

df=pd.read_csv("generation_tasks.csv")
BASE=os.getenv("OPENAI_BASE_URL",""); KEY=os.getenv("OPENAI_API_KEY",""); MODEL=os.getenv("OPENAI_MODEL","")

def call_gpt(prompt):
    if not (BASE and KEY and MODEL):
        return prompt.split("，")[0][:32]
    # TODO 1-1：请求 BASE/v1/chat/completions，Bearer Key，MODEL、user prompt，temperature=0.3，timeout=60
    r=_____________
    r.raise_for_status()
    # TODO 1-2：提取生成文本
    return _____________

def lcs(a,b):
    m,n=len(a),len(b); dp=[[0]*(n+1) for _ in range(m+1)]
    for i in range(m):
        for j in range(n):
            dp[i+1][j+1]=dp[i][j]+1 if a[i]==b[j] else max(dp[i][j+1],dp[i+1][j])
    return dp[m][n]

def rouge_l(pred,ref):
    common=lcs(pred,ref)
    p=common/max(len(pred),1); r=common/max(len(ref),1)
    # TODO 2-1：ROUGE-L F1
    return _____________

rows=[]
for _,r in df.iterrows():
    ans=call_gpt(r.prompt)
    rows.append({"task":r.task,"prompt":r.prompt,"reference":r.reference,
                 "answer":ans,"rouge_l":rouge_l(ans,r.reference)})
out=pd.DataFrame(rows)
out.to_csv("generation_results.csv",index=False)
report={"average_rouge_l":float(out.rouge_l.mean()),
        "by_task":out.groupby("task").rouge_l.mean().to_dict()}
open("rouge_report.json","w",encoding="utf-8").write(json.dumps(report,ensure_ascii=False,indent=2))
report
"""
    sol = """requests.post(BASE.rstrip("/")+"/v1/chat/completions",headers={"Authorization":f"Bearer {KEY}","Content-Type":"application/json"},json={"model":MODEL,"messages":[{"role":"user","content":prompt}],"temperature":0.3},timeout=60)
r.json()["choices"][0]["message"]["content"]
0 if p+r==0 else 2*p*r/(p+r)"""
    write_nb(qid, "GPT 文本摘要、对话/诗歌生成与 ROUGE",
             "调用 OpenAI 兼容 GPT 接口完成摘要、对话回复和诗歌生成，并实现 ROUGE-L 自动评价；未配置 API 时保留离线基线。",
             [code_cell(starter)])
    write_answer(qid, "GPT 文本摘要、对话/诗歌生成与 ROUGE", sol)


def gen_e4(qid):
    p=qdir(qid)
    rng=np.random.default_rng(SEED+54)
    n=240; seq=16; vocab=128
    ids=rng.integers(5,vocab,size=(n,seq),dtype=np.int64)
    labels=((ids[:,:4].mean(1)+ids[:,4:8].mean(1))>125).astype(np.int64)
    np.savez(p/"lora_train.npz",input_ids=ids,attention_mask=np.ones_like(ids),labels=labels)

    starter = """import json,time
import numpy as np
import pandas as pd
import torch
from transformers import BertConfig,BertForSequenceClassification
from peft import LoraConfig,get_peft_model

data=np.load("lora_train.npz")
ids=torch.tensor(data["input_ids"],dtype=torch.long)
mask=torch.tensor(data["attention_mask"],dtype=torch.long)
labels=torch.tensor(data["labels"],dtype=torch.long)
config=BertConfig(vocab_size=128,hidden_size=48,num_hidden_layers=2,num_attention_heads=4,
                  intermediate_size=96,num_labels=2,max_position_embeddings=64)
base=BertForSequenceClassification(config)
# TODO 1-1：设置 LoraConfig：r=4、lora_alpha=8、lora_dropout=0.05、target_modules=[query,value]、task_type=SEQ_CLS
lora_cfg=_____________
# TODO 1-2：包装为 PEFT 模型
model=_____________
trainable=sum(p.numel() for p in model.parameters() if p.requires_grad)
total=sum(p.numel() for p in model.parameters())
opt=torch.optim.AdamW((p for p in model.parameters() if p.requires_grad),lr=.01)
model.train()
for epoch in range(5):
    order=torch.randperm(len(ids))
    for start in range(0,len(ids),32):
        idx=order[start:start+32]
        out=model(input_ids=ids[idx],attention_mask=mask[idx],labels=labels[idx])
        opt.zero_grad(); out.loss.backward(); opt.step()
model.eval()
with torch.inference_mode():
    pred=model(input_ids=ids,attention_mask=mask).logits.argmax(1)
acc=float((pred==labels).float().mean())
model.save_pretrained("lora_adapter")

def benchmark(batch):
    loops=20
    t0=time.perf_counter()
    with torch.inference_mode():
        for _ in range(loops):
            model(input_ids=ids[:batch],attention_mask=mask[:batch])
    elapsed=time.perf_counter()-t0
    # TODO 2-1：采用 throughput=batch*loops/elapsed 计算每秒处理样本数
    throughput=_____________
    return {"batch":batch,"latency_ms":elapsed/loops*1000,"throughput":throughput}

bench=pd.DataFrame([benchmark(1),benchmark(8),benchmark(32)])
bench.to_csv("benchmark.csv",index=False)
metrics={"accuracy":acc,"trainable_params":trainable,"total_params":total,
         "trainable_ratio":trainable/total}
open("lora_metrics.json","w").write(json.dumps(metrics,indent=2))
metrics,bench
"""
    sol = """LoraConfig(r=4,lora_alpha=8,lora_dropout=0.05,target_modules=["query","value"],task_type="SEQ_CLS")
get_peft_model(base,lora_cfg)
batch*loops/elapsed"""
    write_nb(qid, "LoRA/PEFT 微调与推理性能评测",
             "使用本地随机初始化的小型 BERT 完成 LoRA/PEFT 参数高效微调，统计可训练参数比例、准确率、延迟与吞吐量，全程无需下载模型。",
             [code_cell(starter)])
    write_answer(qid, "LoRA/PEFT 微调与推理性能评测", sol)


def gen_e5(qid):
    p=qdir(qid)
    kd=p/"knowledge_docs"; kd.mkdir(exist_ok=True)
    docs={
        "请假制度.txt":"学生请假需提前提交申请。一天以内由班主任审批，超过一天需要系部审批。紧急情况可先电话报备后补手续。",
        "机房制度.txt":"进入机房不得携带饮料。上机必须使用本人账号，禁止安装无关软件。发现设备故障应立即报告教师。",
        "奖学金制度.txt":"综合成绩排名前10%的学生可申请一等奖学金，前25%可申请二等奖学金，同时要求本学期无纪律处分。",
    }
    for name,txt in docs.items(): (kd/name).write_text(txt,encoding="utf-8")
    qs=[
        ("请假两天由谁审批？","系部审批"),
        ("机房能不能带饮料？","不得携带饮料"),
        ("一等奖学金排名要求是什么？","前10%"),
    ]
    pd.DataFrame(qs,columns=["question","expected"]).to_csv(p/"eval_questions.csv",index=False)

    starter = '''import os,time,json
from pathlib import Path
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

chunks=[]
for fp in Path("knowledge_docs").glob("*.txt"):
    for text in fp.read_text(encoding="utf-8").splitlines():
        if text.strip(): chunks.append({"source":fp.name,"text":text.strip()})
texts=[x["text"] for x in chunks]
# TODO 1-1：使用默认 TfidfVectorizer() 拟合全部知识文本，构造检索矩阵
vectorizer=_____________; matrix=vectorizer.fit_transform(texts)

def retrieve(query,k=2):
    q=vectorizer.transform([query]); score=cosine_similarity(q,matrix)[0]
    # TODO 1-2：按相似度取 Top-K
    idx=_____________
    return [chunks[i] for i in idx]

def answer(query):
    refs=retrieve(query,2)
    context="\\n".join(f"[{x['source']}] {x['text']}" for x in refs)
    return context

eval_df=pd.read_csv("eval_questions.csv")
rows=[]
for _,r in eval_df.iterrows():
    t=time.perf_counter(); ans=answer(r.question); dt=time.perf_counter()-t
    rows.append({"question":r.question,"answer":ans,"correct":int(r.expected in ans),"latency_ms":dt*1000})
result=pd.DataFrame(rows)
# TODO 2-1：每秒可处理查询数
throughput=_____________
pd.DataFrame([{"accuracy":result.correct.mean(),"avg_latency_ms":result.latency_ms.mean(),
               "throughput_qps":throughput}]).to_csv("benchmark.csv",index=False)

APP = """from pathlib import Path
import tkinter as tk
from tkinter.scrolledtext import ScrolledText
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

chunks=[]
for fp in Path('knowledge_docs').glob('*.txt'):
    text=fp.read_text(encoding='utf-8')
    chunks.append((fp.name,text))
vec=TfidfVectorizer(analyzer="char",ngram_range=(2,4)); mat=vec.fit_transform([x[1] for x in chunks])

def ask():
    q=entry.get().strip()
    s=cosine_similarity(vec.transform([q]),mat)[0]
    i=int(s.argmax())
    output.delete('1.0',tk.END)
    output.insert(tk.END,f'来源：{chunks[i][0]}\\\\n\\\\n{chunks[i][1]}')

root=tk.Tk(); root.title('智慧校园制度问答')
entry=tk.Entry(root,width=70); entry.pack(padx=12,pady=8)
tk.Button(root,text='查询',command=ask).pack()
output=ScrolledText(root,width=76,height=16); output.pack(padx=12,pady=8)
root.mainloop()
"""
Path("app.py").write_text(APP,encoding="utf-8")
Path("README.md").write_text(f"""# 智慧校园制度问答原型

## 需求分析
学生需要快速查询请假、机房和奖学金制度；系统应返回相关制度内容，并能够离线运行和复现。

## 技术方案
- 数据：knowledge_docs 本地制度文档
- 检索：TF-IDF + cosine_similarity
- 交互：Tkinter 桌面界面
- 测试：eval_questions.csv 自动评测
- 性能：benchmark.csv 记录准确率、平均响应时间和吞吐量

## 当前测试
- 准确率：{result.correct.mean():.2%}
- 平均响应时间：{result.latency_ms.mean():.3f} ms
- 吞吐量：{throughput:.2f} queries/s

## 运行
python app.py

## 可复现性
素材、评测集和代码均随项目提供，不依赖外部在线服务。
""",encoding="utf-8")
Path("demo_script.md").write_text(f"""# 项目答题展示脚本

1. 说明场景：学生查询校园制度时，传统人工检索耗时且容易遗漏
2. 展示数据：knowledge_docs 中包含请假、机房、奖学金制度
3. 展示流程：输入问题 → TF-IDF 向量化 → 余弦相似度检索 → 返回来源和制度内容
4. 展示界面：运行 app.py，现场输入三类问题
5. 展示测试：当前准确率 {result.correct.mean():.2%}，平均响应时间 {result.latency_ms.mean():.3f} ms
6. 总结可复现性：代码、数据、评测问题和性能结果均随项目交付
""",encoding="utf-8")
result.to_csv("evaluation_results.csv",index=False)
print(result)
'''
    sol = """TfidfVectorizer()
score.argsort()[::-1][:k]
len(result)/(result.latency_ms.sum()/1000)"""
    write_nb(qid, "智慧校园 AI 原型：需求、检索、界面、性能与交付",
             "完成一个可复现的智慧校园制度问答原型：本地知识检索、自动评测、响应时间/吞吐量统计、Tkinter 界面和 README 交付文档。",
             [code_cell(starter)])
    write_answer(qid, "智慧校园 AI 原型：需求、检索、界面、性能与交付", sol)


def _draw_synthetic_face(path, gender, age, seed):
    rng=np.random.default_rng(seed)
    bg=(238,228,232) if gender=="female" else (226,234,242)
    im=Image.new("RGB",(96,96),bg)
    d=ImageDraw.Draw(im)
    dx=int(rng.integers(-3,4)); dy=int(rng.integers(-2,3))
    hair=(45+int(rng.integers(0,25)),35+int(rng.integers(0,20)),30+int(rng.integers(0,18)))
    skin=(220+int(rng.integers(0,20)),170+int(rng.integers(0,25)),145+int(rng.integers(0,25)))
    if gender=="female":
        d.ellipse((14+dx,7+dy,82+dx,88+dy),fill=hair)
    else:
        d.ellipse((20+dx,8+dy,76+dx,70+dy),fill=hair)
    d.ellipse((22+dx,16+dy,74+dx,80+dy),fill=skin)
    if gender=="female":
        d.rectangle((15+dx,30+dy,24+dx,83+dy),fill=hair)
        d.rectangle((72+dx,30+dy,81+dx,83+dy),fill=hair)
    else:
        d.rectangle((22+dx,16+dy,74+dx,27+dy),fill=hair)
    eye_y=43+dy
    for ex in (36+dx,60+dx):
        d.ellipse((ex-3,eye_y-2,ex+3,eye_y+2),fill=(25,25,25))
    d.line((48+dx,48+dy,46+dx,58+dy,50+dx,58+dy),fill=(120,80,70),width=1)
    d.arc((37+dx,53+dy,59+dx,70+dy),0,180,fill=(130,55,65),width=2)
    if age=="adult":
        d.line((34+dx,34+dy,62+dx,34+dy),fill=(165,120,105),width=1)
    elif age=="senior":
        for off in (0,4,8):
            d.line((33+dx,31+dy+off,63+dx,31+dy+off),fill=(155,115,100),width=1)
        d.line((29+dx,51+dy,35+dx,55+dy),fill=(160,115,100),width=1)
        d.line((61+dx,55+dy,67+dx,51+dy),fill=(160,115,100),width=1)
    d.rectangle((31+dx,79+dy,65+dx,95),fill=(110,125,150) if age=="young" else ((105,120,120) if age=="adult" else (90,95,100)))
    im.save(path)


def gen_b6(qid):
    p=qdir(qid)
    root=p/"portrait_images"
    for gender in ("female","male"):
        d=root/gender
        d.mkdir(parents=True,exist_ok=True)
        for i in range(48):
            age=("young","adult","senior")[i%3]
            _draw_synthetic_face(d/f"{gender}_{i:03d}.png",gender,age,SEED+2600+i+(0 if gender=="female" else 100))
    _draw_synthetic_face(p/"predict_image.png","female","adult",SEED+2799)

    starter = """import cv2,joblib
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score

ROOT=Path("portrait_images")
files=sorted(ROOT.glob("*/*.png"))
X=[]; y=[]
for fp in files:
    img=cv2.imread(str(fp),cv2.IMREAD_GRAYSCALE)
    # TODO 1-1：统一缩放到 32×32
    small=_____________
    # TODO 1-2：转为 0~1 的一维特征
    feat=_____________
    X.append(feat); y.append(fp.parent.name)
X=np.asarray(X,dtype=np.float32); y=np.asarray(y)
indices=np.arange(len(y))

# TODO 2-1：使用 train_test_split(indices,test_size=0.25,random_state=42,stratify=y) 按 3:1 分层划分
train_idx,test_idx=_____________

model=Pipeline([
    ("scaler",StandardScaler()),
    ("svc",SVC(kernel="rbf",C=3.0,gamma="scale",probability=True,random_state=42))
])
# TODO 3-1：训练 SVC 概率分类模型
_____________

test_pred=model.predict(X[test_idx])
test_prob=model.predict_proba(X[test_idx])
test_conf=test_prob.max(axis=1)
acc=accuracy_score(y[test_idx],test_pred)

result=pd.DataFrame({
    "sample":[files[i].name for i in test_idx],
    "true":y[test_idx],
    "pred":test_pred,
    "confidence":test_conf,
})
result.to_csv("portrait_predictions.csv",index=False)
joblib.dump(model,"best_gender_svc.pkl")
print("test accuracy =",acc)

preview_bgr=cv2.imread("predict_image.png")
preview_gray=cv2.cvtColor(preview_bgr,cv2.COLOR_BGR2GRAY)
# TODO 4-1：将灰度待测图缩放到 32×32，转换 float32，展平为单行并除以 255
preview_feat=_____________
# TODO 4-2：预测类别
preview_label=_____________
# TODO 4-3：取得预测类别的最大概率
preview_prob=_____________
print("prediction =",preview_label,"probability =",preview_prob)

# TODO 5-1：创建 figsize=(5,5) 的 Matplotlib 单子图画布
fig,ax=_____________
ax.imshow(cv2.cvtColor(preview_bgr,cv2.COLOR_BGR2RGB))
# TODO 5-2：标题写出预测类别和概率
_____________
ax.axis("off")
plt.tight_layout()
# TODO 5-3：以 150 dpi 保存 gender_prediction.png（bbox_inches=tight）
_____________
plt.show()
"""
    sol = """cv2.resize(img,(32,32))
small.astype(np.float32).reshape(-1)/255.0
train_test_split(indices,test_size=0.25,random_state=42,stratify=y)
model.fit(X[train_idx],y[train_idx])
cv2.resize(preview_gray,(32,32)).astype(np.float32).reshape(1,-1)/255.0
model.predict(preview_feat)[0]
float(model.predict_proba(preview_feat).max())
plt.subplots(figsize=(5,5))
ax.set_title(f"Prediction: {preview_label}\\nProbability: {preview_prob:.2%}")
plt.savefig("gender_prediction.png",dpi=150,bbox_inches="tight")"""
    write_nb(qid,"合成人像二分类、预测概率与 Matplotlib 标注",
             "使用本地生成的合成人像训练 SVC 概率分类器，完成图像读取、缩放、展平、标准化、分类评估，并把待测女性合成人像及预测类别/概率绘制到结果图。合成标签仅用于练习模型流程。",
             [code_cell(starter)])
    write_answer(qid,"合成人像二分类、预测概率与 Matplotlib 标注",sol)


def gen_c6(qid):
    p=qdir(qid)
    root=p/"face_attributes"
    for gender in ("female","male"):
        for age in ("young","adult","senior"):
            d=root/f"{gender}_{age}"
            d.mkdir(parents=True,exist_ok=True)
            for i in range(24):
                _draw_synthetic_face(d/f"{gender}_{age}_{i:03d}.png",gender,age,SEED+3600+i+(0 if gender=="female" else 500)+("young","adult","senior").index(age)*100)
    _draw_synthetic_face(p/"woman_preview.png","female","adult",SEED+3999)

    starter = """from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from PIL import Image
import torch
from torch import nn
from torch.utils.data import Dataset,DataLoader,random_split

GENDER={"female":0,"male":1}
AGE={"young":0,"adult":1,"senior":2}
GENDER_NAMES=["Female","Male"]
AGE_NAMES=["Young","Adult","Senior"]

class FaceAttributeDataset(Dataset):
    def __init__(self,root):
        self.files=sorted(Path(root).glob("*/*.png"))
    def __len__(self):
        return len(self.files)
    def __getitem__(self,index):
        fp=self.files[index]
        gender_name,age_name=fp.parent.name.split("_",1)
        # TODO 1-1：将 gender 字符串映射为类别编号
        gender=_____________
        # TODO 1-2：将 age 字符串映射为类别编号
        age=_____________
        arr=np.asarray(Image.open(fp).convert("L").resize((48,48)),dtype=np.float32)/255.0
        x=torch.from_numpy(arr).unsqueeze(0)
        return x,torch.tensor(gender),torch.tensor(age),fp.name

dataset=FaceAttributeDataset("face_attributes")
n_train=int(len(dataset)*0.8)
n_val=len(dataset)-n_train
# TODO 2-1：用 random_split 按 8:2 划分 dataset，generator=torch.Generator().manual_seed(42)
train_set,val_set=_____________
# TODO 2-2：建立 batch_size=16 的训练 DataLoader
train_loader=_____________
val_loader=DataLoader(val_set,batch_size=32,shuffle=False)

class MultiTaskCNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.features=nn.Sequential(
            nn.Conv2d(1,12,3,padding=1),nn.ReLU(),nn.MaxPool2d(2),
            nn.Conv2d(12,24,3,padding=1),nn.ReLU(),nn.MaxPool2d(2),
            nn.AdaptiveAvgPool2d((4,4))
        )
        self.shared=nn.Sequential(nn.Flatten(),nn.Linear(24*4*4,48),nn.ReLU())
        self.gender_head=nn.Linear(48,2)
        self.age_head=nn.Linear(48,3)
    def forward(self,x):
        z=self.shared(self.features(x))
        # TODO 3-1：分别输出性别 logits 和年龄段 logits
        gender_logits=_____________
        age_logits=_____________
        return gender_logits,age_logits

torch.manual_seed(42)
model=MultiTaskCNN()
opt=torch.optim.Adam(model.parameters(),lr=0.003)
criterion=nn.CrossEntropyLoss()
history=[]
for epoch in range(10):
    model.train(); total_loss=0.0
    for x,g,a,_ in train_loader:
        opt.zero_grad()
        g_logits,a_logits=model(x)
        # TODO 3-2：两个分类损失相加作为总损失
        loss=_____________
        loss.backward(); opt.step()
        total_loss += loss.item()*len(x)
    history.append({"epoch":epoch+1,"loss":total_loss/len(train_set)})
pd.DataFrame(history).to_csv("multitask_history.csv",index=False)

rows=[]
model.eval()
with torch.no_grad():
    for x,g,a,names in val_loader:
        g_logits,a_logits=model(x)
        gp=torch.softmax(g_logits,dim=1); ap=torch.softmax(a_logits,dim=1)
        for i,name in enumerate(names):
            rows.append({
                "sample":name,
                "gender_true":GENDER_NAMES[int(g[i])],
                "gender_pred":GENDER_NAMES[int(gp[i].argmax())],
                "gender_confidence":float(gp[i].max()),
                "age_true":AGE_NAMES[int(a[i])],
                "age_pred":AGE_NAMES[int(ap[i].argmax())],
                "age_confidence":float(ap[i].max()),
            })
pd.DataFrame(rows).to_csv("multitask_predictions.csv",index=False)
torch.save(model.state_dict(),"face_multitask.pt")

preview_img=Image.open("woman_preview.png").convert("L").resize((48,48))
preview_arr=np.asarray(preview_img,dtype=np.float32)/255.0
preview_tensor=torch.from_numpy(preview_arr).unsqueeze(0).unsqueeze(0)
with torch.no_grad():
    g_logits,a_logits=model(preview_tensor)
    # TODO 4-1：Softmax 得到两个任务的概率
    gender_prob=_____________
    age_prob=_____________
# TODO 4-2：取得预测类别编号
gender_idx=_____________
age_idx=_____________
gender_conf=float(gender_prob.max())
age_conf=float(age_prob.max())

fig,ax=plt.subplots(figsize=(5,5))
ax.imshow(Image.open("woman_preview.png"))
# TODO 5-1：标题同时写出性别、年龄段及两项概率
_____________
ax.axis("off")
plt.tight_layout()
# TODO 5-2：以 150 dpi 保存 age_gender_prediction.png（bbox_inches=tight）
_____________
plt.show()
"""
    sol = """GENDER[gender_name]
AGE[age_name]
random_split(dataset,[n_train,n_val],generator=torch.Generator().manual_seed(42))
DataLoader(train_set,batch_size=16,shuffle=True)
self.gender_head(z)
self.age_head(z)
criterion(g_logits,g)+criterion(a_logits,a)
torch.softmax(g_logits,dim=1)
torch.softmax(a_logits,dim=1)
int(gender_prob.argmax(1))
int(age_prob.argmax(1))
ax.set_title(f"Gender: {GENDER_NAMES[gender_idx]} ({gender_conf:.2%})\\nAge: {AGE_NAMES[age_idx]} ({age_conf:.2%})")
plt.savefig("age_gender_prediction.png",dpi=150,bbox_inches="tight")"""
    write_nb(qid,"合成人像年龄段/性别多任务 CNN 与概率可视化",
             "使用本地生成的合成人像训练双输出 CNN，同时预测性别标签与年龄段标签；最后用 Matplotlib 显示女性合成人像，并在标题中写出两项预测值和概率。合成标签仅用于练习多任务分类流程。",
             [code_cell(starter)])
    write_answer(qid,"合成人像年龄段/性别多任务 CNN 与概率可视化",sol)


def gen_c7(qid):
    p = qdir(qid)
    scenes = p / "traffic_scenes"
    scenes.mkdir(exist_ok=True)
    for i in range(8):
        im = Image.new("RGB", (128, 128), (55, 60, 68))
        dr = ImageDraw.Draw(im)
        dr.polygon([(0, 128), (42, 64), (86, 64), (128, 128)], fill=(40, 42, 46))
        dr.line((18 + i % 3, 126, 48, 68), fill=(245, 245, 245), width=3)
        dr.line((110 - i % 3, 126, 80, 68), fill=(245, 245, 245), width=3)
        if i % 2 == 0:
            dr.ellipse((86, 20, 114, 48), fill=(220, 35, 35), outline=(255, 255, 255), width=2)
        else:
            dr.rectangle((14, 20, 42, 48), fill=(35, 90, 220), outline=(255, 255, 255), width=2)
        im.save(scenes / f"road_{i:02d}.png")

    det_rows = [
        {"class": "traffic_sign", "score": 0.96, "iou": 0.82},
        {"class": "traffic_sign", "score": 0.91, "iou": 0.74},
        {"class": "traffic_sign", "score": 0.83, "iou": 0.35},
        {"class": "traffic_sign", "score": 0.78, "iou": 0.66},
        {"class": "traffic_sign", "score": 0.62, "iou": 0.58},
        {"class": "traffic_sign", "score": 0.41, "iou": 0.22},
        {"class": "pedestrian", "score": 0.94, "iou": 0.79},
        {"class": "pedestrian", "score": 0.87, "iou": 0.61},
        {"class": "pedestrian", "score": 0.75, "iou": 0.31},
        {"class": "pedestrian", "score": 0.69, "iou": 0.55},
        {"class": "pedestrian", "score": 0.52, "iou": 0.63},
        {"class": "pedestrian", "score": 0.38, "iou": 0.18},
    ]
    pd.DataFrame(det_rows).to_csv(p / "detection_eval.csv", index=False)

    starter = """import json, time
from pathlib import Path
import cv2
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import torch
from torch import nn

scenes = sorted(Path("traffic_scenes").glob("*.png"))
lane_counts = []
vis_sample = None
t0 = time.perf_counter()
for fp in scenes:
    img = cv2.imread(str(fp))
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 50, 150)
    mask = np.zeros_like(edges)
    mask[64:, :] = 255
    roi = cv2.bitwise_and(edges, mask)
    # TODO 1-1：使用 cv2.HoughLinesP(roi, 1, np.pi/180, threshold=20, minLineLength=20, maxLineGap=15) 检测车道线段
    lines = _____________
    n_lines = 0 if lines is None else len(lines)
    lane_counts.append({"file": fp.name, "lane_segments": n_lines})
    if vis_sample is None:
        vis_sample = img.copy()
        if lines is not None:
            for l in lines[:, 0]:
                cv2.line(vis_sample, (int(l[0]), int(l[1])), (int(l[2]), int(l[3])), (0, 255, 0), 2)
fps = len(scenes) / max(time.perf_counter() - t0, 1e-6)
cv2.imwrite("lane_preview.png", vis_sample)

det_df = pd.read_csv("detection_eval.csv")

def compute_ap50(sub_df, total_gt=4):
    # TODO 2-1：按 score 降序排列检测结果
    ordered = _____________
    tp = (ordered["iou"].to_numpy() >= 0.5).astype(float)
    fp = 1.0 - tp
    cum_tp = np.cumsum(tp)
    cum_fp = np.cumsum(fp)
    rec = cum_tp / max(total_gt, 1)
    prec = cum_tp / np.maximum(cum_tp + cum_fp, 1e-9)
    # TODO 2-2：按 Precision-Recall 单调包络计算 AP50 曲线下面积
    mrec = np.concatenate(([0.0], rec, [1.0]))
    mpre = np.concatenate(([0.0], prec, [0.0]))
    for i in range(len(mpre) - 2, -1, -1):
        mpre[i] = max(mpre[i], mpre[i + 1])
    return _____________

ap_by_class = {cls: compute_ap50(grp) for cls, grp in det_df.groupby("class")}
map50 = float(np.mean(list(ap_by_class.values())))
pd.DataFrame([{"class": k, "AP50": v} for k, v in ap_by_class.items()]).to_csv("ap_by_class.csv", index=False)
open("map_report.json", "w", encoding="utf-8").write(json.dumps({"mAP50": map50, "ap_by_class": ap_by_class, "fps": float(fps)}, indent=2))

# 轻量 DDPM 扩散模型：在 16×16 合成交通标志掩膜上练习前向加噪与去噪预测
torch.manual_seed(42)
base_pattern = torch.zeros(32, 16 * 16)
grid = torch.arange(16)
yy, xx = torch.meshgrid(grid, grid, indexing="ij")
circle = (((yy - 7.5) ** 2 + (xx - 7.5) ** 2) <= 22.0).float().reshape(-1)
base_pattern[:] = circle * 2.0 - 1.0

T = 10
betas = torch.linspace(0.02, 0.2, T)
alphas = 1.0 - betas
alpha_bar = torch.cumprod(alphas, dim=0)

class Denoiser(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(257, 128), nn.ReLU(), nn.Linear(128, 256))
    def forward(self, x_t, t_norm):
        return self.net(torch.cat([x_t, t_norm], dim=1))

model = Denoiser()
opt = torch.optim.Adam(model.parameters(), lr=5e-3)
loss_fn = nn.MSELoss()
history = []
for epoch in range(25):
    t_idx = torch.randint(0, T, (len(base_pattern),))
    eps = torch.randn_like(base_pattern)
    ab = alpha_bar[t_idx].unsqueeze(1)
    # TODO 3-1：按 DDPM 前向公式 sqrt(alpha_bar)*x0 + sqrt(1-alpha_bar)*eps 构造加噪样本 x_t
    x_t = _____________
    pred_eps = model(x_t, (t_idx.float() / T).unsqueeze(1))
    # TODO 3-2：计算预测噪声与真实噪声 eps 的均方误差损失
    loss = _____________
    opt.zero_grad(); loss.backward(); opt.step()
    history.append({"epoch": epoch + 1, "loss": float(loss.detach())})
pd.DataFrame(history).to_csv("diffusion_history.csv", index=False)

# TODO 4-1：从随机噪声出发执行一步或多步反向去噪采样，得到形状 (16, 16) 的生成结果
model.eval()
with torch.no_grad():
    x_cur = torch.randn(1, 256)
    for step in reversed(range(T)):
        t_in = torch.full((1, 1), step / T)
        eps_hat = model(x_cur, t_in)
        a_t = alphas[step]; ab_t = alpha_bar[step]
        x_cur = _____________
    denoised_img = x_cur.clamp(-1, 1).reshape(16, 16).numpy()

fig, ax = plt.subplots(1, 2, figsize=(6, 3))
ax[0].imshow(circle.reshape(16, 16), cmap="gray"); ax[0].set_title("Target"); ax[0].axis("off")
ax[1].imshow(denoised_img, cmap="gray"); ax[1].set_title("DDPM Sample"); ax[1].axis("off")
plt.tight_layout()
# TODO 5-1：保存扩散模型去噪对比图 diffusion_samples.png（dpi=150，bbox_inches=tight）
_____________
plt.show()
print({"mAP50": map50, "fps": round(fps, 1), "final_diffusion_loss": history[-1]["loss"]})
"""
    sol = """cv2.HoughLinesP(roi,1,np.pi/180,threshold=20,minLineLength=20,maxLineGap=15)
sub_df.sort_values("score",ascending=False)
float(np.sum((mrec[1:]-mrec[:-1])*mpre[1:]))
torch.sqrt(ab)*base_pattern+torch.sqrt(1.0-ab)*eps
loss_fn(pred_eps,eps)
(x_cur-(1.0-a_t)/torch.sqrt(1.0-ab_t)*eps_hat)/torch.sqrt(a_t)
plt.savefig("diffusion_samples.png",dpi=150,bbox_inches="tight")"""
    write_nb(qid, "车道线检测、PR 曲线 mAP 与轻量扩散去噪",
             "结合省赛模块 C 交通视觉应用、真实 Precision-Recall 曲线 mAP50 计算、推理 FPS 评测与 DDPM 扩散模型前向加噪/反向去噪核心流程。",
             [code_cell(starter)])
    write_answer(qid, "车道线检测、PR 曲线 mAP 与轻量扩散去噪", sol)


def gen_d6(qid):
    p = qdir(qid)
    ent_rows = [
        {"text": "陈明前往福州大学人工智能实验室交流", "gold": "陈明|福州|福州大学"},
        {"text": "林华在厦门大学参加深度学习论坛", "gold": "林华|厦门|厦门大学"},
        {"text": "张伟来自泉州并在华为技术中心工作", "gold": "张伟|泉州|华为"},
        {"text": "李娜计划到漳州调研智慧教育平台", "gold": "李娜|漳州"},
        {"text": "王强在宁德时代参与视觉质检研发", "gold": "王强|宁德|宁德时代"},
        {"text": "刘洋访问北京大学计算机学院", "gold": "刘洋|北京|北京大学"},
    ]
    pd.DataFrame(ent_rows).to_csv(p / "entity_samples.csv", index=False)

    seq_rows = [
        {"source": "学校上线智能实训平台支持在线练习与评分", "target": "上线智能实训平台"},
        {"source": "图书馆延长晚间开放时间并新增自助借还机", "target": "图书馆延长开放"},
        {"source": "医院部署辅助诊断模型提升影像筛查效率", "target": "医院部署辅助诊断"},
        {"source": "工厂引入视觉缺陷检测系统降低人工漏检率", "target": "工厂引入视觉质检"},
        {"source": "政务大厅推出智能问答助手加快业务办理", "target": "政务推出智能问答"},
        {"source": "交通部门优化信号配时缓解高峰路段拥堵", "target": "交通优化信号配时"},
    ]
    pd.DataFrame(seq_rows).to_csv(p / "seq2seq_pairs.csv", index=False)

    starter = """import json
import pandas as pd
import numpy as np
import jieba.posseg as pseg
import torch
from torch import nn

ent_df = pd.read_csv("entity_samples.csv")
LEXICON = {
    "PER": ["陈明", "林华", "张伟", "李娜", "王强", "刘洋"],
    "LOC": ["福州", "厦门", "泉州", "漳州", "宁德", "北京"],
    "ORG": ["福州大学", "厦门大学", "华为", "宁德时代", "北京大学"],
}

def extract_ner(text):
    # 若环境安装了 spaCy，则优先使用 spacy.blank('zh') + entity_ruler；否则平滑回退到词典 + jieba.posseg
    found = set()
    try:
        import spacy
        nlp = spacy.blank("zh")
        ruler = nlp.add_pipe("entity_ruler")
        ruler.add_patterns([{"label": lab, "pattern": word} for lab, words in LEXICON.items() for word in words])
        for ent in nlp(text).ents:
            found.add(ent.text)
    except Exception:
        for words in LEXICON.values():
            for w in words:
                if w in text:
                    found.add(w)
    # TODO 1-1：补充 jieba.posseg.cut(text) 识别的 nr/ns/nt 实体并合并到 found
    for w in _____________:
        if w.flag in {"nr", "ns", "nt"} and len(w.word) >= 2:
            found.add(w.word)
    return sorted(found)

tp = fp = fn = 0
pred_list = []
for _, row in ent_df.iterrows():
    pred_set = set(extract_ner(str(row.text)))
    gold_set = set(str(row.gold).split("|"))
    tp += len(pred_set & gold_set)
    fp += len(pred_set - gold_set)
    fn += len(gold_set - pred_set)
    pred_list.append("|".join(sorted(pred_set)))
ent_df["pred"] = pred_list
# TODO 1-2：根据 tp、fp、fn 计算实体级 F1 分数（防止除零）
prec = tp / max(tp + fp, 1)
rec = tp / max(tp + fn, 1)
ner_f1 = _____________
ent_df.to_csv("ner_eval.csv", index=False)

pairs = pd.read_csv("seq2seq_pairs.csv")
PAD, BOS, EOS = 0, 1, 2
chars = sorted(set("".join(pairs.source.tolist() + pairs.target.tolist())))
stoi = {c: i + 3 for i, c in enumerate(chars)}
itos = {i: c for c, i in stoi.items()}
max_src = max(len(x) for x in pairs.source) + 1
max_tgt = max(len(x) for x in pairs.target) + 2

def encode(text, max_len, add_bos=False):
    ids = ([BOS] if add_bos else []) + [stoi[c] for c in text] + [EOS]
    return ids + [PAD] * (max_len - len(ids))

# TODO 2-1：将 pairs.source 与 pairs.target 分别编码为 LongTensor（target 需加 BOS）
src = _____________
tgt = _____________

class Seq2SeqGRU(nn.Module):
    def __init__(self, vocab_size, dim=32):
        super().__init__()
        self.emb = nn.Embedding(vocab_size, dim, padding_idx=PAD)
        # TODO 3-1：定义 encoder 与 decoder 两层单向 nn.GRU(dim, dim, batch_first=True)
        self.enc = _____________
        self.dec = _____________
        self.fc = nn.Linear(dim, vocab_size)
    def forward(self, src_ids, tgt_in):
        _, hidden = self.enc(self.emb(src_ids))
        out, _ = self.dec(self.emb(tgt_in), hidden)
        return self.fc(out)

torch.manual_seed(42)
model = Seq2SeqGRU(len(stoi) + 3, dim=32)
# TODO 4-1：定义忽略 PAD 的交叉熵损失与 lr=0.02 的 Adam 优化器
criterion = _____________
optimizer = _____________
for epoch in range(180):
    optimizer.zero_grad()
    logits = model(src, tgt[:, :-1])
    loss = criterion(logits.reshape(-1, logits.size(-1)), tgt[:, 1:].reshape(-1))
    loss.backward(); optimizer.step()

def lcs(a, b):
    m, n = len(a), len(b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m):
        for j in range(n):
            dp[i + 1][j + 1] = dp[i][j] + 1 if a[i] == b[j] else max(dp[i][j + 1], dp[i + 1][j])
    return dp[m][n]

def rouge_l(pred, ref):
    c = lcs(pred, ref)
    p_v = c / max(len(pred), 1); r_v = c / max(len(ref), 1)
    return 0.0 if p_v + r_v == 0 else 2 * p_v * r_v / (p_v + r_v)

def decode_one(src_one):
    model.eval()
    with torch.no_grad():
        _, hidden = model.enc(model.emb(src_one))
        cur = torch.tensor([[BOS]], dtype=torch.long)
        out_chars = []
        for _ in range(max_tgt - 1):
            step_out, hidden = model.dec(model.emb(cur), hidden)
            nxt = int(model.fc(step_out)[0, -1].argmax())
            if nxt == EOS:
                break
            if nxt in itos:
                out_chars.append(itos[nxt])
            cur = torch.tensor([[nxt]], dtype=torch.long)
    return "".join(out_chars)

rows = []
for i, row in pairs.iterrows():
    pred_text = decode_one(src[i:i+1])
    rows.append({"source": row.source, "reference": row.target, "prediction": pred_text, "rouge_l": rouge_l(pred_text, row.target)})
res_df = pd.DataFrame(rows)
# TODO 5-1：保存 seq2seq_results.csv（不写索引）及 nlp_metrics.json（含 ner_f1 与 avg_rouge_l）
_____________
print({"ner_f1": round(ner_f1, 4), "avg_rouge_l": round(float(res_df.rouge_l.mean()), 4)})
"""
    sol = """pseg.cut(text)
0.0 if prec+rec==0 else 2*prec*rec/(prec+rec)
torch.tensor([encode(s,max_src,False) for s in pairs.source],dtype=torch.long)
torch.tensor([encode(t,max_tgt,True) for t in pairs.target],dtype=torch.long)
nn.GRU(dim,dim,batch_first=True)
nn.GRU(dim,dim,batch_first=True)
nn.CrossEntropyLoss(ignore_index=PAD)
torch.optim.Adam(model.parameters(),lr=0.02)
(res_df.to_csv("seq2seq_results.csv",index=False),open("nlp_metrics.json","w",encoding="utf-8").write(json.dumps({"ner_f1":float(ner_f1),"avg_rouge_l":float(res_df.rouge_l.mean())},ensure_ascii=False,indent=2)))"""
    write_nb(qid, "spaCy/规则混合实体识别与 GRU Seq2Seq 摘要生成",
             "掌握 spaCy 兼容实体规则管线、实体级 F1 评估，并基于 PyTorch GRU 实现 Encoder-Decoder Seq2Seq 中文摘要生成与 ROUGE-L 评测。",
             [code_cell(starter)])
    write_answer(qid, "spaCy/规则混合实体识别与 GRU Seq2Seq 摘要生成", sol)


def gen_e6(qid):
    p = qdir(qid)
    tasks = [
        {"task_id": "T1", "query": "请假3天需要谁审批？", "expected_tool": "query_policy", "expected_keyword": "系部审批"},
        {"task_id": "T2", "query": "帮我计算购买 5 台单价 1200 元设备的总预算", "expected_tool": "calc_budget", "expected_keyword": "6000"},
        {"task_id": "T3", "query": "查询明天上午实验楼 304 的实训排课", "expected_tool": "check_schedule", "expected_keyword": "图像处理"},
        {"task_id": "T4", "query": "机房能不能带饮料进去？", "expected_tool": "query_policy", "expected_keyword": "不得携带饮料"},
        {"task_id": "T5", "query": "计算 8 套 单价 350 元传感器的总预算", "expected_tool": "calc_budget", "expected_keyword": "2800"},
        {"task_id": "T6", "query": "查看明天下午实验楼 306 的实训安排", "expected_tool": "check_schedule", "expected_keyword": "深度学习"},
    ]
    pd.DataFrame(tasks).to_csv(p / "agent_tasks.csv", index=False)

    starter = '''import json, os, re, time, requests
from pathlib import Path
import pandas as pd

POLICIES = {
    "请假": "一天以内由班主任审批，超过一天需要系部审批。",
    "机房": "进入机房不得携带饮料，须使用本人实训账号。",
}
SCHEDULES = {
    "304": "明天上午 9:40-12:10 匠心楼304：模块A图像处理与模块B机器学习实训",
    "306": "明天下午 14:10-16:40 匠心楼306：模块C深度学习与模块D自然语言处理实训",
}

def query_policy(topic: str) -> str:
    for k, v in POLICIES.items():
        if k in topic:
            return v
    return "未查询到对应制度"

def calc_budget(qty: int, unit_price: float) -> str:
    return json.dumps({"qty": int(qty), "unit_price": float(unit_price), "total": round(int(qty) * float(unit_price), 2)}, ensure_ascii=False)

def check_schedule(room: str) -> str:
    for k, v in SCHEDULES.items():
        if k in str(room):
            return v
    return "暂无排课记录"

# TODO 1-1：按 OpenAI Function Calling 规范声明 query_policy、calc_budget、check_schedule 三个工具 Schema
TOOLS = _____________

TOOL_MAP = {"query_policy": query_policy, "calc_budget": calc_budget, "check_schedule": check_schedule}

def dispatch_tool(name: str, args: dict) -> str:
    if name not in TOOL_MAP:
        raise ValueError(f"未知工具：{name}")
    # TODO 2-1：安全调用 TOOL_MAP[name](**args) 并返回字符串结果
    return _____________

BASE = os.getenv("OPENAI_BASE_URL", "")
KEY = os.getenv("OPENAI_API_KEY", "")
MODEL = os.getenv("OPENAI_MODEL", "")

def offline_plan(query: str):
    if any(k in query for k in ("预算", "总价", "计算", "单价")):
        nums = [float(x) for x in re.findall(r"\\d+(?:\\.\\d+)?", query)]
        return "calc_budget", {"qty": int(nums[0]) if len(nums) >= 1 else 1, "unit_price": nums[1] if len(nums) >= 2 else 0.0}
    if any(k in query for k in ("排课", "安排", "实验楼", "304", "306")):
        m = re.search(r"(304|306)", query)
        return "check_schedule", {"room": m.group(1) if m else "304"}
    return "query_policy", {"topic": query}

def run_agent(query: str):
    if BASE and KEY and MODEL:
        try:
            # TODO 3-1：发送包含 tools=TOOLS 的 /v1/chat/completions 请求（timeout=60）
            resp = _____________
            resp.raise_for_status()
            msg = resp.json()["choices"][0]["message"]
            if msg.get("tool_calls"):
                tc = msg["tool_calls"][0]
                t_name = tc["function"]["name"]
                t_args = json.loads(tc["function"].get("arguments") or "{}")
                obs = dispatch_tool(t_name, t_args)
                return t_name, obs
        except Exception:
            pass
    t_name, t_args = offline_plan(query)
    obs = dispatch_tool(t_name, t_args)
    return t_name, obs

tasks_df = pd.read_csv("agent_tasks.csv")
rows = []
for _, r in tasks_df.iterrows():
    t0 = time.perf_counter()
    tool_used, output = run_agent(str(r.query))
    dt_ms = (time.perf_counter() - t0) * 1000
    rows.append({
        "task_id": r.task_id,
        "query": r.query,
        "tool_used": tool_used,
        "tool_ok": int(tool_used == r.expected_tool),
        "answer_ok": int(str(r.expected_keyword) in str(output)),
        "latency_ms": dt_ms,
        "output": output,
    })
eval_df = pd.DataFrame(rows)
# TODO 4-1：计算工具选择准确率 tool_acc、任务回答准确率 task_acc 及吞吐量 throughput_qps
tool_acc = _____________
task_acc = _____________
throughput_qps = _____________

WEB_APP = """from http.server import HTTPServer, BaseHTTPRequestHandler
import json
from urllib.parse import parse_qs, urlparse

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        q = (parse_qs(urlparse(self.path).query).get("q") or [""])[0]
        body = json.dumps({"query": q, "status": "ok"}, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 8080), Handler).serve_forever()
"""
ARCH_DOC = f"""# 智慧校园智能体原型架构方案

## 1. 需求分析
- 业务痛点：师生需在制度查询、采购预算核算和实训室排课间反复切换。
- 验收目标：工具路由准确率 >= 90%，单次响应 < 50ms（离线规则）或 < 3s（在线大模型）。

## 2. 技术选型对比
| 方案 | 优点 | 风险与兜底 |
|---|---|---|
| OpenAI Function Calling + 本地工具 | 语义泛化强、结构化可靠 | 断网时自动切换 offline_plan 兜底 |
| 纯关键词规则 | 毫秒级响应、零外部依赖 | 复杂问法泛化较弱 |

## 3. 评测摘要
- 工具准确率：{tool_acc:.2%}
- 任务完成率：{task_acc:.2%}
- 吞吐量：{throughput_qps:.1f} queries/s
"""
TEST_DOC = f"""# 智能体原型测试报告

- 评测样本数：{len(eval_df)}
- 工具调用准确率：{tool_acc:.2%}
- 任务回答准确率：{task_acc:.2%}
- 平均响应延迟：{eval_df.latency_ms.mean():.3f} ms
- 吞吐量：{throughput_qps:.1f} queries/s
"""

# TODO 5-1：保存 agent_eval.csv、agent_benchmark.json、web_app.py、architecture.md 与 test_report.md
_____________
print({"tool_acc": tool_acc, "task_acc": task_acc, "throughput_qps": round(throughput_qps, 1)})
'''
    sol = """[{"type":"function","function":{"name":"query_policy","description":"查询校园制度","parameters":{"type":"object","properties":{"topic":{"type":"string"}},"required":["topic"]}}},{"type":"function","function":{"name":"calc_budget","description":"计算采购总预算","parameters":{"type":"object","properties":{"qty":{"type":"integer"},"unit_price":{"type":"number"}},"required":["qty","unit_price"]}}},{"type":"function","function":{"name":"check_schedule","description":"查询实训室排课","parameters":{"type":"object","properties":{"room":{"type":"string"}},"required":["room"]}}}]
str(TOOL_MAP[name](**args))
requests.post(BASE.rstrip("/")+"/v1/chat/completions",headers={"Authorization":f"Bearer {KEY}","Content-Type":"application/json"},json={"model":MODEL,"messages":[{"role":"user","content":query}],"tools":TOOLS},timeout=60)
float(eval_df.tool_ok.mean())
float(eval_df.answer_ok.mean())
len(eval_df)/max(eval_df.latency_ms.sum()/1000.0,1e-6)
(eval_df.to_csv("agent_eval.csv",index=False),Path("agent_benchmark.json").write_text(json.dumps({"tool_acc":tool_acc,"task_acc":task_acc,"avg_latency_ms":float(eval_df.latency_ms.mean()),"throughput_qps":throughput_qps},ensure_ascii=False,indent=2),encoding="utf-8"),Path("web_app.py").write_text(WEB_APP,encoding="utf-8"),Path("architecture.md").write_text(ARCH_DOC,encoding="utf-8"),Path("test_report.md").write_text(TEST_DOC,encoding="utf-8"))"""
    write_nb(qid, "大模型智能体（Agent）工具调用、评测与 Web 原型交付",
             "对标省赛模块 E（30 分核心模块）：实现标准 Function Calling 工具注册表与离线可复现 Agent 规划器，完成工具路由准确率、任务完成率、延迟与吞吐量评测，并交付轻量 Web 原型、架构设计方案与测试报告。",
             [code_cell(starter)])
    write_answer(qid, "大模型智能体（Agent）工具调用、评测与 Web 原型交付", sol)


def generate_expanded_questions():
    gen_a4("6.1.4"); gen_a5("6.1.5")
    gen_b4("6.2.4"); gen_b5("6.2.5"); gen_b6("6.2.6")
    gen_c4("6.3.4"); gen_c5("6.3.5"); gen_c6("6.3.6"); gen_c7("6.3.7")
    gen_d4("6.4.4"); gen_d5("6.4.5"); gen_d6("6.4.6")
    gen_e4("6.5.4"); gen_e5("6.5.5"); gen_e6("6.5.6")


if __name__ == "__main__":
    generate_expanded_questions()
