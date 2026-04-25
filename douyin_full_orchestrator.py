import sqlite3, os, json, subprocess, asyncio, time, random, sys
from pathlib import Path

# ── Cross-platform config (reads from skill's CONFIG.md) ──────────────────────
def _load_config():
    """Read paths from skill's CONFIG.md if present."""
    defaults = {
        "AGENT_DB_PATH": None,
        "CREATOR_TOOLS_DIR": None,
        "UPLOADS_DIR": None,
        "XHS_WORKDIR": None,
        "chrome_cdp_port": 9222,
        "agent_port": 8080,
    }
    # Try skill config file (set by setup.py)
    skill_dir = Path(os.environ.get("DOUYIN_SKILL_DIR", "")).parent
    cfg_file = skill_dir / "CONFIG.md"
    if not cfg_file.exists():
        # Fallback: look relative to this script's parent
        cfg_file = Path(__file__).parent.parent / "douyin-automation" / "CONFIG.md"
    if cfg_file.exists():
        try:
            content = cfg_file.read_text(encoding="utf-8")
            start = content.find("{")
            end = content.rfind("}") + 1
            if start >= 0 and end > start:
                data = json.loads(content[start:end])
                return data
        except Exception:
            pass
    return {}

_cfg = _load_config()

def _p(key, win_default, unix_default=None):
    """Get path from config, fallback to Windows default."""
    val = _cfg.get(key)
    if val and os.path.exists(os.path.dirname(val) if os.path.dirname(val) else "."):
        return val
    return win_default

AGENT_DB_PATH      = _p("chatgroup_db",      r"D:\douyin\douyin-agent-master\backend\app\chatgroup.db")
CREATOR_TOOLS_DIR  = _p("creator_tools",     r"C:\Users\Administrator\.openclaw\douyin-creator-tools")
UPLOADS_DIR        = _p("uploads_dir",       r"D:\douyin\douyin-agent-master\backend\uploads")
XHS_WORKDIR        = _p("xhs_workdir",        r"D:\xiaohongshu-skills")
CREATOR_OUTPUT     = os.path.join(CREATOR_TOOLS_DIR, "comments-output")
CHROME_CDP_PORT    = int(_cfg.get("chrome_cdp_port", 9222))
AGENT_PORT         = int(_cfg.get("agent_port", 8080))
MIN_SCORE = 0
MAX_ITEMS = 1           # 每次最多发布1条，避免短时间发多条
MIN_PUBLISH_INTERVAL_H = 1    # 两次发布至少间隔1小时（每天最多3条）
MAX_DAILY_PUBLISH = 3        # 每天最多发布3条
DRY_RUN = "--dry-run" in sys.argv
if "--no-ai" in sys.argv:
    AI_OPTIMIZE_ENABLED = False

# Content strategy: AI quantitative trading
DEFAULT_MUSIC = "星际穿越"  # Douyin music search keyword
CONTENT_TAGS = ["AI量化交易", "量化交易", "Python量化", "AI交易", "量化投资", "程序化交易", "金融科技"]

# 内容过滤：只发布与这些关键词相关的内容（标题匹配）
TOPIC_KEYWORDS = ["AI", "量化", "交易", "Python", "编程", "金融", "股票", "程序化", "回测", "策略",
                   "算法", "机器人", "自动化", "大模型", "LLM", "GPT", "deepseek", "机器学习",
                   "期货", "外汇", "MT5", "MT4", "指标", "因子", "对冲", "高频"]

# 排除关键词：标题包含这些词的直接跳过（搞笑、娱乐、广告等偏题/违规内容）
EXCLUDE_KEYWORDS = ["搞笑", "段子", "整活", "沙雕", "奇葩", "恶搞", "离谱答案", "牛逼克拉斯",
                     "笑话", "娱乐", "吃瓜", "八卦", "相亲", "情侣", "闺蜜", "婆媳",
                     "柔顺剂", "广告", "金纺", "拉手姐", "超燃", "开学了", "作业"]

# 金融违规敏感词：rewrite_text 或标题包含这些词的直接跳过（抖音金融类内容红线）
FINANCE_BANNED_WORDS = ["收割", "韭菜", "荐股", "牛股", "涨停", "抄底", "满仓", "加仓",
                          "买入信号", "卖出信号", "稳赚", "暴赚", "翻倍", "内部消息",
                          "庄家", "主力", "操纵", "散户", "黑马", "妖股"]

# 内容安全关键词：rewrite_text 中包含这些词时需二次审核（不自动发布）
CONTENT_WARNING_WORDS = ["收割散户", "精准收割", "量化收割", "割韭菜", "血亏",
                           "倾家荡产", "家破人亡", "跳楼", "爆仓"]
MUSIC_OPTIONS = ["星际穿越", "电子科技", "未来科技", "AI", "科技感", "数码科技"]

# ─── AI 内容优化（方案 A） ────────────────────────────────────────
OPENCLAW_GATEWAY = "http://127.0.0.1:28789"
OPENCLAW_TOKEN = "00f2ca789a4d8084b817f6f2cd51f58a08c8285818ade861"
OPENCLAW_MODEL = "openclaw/default"
AI_OPTIMIZE_TIMEOUT = 30  # 秒，单次 AI 调用超时
AI_OPTIMIZE_ENABLED = True  # 可通过 --no-ai 禁用

AI_OPTIMIZE_PROMPT = """你是一位专业的AI量化金融内容编辑专家。你的任务是将视频拍摄脚本转换为适合抖音长图文/小红书阅读的高质量内容。

## 核心原则：内容安全第一
- **绝对不要**包含任何投资建议、荐股、买卖信号
- **绝对不要**使用"收割""韭菜""散户"等可能被平台判定为金融违规的词汇
- 用客观科普视角代替煽动性表述（如用"市场微观结构"代替"收割机制"）
- 强调风险意识和学习目的，避免任何暗示"跟随操作能赚钱"的表述

## 转换规则
1. **去除所有拍摄脚本元素**：画面指导、音效标注、情绪标注、BGM、分镜标记等
2. **保留核心干货**：技术原理、数据、方法论、工具科普
3. **优化阅读体验**：
   - 添加结构化小标题（用「」包裹）
   - 关键信息加粗（用**包裹）
   - 适当使用 emoji 增加可读性（每段最多1个）
   - 保持短句风格，每段不超过3行
4. **增强吸引力**：
   - 开头用1句话抓住读者（问句或反差）
   - 结尾给出学习建议或风险提醒
5. **字数控制**：300-800字，信息密度要高
6. **风格**：专业但不学术，像朋友聊天分享知识

## 禁止
- 不要输出任何括号标注（画面/音效/情绪等）
- 不要输出「标题：」行（标题会单独处理）
- 不要添加标签（#xxx）
- 不要输出任何脚本结构标记（P/R/E/F/I/D等）
- 不要包含任何投资建议、买卖指导、收益承诺
- 不要使用煽动性词汇（收割、韭菜、稳赚等）

## 输出格式
直接输出优化后的正文内容，不要任何前缀说明。"""

# (卡片式长图文已废弃——抖音长图文=文章模式，非图片轮播)

# Xiaohongshu (RedNote) config
XHS_ENABLED = False  # ⚠️ 账号封禁，暂停所有小红书发布
XHS_INSTANCE = "xhs-chrome"
XHS_TAGS = ["AI量化", "量化交易", "Python", "金融科技", "投资理财", "程序员", "搞钱"]
XHS_PUBLISH_SCRIPT = "xhs_publish_v2.mjs"

def log(msg, tag="INFO"):
    safe = str(msg).encode("ascii", "replace").decode("ascii")
    print(f"[{time.strftime('%H:%M:%S')}] [{tag}] {safe}", flush=True)

def run_node(cwd, script, args, timeout=120):
    if DRY_RUN:
        log(f"[DRY] node {script} {' '.join(args)}")
        return 0, "dry ok", ""
    cmd = ["node", script] + args
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=timeout)
    stdout = r.stdout.decode("utf-8", errors="replace")
    stderr = r.stderr.decode("utf-8", errors="replace")
    return r.returncode, stdout, stderr

def get_items():
    conn = sqlite3.connect(AGENT_DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    rows = c.execute("""
        SELECT mi.id, mi.title, mi.transcript_status, mi.rank_score,
               mi.share_url, mi.author_nickname, mi.transcript_text,
               mi.cover_libtv_path,
               latest.rewrite_text, latest.style
        FROM monitor_items mi
        JOIN (
            SELECT cd1.monitor_item_id, cd1.rewrite_text, cd1.style
            FROM copy_drafts cd1
            INNER JOIN (
                SELECT monitor_item_id, MAX(id) as max_id
                FROM copy_drafts
                WHERE rewrite_text IS NOT NULL AND rewrite_text != ""
                GROUP BY monitor_item_id
            ) ld ON cd1.id = ld.max_id AND cd1.monitor_item_id = ld.monitor_item_id
        ) latest ON latest.monitor_item_id = mi.id
        WHERE mi.article_published = 0 AND mi.transcript_status = 'full' AND mi.rank_score >= ?
          AND mi.imagetext_published = 0
          AND (
            mi.title LIKE '%AI%' OR mi.title LIKE '%量化%' OR mi.title LIKE '%交易%'
            OR mi.title LIKE '%Python%' OR mi.title LIKE '%编程%' OR mi.title LIKE '%金融%'
            OR mi.title LIKE '%股票%' OR mi.title LIKE '%程序化%' OR mi.title LIKE '%回测%'
            OR mi.title LIKE '%策略%' OR mi.title LIKE '%算法%' OR mi.title LIKE '%机器人%'
            OR mi.title LIKE '%自动化%' OR mi.title LIKE '%大模型%' OR mi.title LIKE '%LLM%'
            OR mi.title LIKE '%GPT%' OR mi.title LIKE '%deepseek%' OR mi.title LIKE '%DeepSeek%'
            OR mi.title LIKE '%机器学习%' OR mi.title LIKE '%期货%' OR mi.title LIKE '%外汇%'
            OR mi.title LIKE '%MT5%' OR mi.title LIKE '%指标%' OR mi.title LIKE '%因子%'
            OR mi.title LIKE '%对冲%' OR mi.title LIKE '%高频%' OR mi.title LIKE '%模型%'
            OR mi.title LIKE '%开户%' OR mi.title LIKE '%软件%' OR mi.title LIKE '%工具%'
            OR mi.title LIKE '%理财%' OR mi.title LIKE '%投资%' OR mi.title LIKE '%炒股%'
          )
          AND mi.title NOT LIKE '%搞笑%' AND mi.title NOT LIKE '%段子%'
          AND mi.title NOT LIKE '%整活%' AND mi.title NOT LIKE '%沙雕%'
          AND mi.title NOT LIKE '%奇葩%' AND mi.title NOT LIKE '%恶搞%'
          AND mi.title NOT LIKE '%笑话%' AND mi.title NOT LIKE '%娱乐%'
          AND mi.title NOT LIKE '%吃瓜%' AND mi.title NOT LIKE '%八卦%'
          AND mi.title NOT LIKE '%柔顺剂%' AND mi.title NOT LIKE '%广告%'
          AND mi.title NOT LIKE '%金纺%' AND mi.title NOT LIKE '%拉手姐%'
          AND mi.title NOT LIKE '%收割散户%' AND mi.title NOT LIKE '%割韭菜%'
        ORDER BY mi.rank_score DESC LIMIT ?
    """, (MIN_SCORE, MAX_ITEMS)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def mark_pub(item_id, ptype):
    if DRY_RUN:
        log(f"[DRY] mark_published({item_id}, {ptype})", "DRY")
        return
    conn = sqlite3.connect(AGENT_DB_PATH)
    c = conn.cursor()
    col = "article_published" if ptype == "article" else "imagetext_published"
    c.execute(f"UPDATE monitor_items SET {col}=1, publish_status='published', publish_time=? WHERE id=?", (time.strftime("%Y-%m-%dT%H:%M:%S"), item_id))
    conn.commit()
    conn.close()

def get_last_publish_time():
    """返回最近一次真正发布成功的时间（publish_status='published'），None表示从未发布"""
    try:
        conn = sqlite3.connect(AGENT_DB_PATH)
        c = conn.cursor()
        c.execute("SELECT publish_time FROM monitor_items WHERE publish_status='published' ORDER BY publish_time DESC LIMIT 1")
        r = c.fetchone()
        conn.close()
        if r and r[0]:
            from datetime import datetime
            return datetime.fromisoformat(r[0])
        return None
    except Exception:
        return None

def get_today_published_count():
    """返回今天已发布条数（按北京时区）"""
    try:
        from datetime import datetime, timezone, timedelta
        today_start = datetime.now(timezone(timedelta(hours=8))).replace(
            hour=0, minute=0, second=0, microsecond=0)
        conn = sqlite3.connect(AGENT_DB_PATH)
        c = conn.cursor()
        c.execute("""SELECT COUNT(*) FROM monitor_items
                       WHERE publish_status='published'
                         AND publish_time IS NOT NULL
                         AND publish_time >= ?""",
                  (today_start.isoformat(),))
        r = c.fetchone()
        conn.close()
        return r[0] if r else 0
    except Exception:
        return 0

def can_publish_now():
    """检查发布频率和每日条数限制。返回 (can: bool, reason: str)"""
    from datetime import datetime, timezone, timedelta
    # 每日上限
    today_count = get_today_published_count()
    if today_count >= MAX_DAILY_PUBLISH:
        reason = f"daily_limit|今日已发{today_count}条，达上限{MAX_DAILY_PUBLISH}条"
        log(f"今日已发布{today_count}条，达到上限{MAX_DAILY_PUBLISH}条，停止", "RATE")
        return (False, reason)
    # 间隔检查
    last = get_last_publish_time()
    if last is None:
        return (True, "")
    l2 = last.replace(tzinfo=timezone(timedelta(hours=8))) if last.tzinfo is None else last
    now = datetime.now(timezone(timedelta(hours=8)))
    diff_h = (now - l2).total_seconds() / 3600
    if diff_h < MIN_PUBLISH_INTERVAL_H:
        reason = f"interval_limit|距上次发布{diff_h:.1f}h，未满{MIN_PUBLISH_INTERVAL_H}h"
        log(f"距上次发布{diff_h:.1f}h，未满{MIN_PUBLISH_INTERVAL_H}h，跳过", "RATE")
        return (False, reason)
    return (True, "")

def mark_fail(item_id, err):
    if DRY_RUN:
        log(f"[DRY] mark_failed({item_id}, {err[:50]})", "DRY")
        return
    conn = sqlite3.connect(AGENT_DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE monitor_items SET publish_status=? WHERE id=?", (f"failed: {err[:100]}", item_id))
    conn.commit()
    conn.close()

def find_image():
    d = Path(UPLOADS_DIR)
    if not d.exists(): return ""
    # 优先查找封面子目录
    for cover_dir in sorted(d.glob("cover_*"), reverse=True):
        if cover_dir.is_dir():
            imgs = list(cover_dir.glob("*.jpg")) + list(cover_dir.glob("*.png")) + list(cover_dir.glob("*.jpeg"))
            if imgs:
                return str(imgs[0])
    # 再查找根目录
    imgs = list(d.glob("*.jpg")) + list(d.glob("*.png")) + list(d.glob("*.jpeg"))
    return str(imgs[0]) if imgs else ""

def clean_rewrite_text(text):
    """
    将视频拍摄脚本转换为图文阅读内容。
    提取核心观点、干货，移除所有拍摄脚本元素。
    """
    import re
    if not text:
        return text

    lines = text.split('\n')
    result_lines = []
    skip_patterns = [
        r'^\s*（.*?）\s*$',           # 纯括号行（分镜/画面/音效）
        r'^\s*【.*?】\s*$',           # 纯方括号行（画面指导）
        r'^\s*\(.*?\)\s*$',           # 纯英文括号行
        r'^\s*（.*',                  # 开头带括号的行（未闭合）
        r'^\s*标题[：:]',             # 标题行
        r'^\s*文案[（(]',             # 文案标注行
        r'^\s*（情绪.*',              # 情绪标注
        r'^\s*（第[一二三四五六]部分.*',  # 部分标注
        r'^\s*（使用.*结构.*',         # 结构标注
        r'^\s*（结尾.*',              # 结尾标注
        r'^\s*P[（(]观点[）)]',        # PREP结构标注
        r'^\s*R[（(]理由[）)]',
        r'^\s*E[（(]案例[）)]',
        r'^\s*F[（(]事实[）)]',        # FIRE结构标注
        r'^\s*I[（(]解读[）)]',
        r'^\s*D[（(]差异[）)]',
        r'^\s*【错误认知',            # 对比结构标注
        r'^\s*【正确认知',
        r'^\s*【风险',
        r'^\s*【利益',
        r'^\s*画面[：:]',              # 画面指导
        r'^\s*（画面[：:]',            # 括号画面
        r'^\s*（.*画面.*）',           # 含画面的括号
        r'^\s*（.*音效.*）',
        r'^\s*（.*特效.*）',
        r'^\s*（.*字幕.*）',
        r'^\s*（.*BGM.*）',
        r'^\s*（.*音乐.*）',
    ]

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # 跳过脚本化行
        skip = False
        for pattern in skip_patterns:
            if re.match(pattern, line):
                skip = True
                break
        if skip:
            continue

        # 移除行内的括号内容（但保留括号外的文字）
        line = re.sub(r'（[^）]*）', '', line)  # 中文括号
        line = re.sub(r'\([^)]*\)', '', line)  # 英文括号
        line = re.sub(r'【[^】]*】', '', line)  # 方括号
        line = re.sub(r'\*\*', '', line)       # 加粗标记
        # 移除结构标记前缀（P:、R:、E:、F:、I:、D:）及冒号
        line = re.sub(r'^[PREFID][：:\s]+', '', line)

        line = line.strip()
        if line and len(line) > 3:
            result_lines.append(line)

    result = '\n\n'.join(result_lines)
    result = re.sub(r'\n{3,}', '\n\n', result)
    return result.strip()

def ai_optimize_rewrite_text(title, rewrite_text):
    """
    调用 OpenClaw Gateway 的 AI 模型，将视频脚本优化为高质量图文内容。
    失败时回退到 clean_rewrite_text() 正则清洗。
    """
    if not AI_OPTIMIZE_ENABLED or not rewrite_text:
        return clean_rewrite_text(rewrite_text)

    import urllib.request
    url = f"{OPENCLAW_GATEWAY}/v1/chat/completions"
    payload = json.dumps({
        "model": OPENCLAW_MODEL,
        "messages": [
            {"role": "system", "content": AI_OPTIMIZE_PROMPT},
            {"role": "user", "content": f"原标题：{title or '未知'}\n\n原始脚本内容：\n{rewrite_text}"}
        ],
        "temperature": 0.7,
        "max_tokens": 1500
    }).encode('utf-8')

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {OPENCLAW_TOKEN}"
    }

    try:
        log(f"AI optimizing: {str(title)[:40]}...", "AI")
        req = urllib.request.Request(url, data=payload, headers=headers)
        with urllib.request.urlopen(req, timeout=AI_OPTIMIZE_TIMEOUT) as r:
            data = json.loads(r.read().decode('utf-8'))

        # 解析 OpenAI 格式响应
        content = ""
        if 'choices' in data and data['choices']:
            msg = data['choices'][0].get('message', {})
            content = msg.get('content', '').strip()

        if content and len(content) >= 50:
            # 清理 AI 可能输出的多余标记
            content = re.sub(r'^标题[：:].+\n?', '', content)  # 去掉标题行
            content = content.strip()
            log(f"AI optimized OK: {len(content)} chars", "AI")
            return content
        else:
            log(f"AI output too short ({len(content)} chars), fallback to regex", "AI")
            return clean_rewrite_text(rewrite_text)

    except Exception as e:
        log(f"AI optimize failed: {e}, fallback to regex", "AI")
        return clean_rewrite_text(rewrite_text)

def is_content_safe(title, rewrite_text):
    """检查内容是否安全，返回 (safe: bool, reason: str)"""
    text_to_check = (title or '') + ' ' + (rewrite_text or '')
    # 1. 金融违规敏感词检查
    for word in FINANCE_BANNED_WORDS:
        if word in text_to_check:
            return False, f"finance_banned|包含金融违规词: {word}"
    # 2. 内容安全高危词检查
    for word in CONTENT_WARNING_WORDS:
        if word in text_to_check:
            return False, f"content_warning|包含安全风险词: {word}"
    # 3. 排除关键词检查（同时检查标题和内容）
    for word in EXCLUDE_KEYWORDS:
        if word in text_to_check:
            return False, f"off_topic|包含排除词: {word}"
    return True, ""

def clean_title_for_publish(raw_title):
    """清理发布标题：去掉#号及后面的标签文字，截断到合适长度"""
    if not raw_title:
        return raw_title
    # 去掉 # 及后面的所有标签文字（如 #股票 #量化交易）
    title = raw_title.split('#')[0].strip()
    # 去掉末尾多余空格/标点
    title = title.rstrip(' ，。！？、;:')
    return title if title else raw_title


def extract_rewrite_title(rewrite_text):
    """从 rewrite_text 中提取「标题：」行作为封面标题（内容关联）"""
    if not rewrite_text:
        return None
    for line in rewrite_text.split('\n'):
        line = line.strip()
        if line.startswith('标题：') or line.startswith('**标题：'):
            # 去掉 ** 标记
            title = line.lstrip('*').replace('标题：', '').strip()
            # 去掉开头的 emoji 或符号
            import re
            title = re.sub(r'^[\U0001F300-\U0001F9FF\U00010000-\U0001FFFF][\s\-]*', '', title)
            return clean_title_for_publish(title[:40]) if title else None
    return None

# ─── Qenda AI 封面生成 ───────────────────────────────────────
QENDA_API_KEY = 'sk-b31b4c1441fd8c11d6f2f1535b1b37d5394009902df95ae7'
QENDA_BASE = 'https://api.ai6700.com/api'
QENDA_HEADERS = {'Authorization': 'Bearer ' + QENDA_API_KEY, 'Content-Type': 'application/json'}

def _qenda_submit(prompt, params=None):
    import urllib.request
    payload = json.dumps({
        'model': 'wan2.7-image',
        'prompt': prompt,
        'params': params or {'quality': 'standard', 'size': '9:16'}
    }).encode()
    req = urllib.request.Request(QENDA_BASE + '/v1/media/generate', data=payload, headers=QENDA_HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        result = json.loads(r.read())
    if result.get('code') != 200:
        return None
    return result['data']['task_id']

def _qenda_download(url, save_path):
    import urllib.request
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=30) as r:
        with open(save_path, 'wb') as f:
            f.write(r.read())

def _qenda_generate_cover(cover_title, item_id):
    """调用 Qenda AI 生成封面图，返回本地路径（同步等待，最长120s）"""
    import re
    clean = re.sub(r'[\U0001F300-\U0001F9FF\U00010000-\U0001FFFF]', '', (cover_title or '')[:40]).strip()
    if not clean:
        clean = 'AI量化'
    prompt = (
        f'抖音视频封面，标题文字「{clean}」，'
        f'深色科技感背景配渐变光效，左上角标注「AI量化」，'
        f'整体氛围专业权威，适合金融科技主题，9:16竖版，4K高清'
    )
    out_dir = Path(UPLOADS_DIR) / f'cover_{item_id}'
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / 'cover.jpg'

    task_id = _qenda_submit(prompt)
    if not task_id:
        log(f'QENDA submit failed for item {item_id}', 'WARN')
        return ''
    log(f'QENDA task {task_id} submitted, polling...', 'COVER')

    # 轮询（最多120s，每5s查一次）
    import urllib.request, time as _time
    for _ in range(24):
        _time.sleep(5)
        try:
            req = urllib.request.Request(QENDA_BASE + '/v1/skills/task-status?task_id=' + str(task_id),
                                         headers=QENDA_HEADERS)
            with urllib.request.urlopen(req, timeout=10) as r:
                data = json.loads(r.read())
            state = data.get('state') or data.get('status', '')
            if state in ('success', 'completed'):
                url = data.get('result_url', '')
                if url:
                    _qenda_download(url, str(out_path))
                    log(f'QENDA cover saved: {out_path}', 'COVER')
                    return str(out_path)
            if state in ('failed', 'error'):
                break
        except Exception as e:
            log(f'QENDA poll error: {e}', 'WARN')

    log(f'QENDA cover timeout for item {item_id}', 'WARN')
    return ''


def ensure_cover_image(item_id, title, rewrite_text=None):
    """封面优先级：1) item专属封面  2) Qenda AI 生成  3) 通用封面（uploads根目录）  4) 空"""
    d = Path(UPLOADS_DIR)

    # 1. 优先查找item专属封面目录
    item_dir = d / f'cover_{item_id}'
    if item_dir.exists():
        existing = list(item_dir.glob('*.jpg')) + list(item_dir.glob('*.png'))
        if existing:
            log(f'Using item-specific cover: {existing[0].name}', 'COVER')
            return str(existing[0])

    # 2. Qenda AI 生成专属封面
    cover_title = extract_rewrite_title(rewrite_text) if rewrite_text else None
    if not cover_title:
        cover_title = (title or '')[:30].replace('#', ' ').strip()
    log(f'Generating QENDA cover for: {cover_title[:40]}...', 'COVER')
    cover = _qenda_generate_cover(cover_title, item_id)
    if cover and os.path.exists(cover):
        return cover

    # 3. 回退：通用封面
    existing = list(d.glob('*.jpg')) + list(d.glob('*.png'))
    if existing:
        log(f'Using generic cover: {existing[0].name}', 'COVER')
        return str(existing[0])

    return ''

def run_npx(args, timeout=120):
    """Run npx command (for rednote CLI)."""
    if DRY_RUN:
        log(f"[DRY] npx {' '.join(args)}")
        return 0, "dry ok", ""
    cmd = ["npx", "-y"] + args
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout)
        stdout = r.stdout.decode("utf-8", errors="replace")
        stderr = r.stderr.decode("utf-8", errors="replace")
        return r.returncode, stdout, stderr
    except subprocess.TimeoutExpired:
        return 1, "", "Timeout"

async def publish_xhs_image(item):
    """Publish image post to Xiaohongshu using the robust direct CDP script."""
    log(f"Publishing XHS image: {item['title'][:40]}...", "XHS")

    # ─── 内容安全检查 ───
    safe, reason = is_content_safe(item['title'], item['rewrite_text'])
    if not safe:
        log(f"XHS content unsafe, skipping: {reason}", "SAFE")
        return False

    text = ai_optimize_rewrite_text(item['title'], item["rewrite_text"]) or ""
    title = clean_title_for_publish((item["title"] or "AI Insights"))[:40]
    
    # Get or generate cover image
    img = find_image()
    if not img:
        img = ensure_cover_image(item['id'], title, item['rewrite_text'])
    if not img or not os.path.exists(img):
        log("No image available for XHS", "WARN")
        return False
    
    # Use the robust direct-CDP publish script
    tags = random.sample(XHS_TAGS, min(3, len(XHS_TAGS)))
    args = [
        XHS_PUBLISH_SCRIPT,
        "--title", title,
        "--content", text[:500].replace(chr(10), " ")[:500],
        "--image", img,
        "--publish"
    ]
    for tag in tags:
        args.extend(["--tag", tag])
    
    log(f"XHS: {XHS_PUBLISH_SCRIPT} --title \"{title}\"", "XHS")
    code, out, err = run_node(XHS_WORKDIR, XHS_PUBLISH_SCRIPT, args, timeout=120)
    
    # Parse JSON output from stdout
    try:
        result = json.loads(out.strip())
        if result.get("ok"):
            log(f"XHS published OK: {result.get('message','')}", "OK")
            return True
        log(f"XHS failed: {result.get('error', err[:200])}", "FAIL")
        return False
    except json.JSONDecodeError:
        if code == 0 or "Published successfully" in out:
            log("XHS published OK", "OK")
            return True
        log(f"XHS failed (code={code}): {err[:200] or out[:200]}", "FAIL")
        return False

MAX_RETRIES = 2
RETRY_DELAY = 5

def run_node_with_retry(cwd, script, args, timeout=120):
    """Run node command with retry logic for timeouts."""
    for attempt in range(MAX_RETRIES + 1):
        if DRY_RUN:
            log(f"[DRY] node {script} {' '.join(args)}")
            return 0, "dry ok", ""
        
        cmd = ["node", script] + args
        try:
            r = subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=timeout)
            stdout = r.stdout.decode("utf-8", errors="replace")
            stderr = r.stderr.decode("utf-8", errors="replace")
            
            if r.returncode == 0:
                return r.returncode, stdout, stderr
            
            # Check for timeout error
            if "timeout" in stderr.lower() or "TimeoutExpired" in stderr:
                log(f"Timeout on attempt {attempt + 1}, retrying...", "RETRY")
                if attempt < MAX_RETRIES:
                    time.sleep(RETRY_DELAY)
                    continue
            
            return r.returncode, stdout, stderr
            
        except subprocess.TimeoutExpired:
            log(f"Timeout on attempt {attempt + 1}, retrying...", "RETRY")
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY)
                continue
            return 1, "", f"Timeout after {MAX_RETRIES + 1} attempts"
    
    return 1, "", "Max retries exceeded"

async def publish_article(item):
    log(f"Publishing article: {item['title'][:40]}...", "ARTICLE")
    text = ai_optimize_rewrite_text(item['title'], item["rewrite_text"])
    title = clean_title_for_publish((item["title"] or "AI Rewrite"))[:50]
    article = {"title": title, "subtitle": text[:120].replace(chr(10)," ")[:150],
               "content": text.strip(), "music": random.choice(MUSIC_OPTIONS),
               "tags": random.sample(CONTENT_TAGS, min(3, len(CONTENT_TAGS)))}
    
    # 优先使用当前 item 的专属封面
    img = ensure_cover_image(item['id'], title, item['rewrite_text'])
    if not img or not os.path.exists(img):
        img = find_image()
    if img and os.path.exists(img): 
        article["imagePath"] = img
    
    os.makedirs(CREATOR_OUTPUT, exist_ok=True)
    p = os.path.join(CREATOR_OUTPUT, f"article_{item['id']}.json")
    with open(p, "w", encoding="utf-8") as f: json.dump(article, f, ensure_ascii=False, indent=2)
    if not img: log("No cover image, using default", "WARN")
    log(f"Calling article:publish {p}", "ARTICLE")
    code, out, err = run_node_with_retry(CREATOR_TOOLS_DIR, "src/publish-douyin-article.mjs", [p], timeout=240)
    if code == 0:
        log("Article published OK", "OK"); mark_pub(item["id"], "article"); return True
    log(f"Article failed: {err[:200]}", "FAIL"); mark_fail(item["id"], err); return False

# [已废弃] 卡片式长图文函数已删除
# 抖音长图文=文章模式，使用 publish-douyin-article.mjs

async def publish_imagetext(item):
    """发布抖音长图文（文章模式）：标题+摘要+长正文+头图+配乐+话题"""
    log(f"Publishing 长图文(article): {item['title'][:40]}...", "LONG")

    # ─── 内容安全检查 ───
    safe, reason = is_content_safe(item['title'], item['rewrite_text'])
    if not safe:
        log(f"Content unsafe, skipping: {reason}", "SAFE")
        mark_fail(item['id'], f"content_blocked: {reason}")
        return False

    title = clean_title_for_publish((item['title'] or "AI量化干货"))[:30]

    # ─── AI优化正文（长图文正文最多8000字，不要截断） ───
    text = ai_optimize_rewrite_text(item['title'], item['rewrite_text']) or ""
    if not text:
        text = clean_rewrite_text(item['rewrite_text']) or ""
    if not text:
        log("No content text, skipping", "WARN")
        mark_fail(item['id'], "no_content")
        return False

    # 生成摘要（取正文前30字）
    subtitle = text.replace(chr(10), " ")[:30]

    # 确保封面图（头图）
    cover = ensure_cover_image(item['id'], title, item['rewrite_text'])
    if not cover or not os.path.exists(cover):
        d = Path(UPLOADS_DIR)
        if d.exists():
            covers = list(d.glob("**/*.jpg")) + list(d.glob("**/*.png"))
            cover = str(covers[0]) if covers else ""
    if not cover:
        log("No cover image for 长图文, skipping", "WARN")
        mark_fail(item['id'], "no_cover")
        return False

    # 话题标签
    tags = random.sample(CONTENT_TAGS, min(3, len(CONTENT_TAGS)))

    # 构建文章JSON（长图文格式）
    article = {
        "title": title,
        "subtitle": subtitle,
        "content": text[:8000],
        "imagePath": cover,
        "music": random.choice(MUSIC_OPTIONS),
        "tags": tags
    }
    os.makedirs(CREATOR_OUTPUT, exist_ok=True)
    p = os.path.join(CREATOR_OUTPUT, f"article_{item['id']}.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(article, f, ensure_ascii=False, indent=2)

    log(f"Calling article:publish {p} (content={len(text)} chars)", "LONG")
    code, out, err = run_node_with_retry(CREATOR_TOOLS_DIR, "src/publish-douyin-article.mjs", [p], timeout=240)
    if code == 0:
        log("长图文 published OK", "OK")
        mark_pub(item["id"], "imagetext")
        return True
    log(f"长图文 failed: {err[:200]}", "FAIL")
    return False

def get_latest_published_title():
    """Get title and publish time of latest published article for comment export."""
    try:
        conn = sqlite3.connect(AGENT_DB_PATH)
        c = conn.cursor()
        c.execute("SELECT title, publish_time FROM monitor_items WHERE article_published=1 ORDER BY publish_time DESC LIMIT 1")
        r = c.fetchone()
        conn.close()
        if r and r[0]:
            return r[0], r[1] or ""
        return "", ""
    except Exception:
        return "", ""

async def export_comments():
    log("Exporting unreplied comments...", "EXPORT")
    title, pub_time = get_latest_published_title()
    if not title:
        log("No published articles found, skip comment export", "WARN")
        return None
    # Clean title for search (remove hashtags)
    clean = title.split("#")[0].strip()[:20]
    log(f"Exporting comments for: {clean}", "EXPORT")
    os.makedirs(CREATOR_OUTPUT, exist_ok=True)
    p = os.path.join(CREATOR_OUTPUT, "unreplied-comments.json")
    # Use publish time as additional disambiguation if available
    args = ["--out", p, "--limit", "50", clean]
    if pub_time:
        # Format: "发布于2026年04月21日 18:47" to match what the script displays
        try:
            dt = time.strptime(pub_time[:19], "%Y-%m-%dT%H:%M:%S")
            pub_label = f"发布于{dt.tm_year}年{dt.tm_mon:02d}月{dt.tm_mday:02d}日 {dt.tm_hour:02d}:{dt.tm_min:02d}"
            args.extend(["--publish-text", pub_label])
        except:
            pass  # Skip if time parsing fails
    code, out, err = run_node_with_retry(CREATOR_TOOLS_DIR, "src/export-douyin-comments.mjs",
                              args, timeout=300)
    if code == 0 and os.path.exists(p):
        log(f"Comments exported: {p}", "OK"); return p
    log(f"Export failed: {err[:200]}", "FAIL"); return None

REPLY_TEMPLATES = {
    "q": ["@{u} Thanks for asking! Check the video for details.",
          "@{u} Good question! Will cover in next video."],
    "t": ["@{u} Thanks for the support! Means a lot!",
          "@{u} Glad it helped! Keep learning!"],
    "n": ["@{u} Thanks for the feedback! Every situation differs.",
          "@{u} Appreciate the input! Happy to discuss."],
    "f": ["@{u} Thanks for following! Ask anytime!",
          "@{u} Welcome! More content coming soon!"],
    "d": ["@{u} Totally agree!", "@{u} Great point!", "@{u} Thanks for sharing!", "@{u} Well said!"],
}

def gen_reply(text, username):
    t = text.lower()
    if any(q in text for q in ["how","what","why","when","can i","is it","?","怎么","如何","请问","教程"]):
        return random.choice(REPLY_TEMPLATES["q"]).format(u=username)
    if any(w in t for w in ["thank","thanks","great","helpful","useful","love it","帮了我","有用"]):
        return random.choice(REPLY_TEMPLATES["t"]).format(u=username)
    if any(w in t for w in ["bad","wrong","fake","lie","terrible","垃圾","骗人","假的"]):
        return random.choice(REPLY_TEMPLATES["n"]).format(u=username)
    if any(w in t for w in ["follow","followers","follow me","粉丝","关注","互"]):
        return random.choice(REPLY_TEMPLATES["f"]).format(u=username)
    return random.choice(REPLY_TEMPLATES["d"]).format(u=username)

async def build_reply_plan(cf):
    log("Building reply plan...", "REPLY")
    with open(cf, "r", encoding="utf-8") as f:
        data = json.load(f)
    comments = data if isinstance(data, list) else data.get("comments", [])
    if not comments:
        log("No comments", "INFO"); return None
    plan = [{"id": f"r{i+1}", "username": c.get("username",f"U{i+1}"),
             "text": str(c.get("text",""))[:200], "reply": gen_reply(str(c.get("text","")[:200]), c.get("username",f"U{i+1}")),
             "signature": c.get("signature","")}
            for i,c in enumerate(comments[:50]) if c.get("text")]
    p = os.path.join(CREATOR_OUTPUT, "auto-reply-plan.json")
    with open(p, "w", encoding="utf-8") as f: json.dump({"comments": plan}, f, ensure_ascii=False, indent=2)
    log(f"Generated {len(plan)} reply plans", "OK"); return p

async def reply_comments(plan_file):
    log("Executing batch reply...", "REPLY")
    out_path = os.path.join(CREATOR_OUTPUT, "reply-result.json")
    # Note: reply requires logged-in browser, remove --headless
    code, out, err = run_node_with_retry(CREATOR_TOOLS_DIR, "src/reply-douyin-comments.mjs",
                              ["--limit", "20", "--keep-open",
                               "--out", out_path, "--timeout", "600000",
                               "--", plan_file], timeout=600)
    if code == 0:
        log("Replies done!", "OK"); return True
    log(f"Reply issue: {err[:200]}", "WARN"); return False

def import_comments(cf):
    if DRY_RUN:
        log(f"[DRY] import_comments({cf})", "DRY"); return
    try:
        with open(cf, "r", encoding="utf-8") as f:
            data = json.load(f)
        comments = data if isinstance(data, list) else data.get("comments", [])
        if not comments: return
        conn = sqlite3.connect(AGENT_DB_PATH)
        c = conn.cursor()
        for comment in comments[:100]:
            try:
                c.execute("INSERT OR IGNORE INTO comments (item_id,username,text,reply_status) VALUES (?,?,?,'pending')",
                          (comment.get("item_id") or 0, str(comment.get("username",""))[:50], str(comment.get("text",""))[:500]))
            except: pass
        conn.commit(); conn.close()
        log(f"Imported {len(comments)} comments into DB", "IMPORT")
    except Exception as e:
        log(f"Import failed: {e}", "FAIL")

async def run():
    log("=" * 55, "START")
    log("Douyin + XHS Full Auto Pipeline START", "START")
    log("=" * 55, "START")
    a_ok = i_ok = x_ok = r_ok = 0

    # 检查发布频率
    can_pub, skip_reason = can_publish_now()
    if not can_pub:
        log(f"跳过本次发布（原因：{skip_reason}）", "SKIP")
        items = []
    else:
        items = get_items()

    if not items:
        log("No items to publish. Make sure douyin-agent has rewritten content.", "WARN")
        log("Visit http://localhost:5173 to create monitor tasks and run AI rewrite.", "WARN")
    else:
        log(f"Found {len(items)} items ready for publishing", "FOUND")
        for item in items:
            log(f"Item id={item['id']} score={item['rank_score']}", "ITEM")
            log(f"  title: {str(item['title'])[:50]}", "ITEM")
            log(f"  rewrite ({len(item['rewrite_text'])} chars): {str(item['rewrite_text'])[:60]}...", "ITEM")

            # ─── 发布前内容安全检查 ───
            safe, reason = is_content_safe(item['title'], item['rewrite_text'])
            if not safe:
                log(f"Content unsafe, skipping item {item['id']}: {reason}", "SAFE")
                mark_fail(item['id'], f"content_blocked: {reason}")
                continue
            # 只发图文（图文 > 纯文章），避免重复
            # 优先发布抖音图文，失败则尝试文章
            published = False
            if await publish_imagetext(item):
                i_ok += 1; published = True
                time.sleep(5)  # 发完等5秒再发小红书
            else:
                log("Imagetext failed, trying article...", "FALLBACK")
                if await publish_article(item):
                    a_ok += 1; published = True
                    time.sleep(5)
            # 小红书已封禁，暂时跳过
            # if published and await publish_xhs_image(item):
            #     x_ok += 1
            # 发完1条后停住（频率控制）
            if published:
                log(f"已发布1条，停止（下次需等{MIN_PUBLISH_INTERVAL_H}h）", "RATE")
                break
            time.sleep(5)
    cf = await export_comments()
    if cf:
        import_comments(cf)
        pf = await build_reply_plan(cf)
        if pf and await reply_comments(pf): r_ok = 20
    log("=" * 55, "DONE")
    log(f"DONE! Douyin: Article={a_ok} Image={i_ok} | XHS={x_ok} | Replies={r_ok}", "DONE")
    log("=" * 55, "DONE")

if __name__ == "__main__":
    asyncio.run(run())