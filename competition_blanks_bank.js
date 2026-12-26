// 省赛 A-E 五模块高频代码填空、函数速练与速查扩充（含 PyTorch <-> TensorFlow 对照）
(function(root){
  const COMPETITION_BLANKS={
    '5.1.1':[
      {p:'将 RGBA 图像转换为 RGB',a:"img.convert('RGB')",f:'PIL.convert'},
      {p:'PIL 图像水平翻转',a:'img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)',alt:['img.transpose(Image.FLIP_LEFT_RIGHT)'],f:'PIL.transpose'},
      {p:'按比例随机抽样 20% 列表元素',a:'random.sample(images, k)',f:'random.sample'}
    ],
    '5.1.2':[
      {p:'将 RGB 图像展平为每行 3 通道的像素特征矩阵',a:'np.array(img).reshape(-1, 3)',f:'reshape'},
      {p:'创建 2 簇、随机种子 0 的 KMeans 聚类器',a:'KMeans(n_clusters=2, random_state=0)',f:'KMeans'},
      {p:'用聚类中心颜色还原 uint8 分割图',a:'kmeans.cluster_centers_[labels_2d].astype(np.uint8)',f:'astype'}
    ],
    '5.1.3':[
      {p:'从字节数组解码 OpenCV 灰度图（兼容中文路径）',a:'cv2.imdecode(_img_buf, cv2.IMREAD_GRAYSCALE)',f:'cv2.imdecode'},
      {p:'对特征图做 2×2 最大池化下采样',a:'F.max_pool2d(out, 2)',f:'F.max_pool2d'},
      {p:'计算 log_softmax 输出的负对数似然损失',a:'F.nll_loss(output, target)',f:'F.nll_loss'},
      {p:'取每行概率最大的类别下标',a:'output.argmax(dim=1)',f:'argmax'}
    ],
    '5.1.4':[
      {p:'jieba 精确模式分词',a:'jieba.cut(line, cut_all=False)',f:'jieba.cut'},
      {p:'训练 100 维、窗口 5 的 Word2Vec 模型',a:'Word2Vec(sentences=sentences, vector_size=100, window=5, min_count=1, workers=4)',f:'Word2Vec'},
      {p:'查询与“经典”最相似的 5 个词',a:'model.wv.most_similar("经典", topn=5)',f:'most_similar'}
    ],
    '5.1.5':[
      {p:'将 JSON 文本解析为 Python 对象',a:'json.loads(text)',f:'json.loads'},
      {p:'导出 DataFrame 到 Excel（不保存索引）',a:'df.to_excel("图书出版数据.xlsx", index=False)',f:'to_excel'},
      {p:'从 OpenAI chat/completions 响应中提取生成文本',a:'result["choices"][0]["message"]["content"]',f:'openai_response'}
    ],
    '6.1.1':[
      {p:'将图像缩放到宽 320、高 240',a:'cv2.resize(img, (320, 240))',f:'cv2.resize'},
      {p:'BGR 图像转灰度图',a:'cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)',f:'cv2.cvtColor'},
      {p:'BGR 图像转 HSV 颜色空间',a:'cv2.cvtColor(resized, cv2.COLOR_BGR2HSV)',f:'cv2.cvtColor'},
      {p:'上下 20 左右 30 白色常量边界填充',a:'cv2.copyMakeBorder(resized, 20, 20, 30, 30, cv2.BORDER_CONSTANT, value=(255, 255, 255))',f:'cv2.copyMakeBorder'},
      {p:'5×5 均值滤波',a:'cv2.blur(gray, (5, 5))',f:'cv2.blur'},
      {p:'5×5 高斯滤波（sigmaX=0）',a:'cv2.GaussianBlur(gray, (5, 5), 0)',f:'cv2.GaussianBlur'},
      {p:'核大小 5 的中值滤波',a:'cv2.medianBlur(gray, 5)',f:'cv2.medianBlur'}
    ],
    '6.1.2':[
      {p:'Otsu 自动阈值二值化并取二值结果图',a:'cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]',f:'cv2.threshold'},
      {p:'Canny(50, 150) 边缘检测',a:'cv2.Canny(blur, 50, 150)',f:'cv2.Canny'},
      {p:'使用 kernel 做 2 次形态学闭运算',a:'cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel, iterations=2)',f:'cv2.morphologyEx'},
      {p:'提取外轮廓',a:'cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)',f:'cv2.findContours'}
    ],
    '6.1.3':[
      {p:'使用 CLAHE 对象增强灰度图对比度',a:'clahe.apply(gray)',f:'CLAHE.apply'},
      {p:'二值化提取灰度大于 180 的亮缺陷',a:'cv2.threshold(enhanced, 180, 255, cv2.THRESH_BINARY)[1]',f:'cv2.threshold'},
      {p:'反二值化提取灰度小于 70 的暗缺陷',a:'cv2.threshold(enhanced, 70, 255, cv2.THRESH_BINARY_INV)[1]',f:'cv2.threshold'},
      {p:'8 邻域连通域统计',a:'cv2.connectedComponentsWithStats(mask, 8)',f:'connectedComponentsWithStats'}
    ],
    '6.1.4':[
      {p:'HSV 区间阈值提取低色相红色掩膜',a:'cv2.inRange(hsv, np.array([0, 100, 80]), np.array([10, 255, 255]))',f:'cv2.inRange'},
      {p:'合并两张二值掩膜（按位或）',a:'cv2.bitwise_or(low_red, high_red)',f:'cv2.bitwise_or'},
      {p:'计算轮廓面积',a:'cv2.contourArea(c)',f:'cv2.contourArea'}
    ],
    '6.1.5':[
      {p:'使用归一化相关系数法进行模板匹配',a:'cv2.matchTemplate(gray, template, cv2.TM_CCOEFF_NORMED)',f:'cv2.matchTemplate'},
      {p:'提取匹配结果极值与坐标位置',a:'cv2.minMaxLoc(result)',f:'cv2.minMaxLoc'}
    ],
    '6.2.1':[
      {p:'数值缺失值中位数填充器',a:'SimpleImputer(strategy="median")',f:'SimpleImputer'},
      {p:'类别独热编码（忽略未知类别）',a:'OneHotEncoder(handle_unknown="ignore")',f:'OneHotEncoder'},
      {p:'计算聚类轮廓系数',a:'silhouette_score(X, labels)',f:'silhouette_score'}
    ],
    '6.2.2':[
      {p:'按标签分层 8:2 划分训练测试集',a:'train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)',f:'train_test_split'},
      {p:'计算 F1 分数（零除时返回 0）',a:'f1_score(y_test, pred, zero_division=0)',f:'f1_score'},
      {p:'创建 4 折交叉验证网格搜索（按 f1 评价）',a:'GridSearchCV(pipe, grid, scoring="f1", cv=4, n_jobs=-1)',f:'GridSearchCV'}
    ],
    '6.2.3':[
      {p:'计算均方根误差 RMSE',a:'mean_squared_error(y_test, pred) ** 0.5',f:'mean_squared_error'},
      {p:'计算回归决定系数 R²',a:'r2_score(y_test, pred)',f:'r2_score'}
    ],
    '6.2.4':[
      {p:'创建 K=7 的 KNN 分类器',a:'KNeighborsClassifier(n_neighbors=7)',f:'KNeighborsClassifier'},
      {p:'串联标准化与分类模型的 Pipeline',a:'Pipeline([("scaler", StandardScaler()), ("model", model)])',f:'Pipeline'},
      {p:'计算召回率 Recall',a:'recall_score(y_test, pred)',f:'recall_score'}
    ],
    '6.2.5':[
      {p:'创建 DBSCAN 密度聚类（eps=0.8, min_samples=6）',a:'DBSCAN(eps=0.8, min_samples=6)',f:'DBSCAN'},
      {p:'PCA 降维到 2 维',a:'PCA(n_components=2).fit_transform(X)',f:'PCA'},
      {p:'t-SNE 降维到 2 维（perplexity=30）',a:'TSNE(n_components=2, random_state=42, perplexity=30, init="pca", learning_rate="auto").fit_transform(X)',f:'TSNE'}
    ],
    '6.2.6':[
      {p:'输出测试样本最大预测类别概率',a:'float(model.predict_proba(preview_feat).max())',f:'predict_proba'},
      {p:'用 joblib 保存训练好的模型',a:'joblib.dump(model, "best_gender_svc.pkl")',f:'joblib.dump'}
    ],
    '6.3.1':[
      {p:'用 ImageFolder 读取分类图像目录',a:'ImageFolder("shape_images", transform=transform)',f:'ImageFolder'},
      {p:'固定随机种子划分训练/验证集',a:'random_split(dataset, [train_n, val_n], generator=torch.Generator().manual_seed(42))',f:'random_split'},
      {p:'定义多分类交叉熵损失',a:'nn.CrossEntropyLoss()',f:'CrossEntropyLoss'},
      {p:'创建学习率 1e-3 的 Adam 优化器',a:'torch.optim.Adam(model.parameters(), lr=1e-3)',f:'optim.Adam'}
    ],
    '6.3.2':[
      {p:'创建 24 通道二维批归一化层',a:'nn.BatchNorm2d(24)',f:'BatchNorm2d'},
      {p:'创建丢弃率 0.4 的 Dropout 层',a:'nn.Dropout(0.4)',f:'Dropout'},
      {p:'保存模型权重字典',a:'torch.save(best_state, "best_flower_cnn.pt")',f:'torch.save'}
    ],
    '6.3.3':[
      {p:'创建离线无预训练权重的 ResNet18',a:'models.resnet18(weights=None)',f:'resnet18'},
      {p:'替换 ResNet18 全连接层为 4 类输出',a:'nn.Linear(model.fc.in_features, 4)',f:'nn.Linear'},
      {p:'仅优化 requires_grad=True 的参数（lr=1e-4）',a:'torch.optim.Adam(filter(lambda p: p.requires_grad, model.parameters()), lr=1e-4)',f:'optim.Adam'},
      {p:'从磁盘加载模型权重到 CPU',a:'reloaded.load_state_dict(torch.load("best_resnet18.pt", map_location="cpu"))',f:'load_state_dict'}
    ],
    '6.3.4':[
      {p:'合并检测模型返回的损失字典',a:'sum(losses.values())',f:'detection_loss'},
      {p:'计算两个检测框交集面积',a:'max(0, ix2 - ix1) * max(0, iy2 - iy1)',f:'IoU'}
    ],
    '6.3.5':[
      {p:'U-Net 2 倍反卷积上采样（32→16）',a:'nn.ConvTranspose2d(32, 16, 2, stride=2)',f:'ConvTranspose2d'},
      {p:'按通道维拼接跳跃连接特征',a:'torch.cat([u, e1], dim=1)',f:'torch.cat'},
      {p:'二值分割 logits 损失函数',a:'nn.BCEWithLogitsLoss()',f:'BCEWithLogitsLoss'}
    ],
    '6.3.6':[
      {p:'沿类别维做 Softmax 转概率',a:'torch.softmax(g_logits, dim=1)',f:'torch.softmax'},
      {p:'多任务两个交叉熵损失求和',a:'criterion(g_logits, g) + criterion(a_logits, a)',f:'multitask_loss'}
    ],
    '6.3.7':[
      {p:'概率霍夫直线检测车道线',a:'cv2.HoughLinesP(roi, 1, np.pi/180, threshold=20, minLineLength=20, maxLineGap=15)',f:'cv2.HoughLinesP'},
      {p:'按 PR 单调包络计算 AP50 面积',a:'float(np.sum((mrec[1:] - mrec[:-1]) * mpre[1:]))',f:'mAP50'},
      {p:'DDPM 前向加噪公式 x_t',a:'torch.sqrt(ab) * base_pattern + torch.sqrt(1.0 - ab) * eps',f:'DDPM'}
    ],
    '6.4.1':[
      {p:'jieba 精确分词并过滤停用词',a:'[w for w in jieba.cut(str(s), cut_all=False) if w.strip() and w not in stop]',f:'jieba.cut'},
      {p:'1-2 gram、最大 2000 特征的 TF-IDF 向量器',a:'TfidfVectorizer(max_features=2000, ngram_range=(1, 2))',f:'TfidfVectorizer'},
      {p:'取线性模型某类别系数最大的 10 个特征索引',a:'model.coef_[i].argsort()[-10:][::-1]',f:'argsort'}
    ],
    '6.4.2':[
      {p:'计算平均词向量（无有效词返回全零向量）',a:'np.mean(valid, axis=0) if valid else np.zeros(w2v.vector_size, dtype=float)',f:'sentence_vector'}
    ],
    '6.4.3':[
      {p:'创建 5 主题 LDA 模型（random_state=42）',a:'LatentDirichletAllocation(n_components=5, random_state=42)',f:'LDA'},
      {p:'排除自身取最相似的 5 篇文档索引',a:'sim[target].argsort()[::-1][1:6]',f:'cosine_similarity'}
    ],
    '6.4.4':[
      {p:'jieba 词性标注提取实体候选词',a:'list(pseg.cut(text))',f:'pseg.cut'},
      {p:'忽略 PAD 索引的序列交叉熵损失',a:'nn.CrossEntropyLoss(ignore_index=PAD)',f:'CrossEntropyLoss'},
      {p:'计算 2-gram 平滑 BLEU 分数',a:'sentence_bleu([ref], hyp, weights=(0.5, 0.5), smoothing_function=smooth)',f:'sentence_bleu'}
    ],
    '6.4.5':[
      {p:'根据精度 p 与召回 r 计算 ROUGE-L F1',a:'0 if p + r == 0 else 2 * p * r / (p + r)',f:'ROUGE-L'}
    ],
    '6.4.6':[
      {p:'定义 batch_first=True 的 GRU 层',a:'nn.GRU(dim, dim, batch_first=True)',f:'nn.GRU'},
      {p:'计算实体级 F1 分数',a:'0.0 if prec + rec == 0 else 2 * prec * rec / (prec + rec)',f:'NER_F1'}
    ],
    '6.5.1':[
      {p:'从环境变量读取 OPENAI_API_KEY（默认空串）',a:'os.getenv("OPENAI_API_KEY", "")',f:'os.getenv'},
      {p:'计算复购率（订单数 > 1 的客户占比）',a:'float((customer_orders > 1).mean())',f:'groupby/mean'}
    ],
    '6.5.2':[
      {p:'串联 TF-IDF 与逻辑回归的文本分类 Pipeline',a:'Pipeline([("tfidf", TfidfVectorizer(max_features=2000)), ("model", LogisticRegression(max_iter=1000))])',f:'Pipeline'}
    ],
    '6.5.3':[
      {p:'构建中文字符 2-4 gram TF-IDF 检索器',a:'TfidfVectorizer(analyzer="char", ngram_range=(2, 4))',f:'TfidfVectorizer'},
      {p:'计算检索问答关键词覆盖率',a:'sum(k in a for k in keys) / len(keys)',f:'RAG_eval'}
    ],
    '6.5.4':[
      {p:'配置 LoRA 微调参数（r=4, alpha=8, query/value）',a:'LoraConfig(r=4, lora_alpha=8, lora_dropout=0.05, target_modules=["query", "value"], task_type="SEQ_CLS")',f:'LoraConfig'},
      {p:'将基础模型包装为 PEFT 模型',a:'get_peft_model(base, lora_cfg)',f:'get_peft_model'},
      {p:'计算批量推理吞吐量（样本数/秒）',a:'batch * loops / elapsed',f:'throughput'}
    ],
    '6.5.5':[
      {p:'根据总耗时毫秒计算查询吞吐量 QPS',a:'len(result) / (result.latency_ms.sum() / 1000)',f:'throughput'}
    ],
    '6.5.6':[
      {p:'根据工具名动态分发并调用工具函数',a:'str(TOOL_MAP[name](**args))',f:'dispatch_tool'},
      {p:'带 tools 参数调用 OpenAI 兼容接口',a:'requests.post(BASE.rstrip("/") + "/v1/chat/completions", headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}, json={"model": MODEL, "messages": [{"role": "user", "content": query}], "tools": TOOLS}, timeout=60)',f:'Agent_tools'}
    ]
  };

  const EXTRA_CHEATS=[
    ['[A] OpenCV 缩放 (宽,高)','cv2.resize(img, (w, h))'],
    ['[A] BGR 转灰度/HSV/RGB','cv2.cvtColor(img, cv2.COLOR_BGR2GRAY / BGR2HSV / BGR2RGB)'],
    ['[A] 中文路径读取图像','cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)'],
    ['[A] 中文路径保存图像','cv2.imencode(".png", img)[1].tofile(path)'],
    ['[A] 三种去噪滤波','cv2.blur / cv2.GaussianBlur / cv2.medianBlur'],
    ['[A] Otsu 与 Canny','cv2.threshold(gray,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)[1] / cv2.Canny(blur,50,150)'],
    ['[A] 形态学开闭运算','cv2.morphologyEx(mask, cv2.MORPH_OPEN/CLOSE, kernel)'],
    ['[A] 轮廓与外接框','contours,_ = cv2.findContours(...); x,y,w,h = cv2.boundingRect(c)'],
    ['[A] 霍夫车道线','cv2.HoughLinesP(roi, 1, np.pi/180, threshold=20, minLineLength=20, maxLineGap=15)'],
    ['[B] 分层划分数据集','train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)'],
    ['[B] 列预处理管线','ColumnTransformer([("num", num_pipe, num_cols), ("cat", cat_pipe, cat_cols)])'],
    ['[B] 网格搜索调参','GridSearchCV(pipe, grid, scoring="f1", cv=4, n_jobs=-1)'],
    ['[B] 聚类轮廓系数','silhouette_score(X, labels)'],
    ['[B] PCA / t-SNE 降维','PCA(n_components=2).fit_transform(X) / TSNE(n_components=2, init="pca").fit_transform(X)'],
    ['[C] PyTorch 训练五步','opt.zero_grad(); out=model(x); loss=criterion(out,y); loss.backward(); opt.step()'],
    ['[C] 验证推理模式','model.eval(); with torch.no_grad(): pred = model(x).argmax(1)'],
    ['[C] 冻结与解冻参数','for p in model.parameters(): p.requires_grad = False'],
    ['[C] 权重保存与加载','torch.save(model.state_dict(), "m.pt"); model.load_state_dict(torch.load("m.pt", map_location="cpu"))'],
    ['[C] DDPM 前向加噪','x_t = torch.sqrt(ab)*x0 + torch.sqrt(1-ab)*eps'],
    ['[D] jieba 精确分词/词性','jieba.cut(text, cut_all=False) / jieba.posseg.cut(text)'],
    ['[D] 中文字符级 TF-IDF','TfidfVectorizer(analyzer="char", ngram_range=(2, 4))'],
    ['[D] BLEU-2 评分','sentence_bleu([ref], hyp, weights=(0.5, 0.5), smoothing_function=SmoothingFunction().method1)'],
    ['[D] Seq2Seq GRU','nn.GRU(dim, dim, batch_first=True)'],
    ['[E] 读取环境变量配置','os.getenv("OPENAI_BASE_URL", "") / os.getenv("OPENAI_API_KEY", "")'],
    ['[E] OpenAI 兼容调用','requests.post(BASE+"/v1/chat/completions", headers={"Authorization":f"Bearer {KEY}"}, json={...}, timeout=60)'],
    ['[E] LoRA / PEFT 微调','get_peft_model(base, LoraConfig(r=4, lora_alpha=8, target_modules=["query","value"]))'],
    ['[E] 保存中文 CSV/JSON','df.to_csv("out.csv", index=False, encoding="utf-8-sig") / json.dump(d, f, ensure_ascii=False, indent=2)']
  ];

  const FRAMEWORK_COMPARE=[
    {topic:'定义顺序模型',pytorch:'nn.Sequential(nn.Linear(10, 32), nn.ReLU(), nn.Linear(32, 2))',tf:'tf.keras.Sequential([layers.Dense(32, activation="relu"), layers.Dense(2)])',note:'PyTorch 需显式指定输入维度，Keras 首层可由 input_shape 自动推断'},
    {topic:'二维卷积层',pytorch:'nn.Conv2d(in_channels=3, out_channels=16, kernel_size=3, padding=1)',tf:'layers.Conv2D(filters=16, kernel_size=3, padding="same")',note:'PyTorch 默认通道在前 NCHW，TensorFlow/Keras 默认通道在后 NHWC'},
    {topic:'张量维度/形状',pytorch:'x.shape / x.view(B, -1) / torch.cat([a, b], dim=1)',tf:'x.shape / tf.reshape(x, (B, -1)) / tf.concat([a, b], axis=-1)',note:'拼接通道时 PyTorch 用 dim=1，Keras 用 axis=-1'},
    {topic:'损失与优化器',pytorch:'criterion = nn.CrossEntropyLoss(); opt = torch.optim.Adam(model.parameters(), lr=1e-3)',tf:'model.compile(optimizer=Adam(1e-3), loss=SparseCategoricalCrossentropy(from_logits=True), metrics=["accuracy"])',note:'CrossEntropyLoss 与 from_logits=True 均直接吃未 softmax 的 logits'},
    {topic:'训练循环',pytorch:'model.train(); opt.zero_grad(); loss.backward(); opt.step()',tf:'model.fit(x_train, y_train, epochs=10, batch_size=32, validation_split=0.2)',note:'PyTorch 手写循环切记每次迭代先 zero_grad()'},
    {topic:'验证与推理',pytorch:'model.eval(); with torch.no_grad(): logits = model(x)',tf:'logits = model(x, training=False)  # 或 model.predict(x)',note:'推理必须关闭 Dropout 和 BatchNorm 的训练统计更新'},
    {topic:'数据加载',pytorch:'DataLoader(dataset, batch_size=32, shuffle=True)',tf:'tf.data.Dataset.from_tensor_slices((X, y)).shuffle(1000).batch(32)',note:'图像分类常用 ImageFolder vs image_dataset_from_directory'},
    {topic:'模型保存加载',pytorch:'torch.save(model.state_dict(), "m.pt"); model.load_state_dict(torch.load("m.pt"))',tf:'model.save("m.keras"); tf.keras.models.load_model("m.keras")',note:'PyTorch 推荐保存 state_dict 权重字典，加载前需先实例化同结构网络'},
    {topic:'迁移学习冻结',pytorch:'for p in model.parameters(): p.requires_grad = False',tf:'base_model.trainable = False',note:'微调时只解冻高层（如 layer4）并使用更小学习率（如 1e-4）'}
  ];

  root.COMPETITION_BLANKS=COMPETITION_BLANKS;
  root.COMPETITION_EXTRA_CHEATS=EXTRA_CHEATS;
  root.FRAMEWORK_COMPARE=FRAMEWORK_COMPARE;
})(typeof window==='undefined'?globalThis:window);
