# -*- coding: utf-8 -*-
"""
Clean, Victorian-styled inline SVG causal diagrams for 《维多利亚 3 · 系统图谱与速查典》.
"""
from html import escape


def _box(x, y, w, h, title, sub, fill, stroke="#1b2432", jump=""):
    cls = ' class="svg-jump"' if jump else ""
    attr = f' data-jump="{escape(jump)}" style="cursor:pointer"' if jump else ""
    return (
        f'<g{cls}{attr}>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
        f'<text x="{x + w/2}" y="{y + h/2 - 5}" text-anchor="middle" font-size="13" font-weight="700" fill="#1b2432">{escape(title)}</text>'
        f'<text x="{x + w/2}" y="{y + h/2 + 13}" text-anchor="middle" font-size="11" fill="#465569">{escape(sub)}</text>'
        f'</g>'
    )


def _arrow(x1, y1, x2, y2, label=""):
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2 - 5
    lbl = f'<text x="{mx}" y="{my}" text-anchor="middle" font-size="10.5" font-weight="600" fill="#6b563c">{escape(label)}</text>' if label else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#8c6d46" stroke-width="1.8" marker-end="url(#vic-arr)"/>{lbl}'


def _wrap_svg(w, h, caption, inner):
    return f'''<figure class="diagram-card">
  <figcaption class="diagram-head">
    <span>机制流转图 · 点击节点跳转对应小节</span>
    <strong>{escape(caption)}</strong>
  </figcaption>
  <div class="diagram-scroll">
    <svg viewBox="0 0 {w} {h}" width="100%" style="max-width:{w}px;height:auto;display:block;margin:0 auto" role="img" aria-label="{escape(caption)}">
      <defs>
        <marker id="vic-arr" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
          <path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="#8c6d46"/>
        </marker>
      </defs>
      {inner}
    </svg>
  </div>
</figure>'''


def build_home_svg():
    inner = "".join([
        _box(20, 25, 200, 74, "① 人口与收支账本", "工资 / 受抚养年薪 / 消费包1-99", "#e6f2f0", "#1d6b6e", ""),
        _box(260, 25, 200, 74, "② 工资与雇佣引擎", "±10%调薪 / 10%比例锁 / 满意度", "#fdf0dc", "#b06c1d", ""),
        _box(500, 25, 200, 74, "③ 世界市场与贸易", "MAPI / 枢纽 / 1.15海峡与海盗", "#fdf0dc", "#b06c1d", ""),
        _box(740, 25, 200, 74, "④ 所有权、公司与财政", "庄园金融区 / 繁荣100 / 信用破产", "#f7ece0", "#8c5a2b", ""),
        _box(20, 155, 200, 74, "⑤ 政治、运动与立法", "20%强权 / 41运动 / 立法三阶段", "#fae8eb", "#9b2c3d", ""),
        _box(260, 155, 200, 74, "⑥ 人物意识形态几率", "基础+顺逆法 +1000运动压 +声望", "#fae8eb", "#9b2c3d", ""),
        _box(500, 155, 200, 74, "⑦ 外交基础、态度与条约", "6档利益 / 14态度 / 36条款续签", "#e6eef8", "#1f4e8c", ""),
        _box(740, 155, 200, 74, "⑧ 陆海军事与事件日志", "1.15独立舰船 / 0-100厌战 / 2918日志", "#e8edf2", "#3d5467", ""),
        _arrow(220, 62, 258, 62, "资格/SoL"),
        _arrow(460, 62, 498, 62, "产销/买单"),
        _arrow(700, 62, 738, 62, "利润/GDP"),
        _arrow(120, 99, 120, 153, "财富→政力"),
        _arrow(220, 192, 258, 192, "+1000压力"),
        _arrow(460, 192, 498, 192, "游说/法律"),
        _arrow(700, 192, 738, 192, "威慑/战争"),
        _arrow(360, 155, 360, 101, "政策/法律"),
    ])
    return f'''<svg viewBox="0 0 960 255" width="100%" style="max-width:960px;height:auto;display:block;margin:0 auto" role="img" aria-label="维多利亚3核心系统因果流转全图">
      <defs>
        <marker id="vic-arr" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
          <path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="#8c6d46"/>
        </marker>
      </defs>
      {inner}
    </svg>'''


CHAPTER_DIAGRAMS = {
    "ch01": lambda: _wrap_svg(860, 190, "Pop 收支账本与财富升降闭环", "".join([
        _box(16, 20, 185, 62, "人口切分 W + D", "默认25%劳 / 75%受抚养", "#e6f2f0", "#1d6b6e", "#pop-composition"),
        _box(236, 20, 195, 62, "五大周收入来源", "工资+受抚养/52+分红+福利+自给", "#fdf0dc", "#b06c1d", "#pop-income-ledger"),
        _box(236, 108, 195, 62, "消费包 + 五类税", "(W+0.5D)/1万 × 市场价 + 税", "#fae8eb", "#9b2c3d", "#pop-expense-ledger"),
        _box(468, 64, 175, 64, "收支比检定", "≥102%升 / <98%降(×5)", "#f7ece0", "#8c5a2b", "#wealth-sol-growth"),
        _box(676, 64, 168, 64, "SoL → 增长与政治", "峰SoL15 / 政力 / 激进", "#e6eef8", "#1f4e8c", "#wealth-sol-growth"),
        _arrow(201, 45, 234, 45, ""),
        _arrow(201, 66, 234, 134, "消费单位"),
        _arrow(431, 51, 466, 86, "收入"),
        _arrow(431, 139, 466, 106, "支出"),
        _arrow(643, 96, 674, 96, "财富±1"),
    ])),
    "ch02": lambda: _wrap_svg(860, 180, "建筑调薪、职业比例锁与工作满意度闭环", "".join([
        _box(16, 56, 180, 66, "国家基准工资", "已整合私营均薪(含自给150)", "#e6f2f0", "#1d6b6e", "#normal-wage"),
        _box(232, 20, 195, 62, "建筑利润与目标SoL", "≥20%涨 / ≤10%降 / 0.67×SoL", "#fdf0dc", "#b06c1d", "#wage-adjustment"),
        _box(232, 102, 195, 62, "工作满意度公式", "-130 +1000买得起 -高资格", "#fae8eb", "#9b2c3d", "#job-satisfaction"),
        _box(466, 56, 185, 66, "雇佣队列与锁死检定", "1-10%速 / 10%比例锁 / +10%挖", "#f7ece0", "#8c5a2b", "#hiring-engine"),
        _box(684, 56, 160, 66, "实际就业与迁移", "求职者跳槽 / 州际移民", "#e6eef8", "#1f4e8c", "#job-satisfaction"),
        _arrow(196, 80, 230, 52, "锚点"),
        _arrow(196, 98, 230, 132, "对比"),
        _arrow(427, 52, 464, 80, "±10%薪"),
        _arrow(427, 132, 464, 98, "求职意愿"),
        _arrow(651, 89, 682, 89, ""),
    ])),
    "ch03": lambda: _wrap_svg(860, 150, "本地定价 → 贸易中心与利润分配 → 世界市场与海峡航线", "".join([
        _box(16, 42, 185, 66, "买卖单、MAPI与短缺", "±75%价 / <0.5触发-50%~-75%", "#fdf0dc", "#b06c1d", "#price-shortage"),
        _box(236, 42, 190, 66, "垄断溢价与市场枢纽", "垄断最高+20% / 最多4枢纽", "#e6f2f0", "#1d6b6e", "#world-market-trade"),
        _box(460, 42, 185, 66, "贸易优势与利润分配", "价格乘数 / 港口关税海峡分账", "#e6eef8", "#1f4e8c", "#world-market-trade"),
        _box(678, 42, 166, 66, "海上航线、海峡与海盗", "两岸×2税 / 偏好折减 / 劫25%", "#fae8eb", "#9b2c3d", "#straits-piracy"),
        _arrow(201, 75, 234, 75, ""),
        _arrow(426, 75, 458, 75, ""),
        _arrow(645, 75, 676, 75, ""),
    ])),
    "ch04": lambda: _wrap_svg(860, 150, "利润瀑布流、再投资、建筑吞吐与信用循环", "".join([
        _box(16, 42, 190, 66, "庄园 / 金融区 / 公司", "私有化£250 / 国有化£500", "#fdf0dc", "#b06c1d", "#ownership-privatization"),
        _box(242, 42, 190, 66, "储备、分红与再投资", "存25-50% / 资本家30%入池", "#e6f2f0", "#1d6b6e", "#profit-flow"),
        _box(468, 42, 185, 66, "建筑吞吐与名贵投入", "规模+1%/级 / 名贵最高+20%", "#f7ece0", "#8c5a2b", "#building-throughput"),
        _box(686, 42, 158, 66, "信用上限与破产", "10万+0.5GDP+储备", "#fae8eb", "#9b2c3d", "#credit-bankruptcy"),
        _arrow(206, 75, 240, 75, ""),
        _arrow(432, 75, 466, 75, ""),
        _arrow(653, 75, 684, 75, ""),
    ])),
    "ch05": lambda: _wrap_svg(860, 150, "利益集团、常驻政治运动与三阶段立法", "".join([
        _box(16, 42, 185, 66, "利益集团 Clout", ">20%强权×2 / <5%边缘×0.5", "#fae8eb", "#9b2c3d", "#ig-thresholds"),
        _box(236, 42, 195, 66, "常驻政治运动 (41种)", "34%口+33%军+33%富 / 75%内战", "#fdf0dc", "#b06c1d", "#movements-civilwar"),
        _box(466, 42, 185, 66, "立法三阶段检定", "中立0.5× / 愤怒1.5×停滞", "#e6eef8", "#1f4e8c", "#law-enactment"),
        _box(684, 42, 160, 66, "法律生效与记忆", "60月满意度 / 730天冷却", "#e6f2f0", "#1d6b6e", "#law-enactment"),
        _arrow(201, 75, 234, 75, "≥10%施压"),
        _arrow(431, 75, 464, 75, "≥25%激进"),
        _arrow(651, 75, 682, 75, ""),
    ])),
    "ch06": lambda: _wrap_svg(860, 190, "人物意识形态三轨权重合成流程 (1.15.3)", "".join([
        _box(16, 20, 215, 58, "① 基础脚本权重", "Base(50-300) ± 顺逆法律 ± 满意度", "#fdf0dc", "#b06c1d", "#script-weight-breakdown"),
        _box(16, 98, 215, 58, "② 政治运动压力 (核爆)", "+1,000 × 施压运动压力占比", "#fae8eb", "#9b2c3d", "#movement-pressure"),
        _box(276, 18, 225, 62, "③ 潜在继任者声望 (仅IG领袖)", "+1.0 × 声望 × 职位权 × 历史2.0", "#e6eef8", "#1f4e8c", "#movement-pressure"),
        _box(276, 100, 225, 62, "路径锁定与修正乘数", "已选路线×0.1 / 煽动者禁温和", "#e6f2f0", "#1d6b6e", "#ideology-formula"),
        _box(556, 56, 286, 68, "最终概率 P(i) = W(i) / ΣW", "加总三轨权重归一化抽取（空池回退温和）", "#f7ece0", "#8c5a2b", "#ideology-formula"),
        _arrow(231, 49, 274, 120, ""),
        _arrow(231, 127, 554, 96, "直接加权"),
        _arrow(501, 49, 554, 82, "领袖换届"),
        _arrow(501, 131, 554, 102, ""),
    ])),
    "ch07": lambda: _wrap_svg(860, 190, "外交基础、AI 态度、常规行动与条约机制全链", "".join([
        _box(16, 20, 200, 60, "地位、影响力与 6 档利益", "2级博弈投资 / 3级同盟 / 5级-20%恶名", "#e6eef8", "#1f4e8c", "#diplo-capacity-interests"),
        _box(16, 104, 200, 60, "7 档关系与 14 种 AI 态度", "-100~+100 / 外交诱因驱动态度切换", "#fdf0dc", "#b06c1d", "#relations-attitudes"),
        _box(258, 20, 205, 60, "常规行动、义务与游说团", "宿敌产影响力 / 禁运-100 / 游说±50%费", "#e6f2f0", "#1d6b6e", "#diplo-actions-lobbies"),
        _box(258, 104, 205, 60, "条约底分与 36 项条款", "静态底分 + 固有/上下文 + 15年/50年", "#f7ece0", "#8c5a2b", "#treaty-mechanics"),
        _box(510, 60, 332, 68, "1 / 10(50%) / 30(100%) 判定与续签", "到期延续但行退出效果；10条续签锁死；海军威胁施压", "#fae8eb", "#9b2c3d", "#renegotiation-renewal"),
        _arrow(216, 50, 256, 50, "权限"),
        _arrow(216, 134, 256, 134, "底分"),
        _arrow(463, 50, 508, 86, "游说/义务"),
        _arrow(463, 134, 508, 104, "总分"),
    ])),
    "ch08": lambda: _wrap_svg(860, 150, "国家集团、博弈三阶段与恶名体系", "".join([
        _box(16, 42, 190, 66, "国家集团与杠杆", "净杠杆200邀群 / 1.2×威望夺权", "#e6eef8", "#1f4e8c", "#power-blocs"),
        _box(242, 42, 190, 66, "外交博弈 0-21-80-100", "信心+胆量<0退让 / 退还75%恶名", "#fae8eb", "#9b2c3d", "#diplomatic-plays-infamy"),
        _box(468, 42, 185, 66, "1.15 双指标恶名", "人口+GDP软上限10 / 首都×2", "#fdf0dc", "#b06c1d", "#diplomatic-plays-infamy"),
        _box(686, 42, 158, 66, "属国自由渴望", "≥75自治 / ≥90独立", "#e6f2f0", "#1d6b6e", "#power-blocs"),
        _arrow(206, 75, 240, 75, ""),
        _arrow(432, 75, 466, 75, ""),
        _arrow(653, 75, 684, 75, ""),
    ])),
    "ch09": lambda: _wrap_svg(860, 150, "陆军作战、1.15 海军舰船与 0–100 战争支持度", "".join([
        _box(16, 42, 190, 66, "陆军 CE 与军官比例", "CE权重3× / 军官<75%降攻防", "#e8edf2", "#3d5467", "#land-combat"),
        _box(242, 42, 195, 66, "1.15 独立舰船系统", "护航遮蔽90% / 命中10-95%", "#e6eef8", "#1f4e8c", "#naval-115"),
        _box(472, 42, 180, 66, "封锁与海岸炮击", "满封锁-75% / 每日2%炸建筑", "#fae8eb", "#9b2c3d", "#naval-115"),
        _box(686, 42, 158, 66, "0-100 战争支持度", "≤25红区 / 归0每周+8疲劳", "#f7ece0", "#8c5a2b", "#war-support-115"),
        _arrow(206, 75, 240, 75, ""),
        _arrow(437, 75, 470, 75, ""),
        _arrow(652, 75, 684, 75, ""),
    ])),
    "ch10": lambda: _wrap_svg(860, 150, "文化接受度、民族觉醒与版本演进核验", "".join([
        _box(16, 42, 190, 66, "0-100 文化接受度", "<30禁大移民 / <4档晋升×0.1", "#f0ebf7", "#5c4687", "#acceptance-fervor"),
        _box(242, 42, 190, 66, "五档整合州耗时", "2 / 5 / 10 / 15 / 25 年", "#e6f2f0", "#1d6b6e", "#acceptance-fervor"),
        _box(468, 42, 185, 66, "文化狂热 ≥25 觉醒", "识字+35 / 伤亡+30 / 持续10年", "#fae8eb", "#9b2c3d", "#acceptance-fervor"),
        _box(686, 42, 158, 66, "1.15.3 版本甄别", "破除 8 大旧版过时误区", "#fdf0dc", "#b06c1d", "#version-audit"),
        _arrow(206, 75, 240, 75, ""),
        _arrow(432, 75, 466, 75, ""),
        _arrow(653, 75, 684, 75, ""),
    ])),
    "ch11": lambda: _wrap_svg(860, 150, "公司架构、五大特许权、垄断与名贵商品闭环", "".join([
        _box(16, 42, 185, 66, "总部与区域总部", "≥5级建司 / 每50级+1区总", "#fdf0dc", "#b06c1d", "#company-basics"),
        _box(236, 42, 190, 66, "五大公司特许权", "投资/贸易/垄断/行业/殖民", "#e6eef8", "#1f4e8c", "#company-charters"),
        _box(460, 42, 185, 66, "高管与繁荣度模型", "100激活 / 75失活 / 垄断+20%价", "#e6f2f0", "#1d6b6e", "#company-prosperity"),
        _box(678, 42, 166, 66, "名贵商品四大效应", "+20%吞吐 / +100优势 / ×1.5消费", "#f7ece0", "#8c5a2b", "#company-prestige"),
        _arrow(201, 75, 234, 75, "100权威"),
        _arrow(426, 75, 458, 75, "生产率"),
        _arrow(645, 75, 676, 75, "满繁荣"),
    ])),
}
