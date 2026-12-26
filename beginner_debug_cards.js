"use strict";
// 零基础五模块常见报错诊断卡（A-E 每模块 3 张，共 15 张，对应考场高频 Traceback）
window.BEGINNER_DEBUG_CARDS = {
  A: [
    {
      id: "A-D1",
      title: "中文路径读图返回 None（AttributeError）",
      traceback: "AttributeError: 'NoneType' object has no attribute 'shape'",
      code: "img = cv2.imread('素材/样本图像/电路板_01.png')\nprint(img.shape)",
      options: [
        "OpenCV 的 cv2.imread 在 Windows 下不支持含中文的路径，导致返回 None",
        "img.shape 应该写成 img.size()",
        "PNG 图片不能用 cv2 读取，必须先转为 JPG",
        "需要先把路径字符串改成大写"
      ],
      answer: 0,
      fix: "buf = np.fromfile('素材/样本图像/电路板_01.png', dtype=np.uint8)\nimg = cv2.imdecode(buf, cv2.IMREAD_COLOR)\nassert img is not None",
      reason: "Windows 版 OpenCV C++ 底层不识别 UTF-8 中文路径，比赛读中文目录图片务必用 np.fromfile + cv2.imdecode。"
    },
    {
      id: "A-D2",
      title: "cv2.resize 宽高颠倒导致尺寸不符",
      traceback: "AssertionError: 期望输出 shape 为 (240, 320, 3)，实际得到 (320, 240, 3)",
      code: "# 目标：高 240、宽 320\nresized = cv2.resize(img, (240, 320))",
      options: [
        "cv2.resize 的第二个参数顺序是 (宽 width, 高 height)，与 NumPy 的 (H, W) 相反",
        "cv2.resize 只能缩放正方形图片",
        "必须传 interpolation=cv2.INTER_CUBIC 才会保持宽高",
        "原图通道数不是 3 导致的"
      ],
      answer: 0,
      fix: "resized = cv2.resize(img, (320, 240))  # (width, height) -> shape 为 (240, 320, 3)",
      reason: "NumPy 数组形状是 (H, W, C)，而 OpenCV 的 dsize 和坐标 (x, y) 永远是 (宽, 高)，这是模块 A/C 最常见的丢分点。"
    },
    {
      id: "A-D3",
      title: "读取/保存 CSV 中文乱码或 UnicodeDecodeError",
      traceback: "UnicodeDecodeError: 'utf-8' codec can't decode byte 0xb1 in position 0",
      code: "df = pd.read_csv('设备巡检记录.csv')\ndf.to_csv('结果.csv', index=False)",
      options: [
        "CSV 可能是 GBK/GB18030 编码，读取时需尝试 encoding='gb18030'；保存给 Excel 看建议用 utf-8-sig",
        "Pandas 不能读取中文文件名的 CSV",
        "必须加上 sep=';' 才能解决编码错误",
        "index=False 会破坏中文字符编码"
      ],
      answer: 0,
      fix: "try:\n    df = pd.read_csv('设备巡检记录.csv', encoding='utf-8-sig')\nexcept UnicodeDecodeError:\n    df = pd.read_csv('设备巡检记录.csv', encoding='gb18030')\ndf.to_csv('结果.csv', index=False, encoding='utf-8-sig')",
      reason: "考场素材常在 Windows Excel 中导出（GBK/GB18030），而带 BOM 的 utf-8-sig 能同时被 Python 和 Excel 正确识别。"
    }
  ],
  B: [
    {
      id: "B-D1",
      title: "标准化数据泄露（测试集误用 fit_transform）",
      traceback: "逻辑错误：交叉验证分数虚高，线下测试集分布漂移导致泛化失真",
      code: "scaler = StandardScaler()\nX_train_s = scaler.fit_transform(X_train)\nX_test_s = scaler.fit_transform(X_test)",
      options: [
        "测试集应该只调用 scaler.transform(X_test)，不能重新 fit 均值与方差",
        "StandardScaler 不能用于测试集，测试集必须保持原值",
        "应该先对测试集 fit，再对训练集 transform",
        "必须改用 MinMaxScaler 才不会泄露"
      ],
      answer: 0,
      fix: "pipe = Pipeline([('scaler', StandardScaler()), ('clf', LogisticRegression())])\npipe.fit(X_train, y_train)\npred = pipe.predict(X_test)",
      reason: "所有预处理统计量（均值、方差、中位数）只能从训练集学习；直接用 Pipeline 封装可彻底杜绝数据泄露。"
    },
    {
      id: "B-D2",
      title: "特征矩阵含 NaN 导致模型训练直接崩溃",
      traceback: "ValueError: Input X contains NaN. LogisticRegression does not accept missing values.",
      code: "model = LogisticRegression(max_iter=500)\nmodel.fit(X_train, y_train)",
      options: [
        "训练前未处理缺失值，应在 Pipeline 中加入 SimpleImputer 填充数值/类别缺失值",
        "把 max_iter 调大到 5000 即可自动忽略 NaN",
        "将 y_train 转为 float 类型即可解决",
        "把 random_state 设为 42 就能跳过缺失值"
      ],
      answer: 0,
      fix: "pipe = Pipeline([\n    ('imputer', SimpleImputer(strategy='median')),\n    ('scaler', StandardScaler()),\n    ('clf', LogisticRegression(max_iter=500))\n])\npipe.fit(X_train, y_train)",
      reason: "绝大多数 sklearn 模型（线性模型、SVM、KNN、随机森林旧版）不接受 NaN，必须在建模管道第一步做缺失值填充。"
    },
    {
      id: "B-D3",
      title: "多分类任务误用二分类 F1 参数报错",
      traceback: "ValueError: Target is multiclass but average='binary'. Please choose another average setting.",
      code: "score = f1_score(y_test, y_pred)",
      options: [
        "f1_score 默认 average='binary'，多分类必须显式指定 average='macro' 或 'weighted'",
        "多分类不能计算 F1，只能用 accuracy_score",
        "y_pred 必须是二维概率矩阵才能算 F1",
        "必须把多分类标签改成 0 和 1"
      ],
      answer: 0,
      fix: "score = f1_score(y_test, y_pred, average='macro', zero_division=0)",
      reason: "二分类默认 average='binary'；遇到 3 类及以上任务或 GridSearchCV 时，应使用 average='macro' / scoring='f1_macro'。"
    }
  ],
  C: [
    {
      id: "C-D1",
      title: "CrossEntropyLoss 标签类型或维度不匹配",
      traceback: "RuntimeError: expected scalar type Long but found Float (或 1D target tensor expected)",
      code: "criterion = nn.CrossEntropyLoss()\nloss = criterion(logits, y_batch.float())",
      options: [
        "CrossEntropyLoss 要求标签为 1D 整数张量 torch.long（shape 为 [N]），不能是 float 或 [N,1]",
        "CrossEntropyLoss 要求先对 logits 手动做 softmax",
        "logits 必须转为 int64 才能算交叉熵",
        "必须把 batch_size 改成 1 才不会报错"
      ],
      answer: 0,
      fix: "loss = criterion(logits, y_batch.long().view(-1))",
      reason: "PyTorch 的 CrossEntropyLoss 内部自带 LogSoftmax，输入为未归一化的 logits (N, C) 和类别索引标签 (N,) 的 LongTensor。"
    },
    {
      id: "C-D2",
      title: "训练循环遗漏 optimizer.zero_grad() 导致梯度爆炸",
      traceback: "现象：前几个 batch 正常，随后 loss 剧烈震荡甚至变成 NaN",
      code: "for x, y in loader:\n    loss = criterion(model(x), y)\n    loss.backward()\n    optimizer.step()",
      options: [
        "PyTorch 默认累加梯度，每次反向传播前必须调用 optimizer.zero_grad()",
        "loss.backward() 应该写在 optimizer.step() 之后",
        "缺少 model.eval() 导致梯度无法更新",
        "学习率必须设为 10.0 才能收敛"
      ],
      answer: 0,
      fix: "for x, y in loader:\n    optimizer.zero_grad()\n    loss = criterion(model(x), y)\n    loss.backward()\n    optimizer.step()",
      reason: "记住 PyTorch 训练四步铁律：zero_grad() -> forward -> backward() -> step()，漏掉清零会导致历史梯度无限累加。"
    },
    {
      id: "C-D3",
      title: "推理验证阶段忘记 model.eval() 和 torch.no_grad()",
      traceback: "现象：同一张图片连续预测两次结果不同，且验证阶段显存/内存飙升",
      code: "preds = model(X_val).argmax(dim=1)",
      options: [
        "未切换评估模式导致 Dropout/BatchNorm 仍按训练行为运行，且构建了多余计算图",
        "argmax(dim=1) 每次都会随机打乱结果",
        "验证集必须重新调用 optimizer.step()",
        "模型参数没有保存到磁盘导致的"
      ],
      answer: 0,
      fix: "model.eval()\nwith torch.no_grad():\n    preds = model(X_val).argmax(dim=1)",
      reason: "评估和推理阶段必须配对使用 model.eval() 与 torch.no_grad()，既关闭 Dropout/固定 BN 统计量，又大幅提速省内存。"
    }
  ],
  D: [
    {
      id: "D-D1",
      title: "jieba.cut 生成器被消费两次后变成空",
      traceback: "现象：打印分词结果正常，紧接着统计词频或送入模型时结果全为空列表",
      code: "words = jieba.cut('福建省人工智能工程技术职业技能竞赛')\nprint('词数:', len(list(words)))\ncounts = Counter(words)  # 结果为 Counter()",
      options: [
        "jieba.cut 返回一次性生成器，list(words) 耗尽后再次遍历为空，应先保存为列表",
        "Counter 不能统计中文字符串",
        "jieba.cut 默认把中文全部过滤掉了",
        "需要传 cut_all=True 才会返回列表"
      ],
      answer: 0,
      fix: "words = list(jieba.cut('福建省人工智能工程技术职业技能竞赛'))\nprint('词数:', len(words))\ncounts = Counter(words)",
      reason: "生成器只能迭代一次；赛场上直接用 list(jieba.cut(...)) 或 jieba.lcut(...) 即可避免这个隐蔽坑。"
    },
    {
      id: "D-D2",
      title: "TF-IDF 在测试集上重复 fit_transform 导致维度崩坏",
      traceback: "ValueError: X has 48 features, but LogisticRegression is expecting 320 features as input.",
      code: "vec = TfidfVectorizer()\nX_train = vec.fit_transform(train_texts)\nX_test = vec.fit_transform(test_texts)",
      options: [
        "测试集重新 fit 重建了词表，特征列数与训练集不一致；测试集必须用 vec.transform(test_texts)",
        "TfidfVectorizer 只能处理英文文本",
        "train_texts 和 test_texts 样本条数必须完全相同",
        "需要把 max_features 设为 None"
      ],
      answer: 0,
      fix: "vec = TfidfVectorizer()\nX_train = vec.fit_transform(train_texts)\nX_test = vec.transform(test_texts)",
      reason: "与 StandardScaler 一样，文本向量化器只能在训练集 fit 一次词表，验证/测试集统一调用 transform。"
    },
    {
      id: "D-D3",
      title: "短句 BLEU 评分直接掉到 0.0",
      traceback: "UserWarning: The hypothesis contains 0 counts of 4-gram overlaps. BLEU = 0.0",
      code: "score = sentence_bleu([ref_tokens], hyp_tokens)",
      options: [
        "短句若缺少 4-gram 匹配，几何平均直接归零，应传入 SmoothingFunction().method1 平滑",
        "sentence_bleu 的第一个参数不能是列表的列表",
        "BLEU 分数本来就只能是 0 或 1",
        "需要把文本拼接成长字符串而不是 token 列表"
      ],
      answer: 0,
      fix: "from nltk.translate.bleu_score import sentence_bleu, SmoothingFunction\nscore = sentence_bleu([ref_tokens], hyp_tokens, smoothing_function=SmoothingFunction().method1)",
      reason: "赛场翻译/摘要评测（如 6.4.4 / 6.4.6）样本较短时，未加平滑函数会让所有无 4-gram 精确匹配的句子直接得 0 分。"
    }
  ],
  E: [
    {
      id: "E-D1",
      title: "离线考场无 OPENAI_API_KEY 导致程序直接异常退出",
      traceback: "KeyError: 'OPENAI_API_KEY' 或 requests.exceptions.ConnectionError",
      code: "api_key = os.environ['OPENAI_API_KEY']\nresp = requests.post(url, headers={'Authorization': f'Bearer {api_key}'})",
      options: [
        "应使用 os.getenv 安全读取密钥，在无密钥/离线环境下自动切换到本地规则或检索回退引擎",
        "直接在代码里硬编码一个假的 sk-123456 就能联网",
        "把 requests.post 改成 requests.get 即可离线运行",
        "不需要处理异常，考场一定有外网"
      ],
      answer: 0,
      fix: "api_key = os.getenv('OPENAI_API_KEY', '').strip()\nif api_key:\n    reply = call_remote_llm(prompt, api_key)\nelse:\n    reply = local_offline_fallback(prompt)",
      reason: "省赛环境通常断外网，模块 E 必须做到“有 Key 走标准 OpenAI 协议，无 Key 无缝本地离线跑通并输出合格交付物”。"
    },
    {
      id: "E-D2",
      title: "解析大模型返回的 JSON 报错（含 Markdown 代码块包裹）",
      traceback: "json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)",
      code: "raw = '```json\\n{\"tool\": \"search\", \"args\": {\"q\": \"省赛\"}}\\n```'\ndata = json.loads(raw)",
      options: [
        "模型输出带有 ```json ... ``` 包裹，解析前需先剥离代码块或正则提取 {...} 内容",
        "json.loads 只能解析单引号 JSON",
        "JSON 里不能嵌套字典",
        "需要把 raw 转成 bytes 才能解析"
      ],
      answer: 0,
      fix: "m = re.search(r'\\{[\\s\\S]*\\}', raw)\ndata = json.loads(m.group(0)) if m else {}",
      reason: "Agent 工具调用与结构化抽取中，清洗 Markdown 围栏并做好 JSON 解析异常兜底是系统稳定性的关键。"
    },
    {
      id: "E-D3",
      title: "导出评测报告 JSON 时遇到 NumPy 类型无法序列化",
      traceback: "TypeError: Object of type int64 is not JSON serializable",
      code: "summary = {'total': df['id'].count(), 'avg_score': np.mean(scores)}\njson.dump(summary, open('report.json', 'w', encoding='utf-8'))",
      options: [
        "NumPy/Pandas 的 int64/float32 不能直接被 json.dump 序列化，需显式转为 Python int()/float()",
        "json.dump 不能写中文文件名",
        "字典的键不能包含下划线",
        "必须先把字典改成列表才能保存 JSON"
      ],
      answer: 0,
      fix: "summary = {'total': int(df['id'].count()), 'avg_score': round(float(np.mean(scores)), 4)}\nwith open('report.json', 'w', encoding='utf-8') as f:\n    json.dump(summary, f, ensure_ascii=False, indent=2)",
      reason: "模块 E 交付 JSON/日志报告时，务必将 np.int64 / np.float64 / ndarray 转为原生 int/float/list，并用 ensure_ascii=False 保留中文。"
    }
  ]
};
