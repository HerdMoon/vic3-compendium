# -*- coding: utf-8 -*-
"""
Victoria 3 1.15.3 (Ivan-Chai) Compendium — Chapters 6 to 10.
Deep-dive mechanics for Character Ideology Weights, Diplomatic Treaties & Renewal,
Power Blocs & Plays, Military & 1.15 Naval Ship System, Culture & Version Audit.
"""

CHAPTERS_6_10 = [
    {
        "id": "ch06",
        "num": "06",
        "slug": "ch06-character-ideology.html",
        "pillar": "politics",
        "title": "人物系统与意识形态几率机制全解",
        "en": "Characters, Prominence & Ideology Generation Probability Engine",
        "subtitle": "彻底拆解 Vic3 1.15.3 人物意识形态抽取公式：合法候选池 → 基础权重 + 立法顺逆加减权 → 政治运动压力核爆级加权(MOVEMENT_PRESSURE_IDEOLOGY_FACTOR = +1000) → 潜在继任者声望×职位加权(含历史人物 ×2.0) → 路径锁定 ×0.1 与实战刷词条手法。",
        "engine": "合法候选池(IG池 + 施压运动扩展) → 逐项计算有效权重 = 基础脚本权重(顺逆法律/事件变量/满意度) + 1000×运动压力 + [仅限下任IG领袖] 潜在候选人声望×职位权重 → 归一化概率 P(i) = W(i) / ΣW。",
        "upstream": [
            ("利益集团与政治运动", "ch05-politics-laws.html", "IG 满意度、施压运动支持度直接主导 +1000 运动压力项"),
            ("现行法律与科技", "ch05-politics-laws.html", "决定解锁哪些意识形态，以及 favored/disfavored 法律加减权"),
        ],
        "downstream": [
            ("立法通过率与改革路线", "ch05-politics-laws.html", "IG 领袖个人意识形态可逆转整个集团立场（如地主出市场自由）"),
            ("统治者权威与选举势头", "ch05-politics-laws.html", "统治者声望 ×1 转权威力，党魁声望 ×0.005 转选举势头"),
        ],
        "sections": [
            {
                "id": "ideology-formula",
                "title": "6.1 人物意识形态生成的完整概率公式（1.15.3 源码实锤）",
                "en": "Complete Character Ideology Probability Formula (1.15.3)",
                "html": """
<p>当游戏动态生成新人物（包括 <strong>IG 领袖、将领、海军上将、煽动者、高管、非预设继承人</strong>）且该角色未在历史模板中硬编码 <code>ideology = ...</code> 时，引擎按三步确定其个人意识形态：</p>

<h4>第一步：筛选合法候选池（Valid Pool）</h4>
<ol>
  <li><strong>IG 固有池</strong>：取自 <code>common/interest_groups/*.txt</code> 的 <code>character_ideologies</code> 列表（例如实业家默认仅有温和、市场自由、贸易保护；知识分子有温和、共和、激进、改良、主权、专制乌托邦、人道、乌托邦）。</li>
  <li><strong>政治运动与通用池扩展</strong>：所有满足 <code>country_trigger</code> 与 <code>interest_group_leader_trigger</code>（若非 IG 领袖，则检查 <code>non_interest_group_leader_trigger</code>）的 48 种人物意识形态均会进入判定；如果某个政治运动正在对该 IG 施压，该运动主张的意识形态也会被强制拉入高权重池。</li>
  <li><strong>煽动者特例（Agitator Rule）</strong>：煽动者永不能抽中 <code>ideology_moderate</code>（温和主义者），且其 <code>non_interest_group_leader_trigger</code> 要求其主张必须与本国现行法律存在冲突（例如已实行全面无女权+国教+种姓的国家不会生成传统主义煽动者）。</li>
</ol>

<h4>第二步：计算每项意识形态的总权重 <code>W(i)</code></h4>
<div class="formula-box">
  W(i) = ScriptWeight(i) + 1000 × MovementPressure(i, IG) + [仅抽取下任 IG 领袖时] 1.0 × Σ(候选人声望 × 职位权重 × 历史倍率)
</div>
<p>最终抽中概率即为经典归一化权重比：<code>P(i) = W(i) / Σ W(j)</code>（若所有候选权重均为 0，则回退至 <code>DEFAULT_IDEOLOGY = ideology_moderate</code>；未满 16 岁儿童固定使用 <code>ideology_child</code>，满 16 岁时重抽）。</p>
"""
            },
            {
                "id": "script-weight-breakdown",
                "title": "6.2 第一项：脚本基础权重 (ScriptWeight) 的五大组成",
                "en": "Script Weight Breakdown: Base, Laws, Approval, Variables & Modifiers",
                "html": """
<p>在 <code>common/ideologies/01_character_ideologies.txt</code> 中，每个意识形态都分别定义了 <code>interest_group_leader_weight</code>（IG 领袖）和 <code>non_interest_group_leader_weight</code>（将领/煽动者/高管等）两套脚本权重：</p>
<table class="data-table">
  <thead>
    <tr><th>权重构成</th><th>具体数值规则（1.15.3 实测）</th><th>典型示例</th></tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>① 基础分 (Base)</strong></td>
      <td>温和 <code>50</code>；多数主流意识形态（传统/市场自由/保护/激进/改良/威权/人道/土改/废奴等）<code>100</code>；共产/先锋/无政/法西斯/实证/和平/沙文 <code>50</code>；乌托邦/小攘夷 <code>25</code>；技术反动 <code>10</code>；特定历史派系（奥尔良/正统/波拿巴/卡洛斯）<code>200</code>；杰克逊民主党 <code>300</code>。</td>
      <td>温和派基础分仅 <code>50</code>，但会加 <code>100 × 全国效忠者比例</code>！效忠率 50% 时温和权重即达 100；而将领/海军上将抽非 IG 领袖时温和额外 <strong>+50</strong>（军人更倾向政治中立）。</td>
    </tr>
    <tr>
      <td><strong>② 法律顺逆加减权</strong></td>
      <td>依托 <code>common/script_values/ideology_values.txt</code>：<br>• 国家每实行一条该意识形态<strong>最反对的法律 (disfavoured)</strong> → <strong>增加权重</strong>（越倒行逆施越容易激出改革派/革命派！）<br>• 每实行一条它<strong>最赞成的法律 (favoured)</strong> → <strong>扣减权重</strong>（诉求已实现则失去土壤）</td>
      <td>以传统主义者为例：每存在 1 条反对法（如妇女选举/政教分离/工厂委员会）<code>+17</code>，每存在 1 条赞成法（无女权/国教/行会）<code>-17</code>。激进主义者有高达 14 条反对法与 7 条赞成法参与动态调权。</td>
    </tr>
    <tr>
      <td><strong>③ 集团满意度调权</strong></td>
      <td>温和主义者在 IG 不满（<code>≤ -5</code>）时 <strong>-25</strong>，在 IG 开心（<code>≥ +5</code>）时 <strong>+25</strong>；愤怒集团极易刷出激进/革命/极端派系领袖。</td>
      <td>想压制激进领袖，先把该 IG 哄开心；想让工会/知识分子刷激进领袖，反而可让其保持不满。</td>
    </tr>
    <tr>
      <td><strong>④ 历史事件与路径锁定 (×0.1)</strong></td>
      <td>若该 IG 通过事件/日志树立了明确意识形态路线变量（如 <code>communist_ig_var</code>、<code>chose_vanguardism</code>、<code>chose_fascism</code>、<code>chose_ethno_nationalism</code>、<code>chose_conservatism</code>），其他对立意识形态权重直接 <strong>×0.1</strong>！</td>
      <td>俄国亚历山大三世在位期间传统主义者 <code>+75</code>；法国反德雷福斯派胜出传统主义者 <code>+50</code>；西班牙保守派胜出“两个西班牙”传统主义者 <code>+50</code>。</td>
    </tr>
    <tr>
      <td><strong>⑤ 修正乘数</strong></td>
      <td>最后统一乘以 <code>1 + modifier:interest_group_ideology_xxx_leader_chance_mult</code>（来自事件、科技或日志修正）。</td>
      <td>可查阅 <a href="ledgers.html#character_ideologies">48 种人物意识形态权重全表</a> 查看每一条的完整条件。</td>
    </tr>
  </tbody>
</table>
"""
            },
            {
                "id": "movement-pressure",
                "title": "6.3 第二项与第三项：政治运动压力 (+1000) 与声望继承机制",
                "en": "Movement Pressure (+1000) & Character Prominence Succession",
                "html": """
<p><strong>这是 Vic3 1.8–1.15.3 与旧版攻略最大的分水岭！</strong>老攻略只教你看 <code>01_character_ideologies.txt</code> 的百位数权重，但 1.15.3 的 <code>00_defines.txt</code> 第 120–128 行引入了两个足以碾压基础权重的核爆级机制：</p>

<div class="callout warn">
  <strong>核爆常数 ①：<code>MOVEMENT_PRESSURE_IDEOLOGY_FACTOR = 1000</code></strong><br>
  某政治运动对该 IG 施加的压力（Pressure）每达到 100%，就会给该运动对应的意识形态直接加上 <strong>+1,000 点权重</strong>！（哪怕只有 25% 压力，也是 <code>+250</code> 权重，轻松碾压基础值 50–100 的传统/温和派！）<br>
  <em>条件回顾</em>：一个政治运动只需获得该 IG 内部 <code>≥ 10%</code> 的影响力支持，即成为其施压运动（每个 IG 最多受 3 个运动施压）。<strong>扶持（Bolster）目标政治运动 = 精准定制下一任 IG 领袖意识形态的最强合法手段！</strong>
</div>

<div class="callout tip">
  <strong>核心常数 ②：<code>CHARACTER_PROMINENCE_AND_ROLE_LEADER_IDEOLOGY_FACTOR = 1.0</code>（仅限 IG 领袖换届！）</strong><br>
  当某 IG 现任领袖死亡/退位/被流放，系统抽取<strong>下一任 IG 领袖</strong>时，所有属于该 IG 的<strong>现存潜在继任者</strong>（已服役满 <code>MIN_YEARS_OF_SERVICE_FOR_COMMANDER_IG_LEADER = 5 年</code> 的将领/海军上将、公司高管、政治人物、煽动者）会将其 <code>声望 (Prominence, 0–100) × IG 职位权重 × 历史人物倍率 (HISTORICAL_CHARACTER_IDEOLOGY_LEADER_FACTOR = 2.0)</code> 直接累加到自己所持意识形态的权重上！<br>
  • 声望来源：基础职位 + <code>0.25 × 人物受欢迎度 (Popularity)</code> + 军阶晋升/战功。<br>
  • <strong>实战操作（将领上位法）</strong>：招募一名属于地主/军队但带有「市场自由/改良/激进」意识形态的将领 → 晋升到 5 级拉满声望 → 服役满 5 年 → 流放原保守 IG 领袖 → 该将领的意识形态极大概率直接接管整个 IG！
</div>
"""
            },
            {
                "id": "character-lifecycle",
                "title": "6.4 人物寿命正态分布、特质生成与煽动者刷新周期",
                "en": "Life Expectancy, Trait Gain & Agitator Spawn Intervals",
                "html": """
<ul>
  <li><strong>寿命正态分布（1.15.3 精确模型）</strong>：基准健康（1.0）下，人物寿命服从正态分布 <code>μ = 75 岁, σ = 5 岁</code>（截断于 ±3σ 即 60–90 岁）。健康低于 1.0 时每少 1.0 扣减 <code>30 × [0.5–1.5]</code> 年；高于 1.0 时每多 1.0 增加 <code>15 × [0.5–1.5]</code> 年。</li>
  <li><strong>特质成长</strong>：人物普通成长上限为性格 2 个 + 技能 2 个 + 状态 2 个（总预期特质值上限 12.0），每周预期值基础增长 <code>0.25/100</code>（强权政客/统治者额外 +0.1/100），每周掷百分骰若低于 <code>预期值 - 当前特质值</code> 即获新特质。</li>
  <li><strong>煽动者生成间隔</strong>：0% 识字率平均每 <code>12 年</code> 刷 1 名煽动者，100% 识字率缩短至每 <code>2 年</code> 刷 1 名！</li>
  <li><strong>招募池刷将规律</strong>：将领招募池固定 3 人，超过 <code>55 岁</code> 自动移出池；边缘 IG 将领评分 -50，历史将领 +50（权重 ×2），与池内已有同 IG 扣 -40。</li>
</ul>
"""
            },
        ],
        "redlines": [
            ("+1,000", "MOVEMENT_PRESSURE_IDEOLOGY_FACTOR", "政治运动 100% 压力直接给对应意识形态加 1,000 权重，彻底压倒基础值。"),
            ("5 年 / ×2.0", "将领接班门槛与历史倍率", "将领需服役满 5 年才能竞选 IG 领袖；历史人物声望权重直接翻倍。"),
            ("12 年 → 2 年", "煽动者刷新周期", "0% 识字率 12 年一刷，100% 识字率 2 年一刷；煽动者永不抽温和派。"),
            ("μ=75, σ=5", "人物寿命正态分布", "基准健康下 99.7% 人物在 60–90 岁去世，健康 0 时跌至 50–80 岁。"),
        ],
        "discussion": {
            "title": "实战刷目标意识形态（如市场自由地主 / 先锋队工会）指南",
            "html": """
<ul>
  <li><strong>方法一（运动施压法，1.8–1.15.3 最稳定）</strong>：查看目标意识形态对应的政治运动（见 <a href="ledgers.html#political_movements">41 政治运动表</a>），扶持该运动并设法使其对目标 IG 产生 ≥10% 施压，哪怕只拉到 30% 压力就是 <code>+300</code> 权重，轻松把传统/温和派压到 20% 以下。</li>
  <li><strong>方法二（高声望将领/高管卡位法）</strong>：在招募池挑中带目标意识形态的将领并一路晋升到满阶，或者建立对应行业公司刷出目标意识形态的高管；等将领服役满 5 年后流放旧领袖。</li>
  <li><strong>方法三（利用法律顺逆反推）</strong>：某意识形态在国家现行法律越与它背道而驰时权重越高；若已通过它赞成的法律，权重会逐条扣减。</li>
</ul>
"""
        },
        "quick_links": [
            ("人物意识形态概率实时模拟器", "lab.html"),
            ("48 种人物意识形态权重全表", "ledgers.html#character_ideologies"),
            ("41 种政治运动与对应意识形态表", "ledgers.html#political_movements"),
        ],
    },
    {
        "id": "ch07",
        "num": "07",
        "slug": "ch07-treaties.html",
        "pillar": "diplomacy",
        "title": "外交条约、意愿分计算与续签机制全拆解",
        "en": "Diplomatic Treaties, Acceptance Score Formula, All 36 Articles & Renegotiation",
        "subtitle": "完全基于 1.15.3 static_treaty_acceptance.txt、00_ai.txt 与全部 36 份 treaty_articles/*.txt 源码拆解：全局基础意愿项、1/10/30 随机接受曲线、各外交主张正负分值与上限、续签(Renegotiation)对 bad_faith / 公平度 / 锁定条款 / 约束期的全部影响、违约惩罚与 1.15 海军威胁。",
        "engine": "总接受度 = static_treaty_acceptance(全局基础项) + Σ[各条款 inherent_accept_score + contextual_accept_score (受同类上限 cap 约束)] + 义务加减分 + [可选]海军威胁分 → 查 1 / 10(50%) / 30(100%) 接受曲线。",
        "upstream": [
            ("外交关系、态度与恶名", "ch08-blocs-plays.html", "态度(+20~-50)、关系(+5/+10)、恶名(-10/-25/-50)构成基础盘"),
            ("游说团与陆海力量投射", "ch05-politics-laws.html", "亲/反外游说团最高 ±30 分，陆海军力对比最高 +45 分"),
        ],
        "downstream": [
            ("贸易优势与外国投资", "ch03-market-trade.html", "贸易特权/条约港/投资权直接改变世界市场溢价与资本流向"),
            ("立法承诺与强制外交", "ch05-politics-laws.html", "立法承诺每级位阶差 +5% 变法通过率；撕毁条约触发巨额恶名"),
        ],
        "sections": [
            {
                "id": "treaty-thresholds",
                "title": "7.1 总意愿分判定曲线 (0 / 10 / 30) 与被拒冷却机制",
                "en": "Acceptance Probability Curve & Rejection Memory",
                "html": """
<p>当玩家向 AI 提出新条约或续签（Renegotiate）草案时，引擎将计算 AI 对该草案的总意愿分 <strong>Total Acceptance Score</strong>，并严格依据 <code>00_ai.txt</code> 第 67–69 行与第 1197–1212 行执行判定：</p>
<ul>
  <li><strong>总分 <code>≤ 0</code></strong>：<strong>0% 接受</strong>（必然拒绝）。</li>
  <li><strong>总分 <code>1 ~ 29</code></strong>：随机概率接受！核心节点：<code>DIPLO_PROPOSAL_HALFWAY_RANDOM_ACCEPTANCE_THRESHOLD = 10</code> 时接受率为 <strong>50%</strong>；在 <code>1–10</code> 与 <code>10–30</code> 之间线性插值。</li>
  <li><strong>总分 <code>≥ 30</code></strong>（<code>DIPLO_PROPOSAL_GUARANTEED_RANDOM_ACCEPTANCE_THRESHOLD = 30</code>）：<strong>100% 必然接受！</strong></li>
  <li><strong>被拒惩罚与冷却</strong>：提案被拒后 <code>TREATY_PROPOSAL_COOLDOWN_DAYS = 7 天</code> 内不能再发；且在长达 <code>365 天（1 年）</code> 内，AI 会记住被拒方案——如果你新提交的条约意愿分没有比上次被拒方案<strong>至少提高 +10 分</strong>（<code>REJECTED_TREATY_MIN_ACCEPTANCE_IMPROVEMENT_FOR_NEW_PROPOSAL = 10</code>），将直接吃一个 <strong>-1,000 分</strong> 否决惩罚！</li>
  <li><strong>AI 主动提议门槛</strong>：AI 自己拼条约时最多塞 <code>6</code> 条条款，且要求对方接受度 ≥15、己方自身接受度 ≥10；默认提议 <code>5 年</code> 约束期。</li>
</ul>
"""
            },
            {
                "id": "static-acceptance",
                "title": "7.2 全局静态意愿分（static_treaty_acceptance）逐项清表",
                "en": "Complete Breakdown of Global Static Treaty Acceptance",
                "html": """
<p>在累加任何具体条款之前，每一份条约都会先通过 <code>common/script_values/static_treaty_acceptance.txt</code> 计算<strong>全局底分</strong>：</p>
<table class="data-table">
  <thead>
    <tr><th>影响因子</th><th>精确意愿分值（1.15.3 源码）</th><th>生效条件 / 备注</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>基础意愿 (Base)</strong></td><td><code>-10</code></td><td>所有条约固定起步底分。</td></tr>
    <tr><td><strong>外交声誉 (Diplo Reputation)</strong></td><td><code>+country_diplomatic_reputation_add</code></td><td>对方若为非委员会共和国、我方为委员会共和国，还会扣除双倍社会主义敌意修正。</td></tr>
    <tr><td><strong>AI 对我方态度 (Attitude)</strong></td><td>友善/和解/效忠 <code>+20</code>；合作/保护 <code>+10</code>；谨慎 <code>-10</code>；敌对/霸道/好战/叛逆 <code>-50</code></td><td>最大单向基础波动项之一。</td></tr>
    <tr><td><strong>宗主国敌对连带</strong></td><td><code>-25</code></td><td>当 AI 是效忠型属国，且其最高宗主国对我方敌对/好战/霸道或互为宿敌时触发。</td></tr>
    <tr><td><strong>外交关系 (Relations)</strong></td><td>友好(≥50) <code>+5</code>；亲密(≥80) <code>+10</code></td><td>低于 +50 时关系本身不给额外加分（低关系主要通过态度体现）。</td></tr>
    <tr><td><strong>我方恶名 (Infamy)</strong></td><td>臭名昭著(≥25) <code>-10</code>；声名狼藉(≥50) <code>-25</code>；众矢之的(≥100) <code>-50</code></td><td>直接按我方当前恶名档位扣分。</td></tr>
    <tr><td><strong>列强位阶差 (Rank)</strong></td><td>我方位阶更高 <code>+10</code>；我方位阶更低 <code>-10</code></td><td>按是否严格大于/小于判定，固定 ±10。</td></tr>
    <tr><td><strong>陆军 &amp; 海军实力威慑</strong></td><td>陆军 <code>[-10, +20]</code>（不接壤封顶 <code>+10</code>）<br>海军 <code>[-15, +25]</code>（不接壤下限可至 <code>-100</code>）</td><td><strong>仅当条约尚未生效（新签约或续签）且我方对应军力更强时计入！</strong>已生效条约评估是否退出时不计。</td></tr>
    <tr><td><strong>意识形态观点</strong></td><td>正值 <code>min(+0.25×分, +10)</code>；负值 <code>max(+0.5×分, -25)</code></td><td>政体/法律越接近越容易签，差异大最多扣 -25。</td></tr>
    <tr><td><strong>国内 &amp; 对方游说团</strong></td><td>AI 国内亲/反我游说团：<code>±50×Clout</code>（封顶 <code>±15</code>）<br>我方国内亲/反AI游说团：<code>±100×Clout</code>（封顶 <code>±15</code>）</td><td>双向最高合计 <strong>±30 分</strong>！（且具体条款如盟约/投资/贸易还能再吃最高 +50 游说机会奖励！）</td></tr>
    <tr><td><strong>神圣公民集团原则 (同教)</strong></td><td><code>+10</code></td><td>我方所属国家集团拥有 Sacred Civics (1–3级) 且与 AI 同宗教。</td></tr>
    <tr><td><strong>纯赠礼 / 等值互换奖励</strong></td><td>纯赠礼 <code>+1,000</code>；双方均得利等值互换 <code>+30</code></td><td>纯赠礼要求不涉及义务、全部条款均对 AI 有利且可赠予。</td></tr>
    <tr><td><strong>条约公平度惩罚 (Fairness)</strong></td><td>若 <code>ai_treaty_fairness &lt; 0</code>：<code>clamp(公平度/2, -50, -1)</code></td><td><strong>仅新签条约生效！续签 (<code>is_renegotiation</code>) 跳过此项，改用 <code>bad_faith_factor</code>！</strong></td></tr>
    <tr><td><strong>超长约束期惩罚 (≥50年)</strong></td><td><code>&lt; 50年</code>：<code>0</code>；<code>≥ 50年 (18,250天)</code>：<code>-(25 + clamp(年数, 1, 150))</code></td><td>50 年直接断崖 <strong>-75 分</strong>，99 年直接 <strong>-124 分</strong>！</td></tr>
    <tr><td><strong>义务筹码 (Obligations)</strong></td><td>AI 欠我义务 <code>-40</code>；我欠 AI 义务 <code>+30</code>（近期背信减半 <code>+15</code>）；我兑现 AI 欠我的义务 <code>+30</code>（近期背信 <code>+15</code>）</td><td>来自 <code>00_ai.txt</code> 第 1221–1225 行。承诺义务在约束期结束或满 10 年（3,650 天）取先者生效。</td></tr>
  </tbody>
</table>
"""
            },
            {
                "id": "article-scores",
                "title": "7.3 各项外交主张能拿多少意愿分？（36 大条款核心速查）",
                "en": "Acceptance Scores & Caps Across All 36 Treaty Articles",
                "html": """
<p>每条具体条款的意愿分由 <code>inherent_accept_score</code>（固有分，与条约其余内容无关）与 <code>contextual_accept_score</code>（上下文分，依赖约束期长度、已选其他条款或游说机会）相加而成。<strong>注意：多项经济/贸易条款有 <code>combined_acceptance_cap_max</code> 硬上限，不能无限叠分刷白嫖！</strong>以下为高频核心条款的精确分值（全部 36 条完整明细及原始脚本见 <a href="ledgers.html#treaty_articles">36 大条约条款全表</a> 与 <a href="treaty-calc.html">外交条约模拟器</a>）：</p>

<table class="data-table">
  <thead>
    <tr><th>外交条款</th><th>付出方(AI给)分值区间</th><th>受惠方(AI拿)分值区间</th><th>同类叠加上限 / 约束期缩放</th></tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>资金转让 (Money Transfer)</strong></td>
      <td><code>-金额/25</code> × GDP/债务/赤字修正；违约中 <code>-1000</code>；对外输血超收入 20% 额外 <code>-200</code></td>
      <td><code>min(+金额/100, +75)</code> × GDP/债务修正（默认 5 年单倍）</td>
      <td><strong>约束期 5→15 年线性翻倍！</strong>签 15 年时受惠方最高可拿到 <code>+75 + 75 = +150</code>，付出方扣分也翻倍！</td>
    </tr>
    <tr>
      <td><strong>商品输送 (Goods Transfer)</strong></td>
      <td>按商品缺口与输量负分（最高可跌至 -500）</td>
      <td>按 AI 市场紧缺度给正分</td>
      <td><strong>硬上限封顶 <code>+25</code></strong>（<code>cap_max = 25</code>），多塞几种商品也无法突破 +25！</td>
    </tr>
    <tr>
      <td><strong>取消关税 / 取消补助金</strong></td>
      <td>基础 <code>-25</code>（孤立主义 -100），若为国内主力产出品每名排名再扣</td>
      <td>按对方产出排名给 <code>+2 ~ +10</code></td>
      <td><strong>硬上限封顶 <code>+20</code></strong>（<code>cap_max = 20</code>）</td>
    </tr>
    <tr>
      <td><strong>禁止与世界市场贸易 / 公司垄断</strong></td>
      <td>基础负分，按受影响规模扩大</td>
      <td>对受益方/垄断公司给正分</td>
      <td><strong>硬上限封顶 <code>+50</code></strong>（<code>cap_max = 50</code>）</td>
    </tr>
    <tr>
      <td><strong>投资权 (Investment Rights)</strong></td>
      <td>允许别人来投：基础 <code>-10</code>（孤立主义 -300，但破产国家 <code>+25</code> 渴求外资）</td>
      <td>获得去别国投资权：基础 <code>+50</code> + 游说机会最高 <code>+50</code></td>
      <td>互换投资权可同时吃「等值互换 +30」</td>
    </tr>
    <tr>
      <td><strong>贸易特权 (Trade Privilege)</strong></td>
      <td>给予方基础 <code>-25</code>（孤立 -100）+ GDP/贸易额调整</td>
      <td>获取方给正分 + 游说机会最高 <code>+50</code></td>
      <td>每签一份给贸易中心最高 +100 优势</td>
    </tr>
    <tr>
      <td><strong>保证独立 / 支持独立 / 军事援助</strong></td>
      <td>基础 <code>-10 / -20 / -10</code> + 陆军对比与战略修正</td>
      <td>被保护/受援方正分；同宗主国支持独立 <code>+50</code></td>
      <td><strong>约束期缩放公式</strong>：超 5 年后每多 1 年，付出方 <code>-2/年</code>（上限 -50），受惠方 <code>+1/年</code>（上限 +25）！</td>
    </tr>
    <tr>
      <td><strong>同盟 / 共同防御 (Mutual)</strong></td>
      <td colspan="2">双向条约：基础 <code>-10</code>，邻国 <code>+10</code>，共同宿敌每国 <code>+10</code>（上限 +30），同集团 <code>+15</code>，不同集团 <code>-25</code>，每已有1个盟友 <code>-20</code>，未受认可国 <code>-200</code>（共防 <code>-100</code>），游说机会最高 <code>+50</code></td>
      <td>无上限；同盟维护费 150 影响力，共防 100</td>
    </tr>
    <tr>
      <td><strong>建立大使馆 / 承认独立 / 修订继承法</strong></td>
      <td>基础 <code>-50</code>，与宿敌结盟 <code>-1000</code></td>
      <td>上下文联动：若同条约含贸易特权 <code>+10</code>、投资权 <code>+10</code>、同盟 <code>+30</code></td>
      <td>承认独立为一次性条款（不可续签移除）</td>
    </tr>
    <tr>
      <td><strong>地区转让 / 转让属国 / 条约港</strong></td>
      <td>地区转让：<code>-max(ai_state_value, 100)</code>，海峡州 <code>-500</code>，造飞地 <code>-1000</code>，近期每次卖地叠 <code>-50</code>；属国转让常驻 <code>-1000</code></td>
      <td>受让方按 <code>ai_state_value</code> / <code>ai_subject_value</code> 得正分</td>
      <td>均为不可续签修改条款（其中地区/属国为一次性条款）</td>
    </tr>
    <tr>
      <td><strong>船舰转让 (1.15.3 新增)</strong></td>
      <td>付出方 <code>-7/25 × 舰船建造价值</code>（过时舰船仅乘 <code>×0.3</code>，极愿甩卖老船！）</td>
      <td>买方 <code>+min(7/100 × 建造价值, +75)</code></td>
      <td><strong>硬上限 <code>+100</code></strong>；一次性条款</td>
    </tr>
    <tr>
      <td><strong>成为受保护国 / 成为朝贡国 (1.15.3)</strong></td>
      <td>基础 <code>-200</code> + <code>ai_become_subject_value</code> - <code>0.05 × 恶名²</code> - 近期收属国 <code>-50/次</code>；受认可国拒做朝贡 <code>-1000</code>；有强邻威胁时按军力给 <code>+50~+200</code></td>
      <td>宗主方按 <code>ai_subject_value</code> 加分并扣恶名影响</td>
      <td>一次性条款（不可续签修改）</td>
    </tr>
    <tr>
      <td><strong>1.15 海峡与海盗六条款</strong></td>
      <td>通行费豁免(<code>-10</code> - 费率×0.25至-25)、免税(至-50)、海峡通行(<code>-10</code> -15)、禁封海峡(至-50)、不劫掠(<code>-10</code> - 收入/100至-50)、弃海盗(<code>-25</code> -至-100)</td>
      <td>依海峡依赖度/海盗损失最高 <code>+15 ~ +30</code></td>
      <td>可配合 <strong>1.15 海军威胁</strong>强压接受度</td>
    </tr>
  </tbody>
</table>
"""
            },
            {
                "id": "renegotiation-renewal",
                "title": "7.4 续签 (Renegotiation) 与到期机制究竟会影响什么？",
                "en": "What Renegotiation & Expiration Actually Change (1.15.3 Ground Truth)",
                "html": """
<p>许多玩家分不清「约束期到期自动延续」和「主动发起续签/重谈 (Renegotiate)」的区别。根据 <code>treaty_articles.md</code>、<code>static_treaty_acceptance.txt</code> 与 <code>00_ai.txt</code>，精确影响如下：</p>

<ol>
  <li><strong>约束期到期 ≠ 条约作废</strong>：约束期（Binding Period，如 5/10/15/25 年）走完后，条约<strong>自动无限期继续生效</strong>！唯一变化是<strong>违约惩罚解除</strong>：双方均可无恶名、无关系暴跌地自由退出（AI 在自身总接受度跌至 <code>≤ -50</code> 时退出，且会提前 <code>30 天</code> 发出撤约预警；若 AI 在该条约中 ≥50% 的利益来自已兑现的一次性条款，到期后 AI 会自动撤约免得白白继续付代价）。</li>
  <li><strong>主动发起续签（Renegotiate）影响的五大底层机制</strong>：
    <ul>
      <li><strong>① 触发“恶意改约惩罚”（<code>bad_faith_factor</code>）</strong>：如果重谈后的新方案对 AI 的总价值<strong>不如原条约</strong>，AI 会立刻吃一个巨额负修正：
        <div class="formula-box">恶意改约扣分 = -( 10 + 2 × bad_faith_factor )</div>
        如果是<strong>仍在约束期内的历史条约</strong>且企图改差，更会直接 <strong>-1,000 分</strong> 否决！</li>
      <li><strong>② 跳过“条约公平度惩罚”（<code>ai_treaty_fairness</code>）</strong>：<code>static_treaty_acceptance</code> 第 381 行明确写了 <code>NOT = { exists = scope:is_renegotiation }</code>——重谈旧约时不计算常规不公平扣分，完全以原约对比（<code>bad_faith_factor</code>）与新条款净分结算！</li>
      <li><strong>③ 锁定无 <code>can_be_renegotiated</code> 标记的条款</strong>：全部 36 条款中，有 <strong>10 条没有该标记</strong>——包括 8 条一次性条款（承担债务、地区转让、加入集团、承认独立、转让属国、船舰转让、受保护国、朝贡国）以及 <strong>2 条持续条款：条约港 (<code>treaty_port</code>) 与法律承诺 (<code>law_commitment</code>)</strong>！在续签界面中，这些条款<strong>彻底锁死，不可删除、不可改参数</strong>，且原约携带过来的非可改条款不会重复触发 <code>on_entry_into_force</code>（例如不会重复刷新游说团安抚度）。</li>
      <li><strong>④ 一次性条款防刷锁（-1,000）</strong>：若试图在重谈中利用一次性条款套利，<code>scope:has_one_time_articles</code> 会直接给出 <strong>-1,000 分</strong> 惩罚。</li>
      <li><strong>⑤ 重置全新约束期（Binding Period）与违约恶名计算</strong>：一旦双方批准续签，新条约无缝替换旧条约，<strong>约束期按新设定重新倒计时</strong>（重新锁定对方不能无惩罚退约，同时重置承诺义务的生效倒计时；若之后中途撕毁，违约恶名按<strong>新条约的剩余约束年数</strong>计算：例如资金转让违约恶名 <code>5–20</code>，同盟违约恶名 <code>10–50</code> 且关系暴跌 <code>-10 ~ -80</code>！）。若 AI 拒绝续签，<strong>原条约毫发无损继续生效</strong>，无任何惩罚！</li>
    </ul>
  </li>
</ol>
"""
            },
            {
                "id": "naval-threat",
                "title": "7.5 1.15.3 新增：海军威胁（炮舰外交）意愿加成公式",
                "en": "Threaten Naval Hostilities Formula (1.15.3)",
                "html": """
<p>在 1.15.3 中，如果你拥有更强的海军，可以对标注了 <code>ai_consider_threaten_naval_hostilities</code> 的条款（如资金转让、条约港、禁封海峡、免通行费等）启用<strong>海军威胁（Threaten Naval Hostilities）</strong>，直接往总意愿分里强灌炮舰外交得分（冷却 5 年 = 1,825 天）：</p>
<div class="formula-box">
  海军威胁加分 = clamp(5 × 海军力对比, 5, 25) × (0.1 + 1.9 × 对方海军脆弱度) × clamp(我方历史炮舰破坏均值 / 65, 0.1, 1.5) × [若我方低阶 ×0.25]
</div>
<ul>
  <li><strong>对方海军脆弱度 (Naval Vulnerability, 0–1)</strong> = <code>0.75 × (贸易额/GDP) + 0.5 × (沿海GDP/总GDP) + 1.0 × (海军威望/总威望)</code>。打岛国/海贸国（如英国、荷兰、日本、西班牙）极其好用，打内陆国几乎无效！</li>
  <li><strong>立威效应（Past Damage）</strong>：如果你过去发威胁却从不动手（历史破坏均值低），乘数跌到 <code>0.1×</code>；如果你真的执行封锁/炮击/击沉舰队打出高破坏分（最高 100 分），后续威胁乘数飙升至 <code>1.5×</code>！</li>
  <li><strong>恶名代价</strong>：基础 <code>5</code> 恶名，威胁列强 <code>×3.0 (15)</code>、主要强权 <code>×2.5 (12.5)</code>、其他受认可国 <code>×2.0 (10)</code>、未受认可主要强权 <code>×1.5 (7.5)</code>。</li>
</ul>
"""
            },
        ],
        "redlines": [
            ("1 / 10 / 30", "条约接受度三道线", "≤0 必拒；10 分 50% 概率；≥30 分 100% 必签。被拒后 1 年内重提须 +10 分否则 -1000。"),
            ("15 年 / 50 年", "约束期黄金线与断崖线", "资金转让 5→15 年分值翻倍；但 ≥50 年触发 -75 起步（99年 -124）断崖扣分！"),
            ("+25 / +20 / +50", "条款叠加硬上限", "商品输送封顶 +25，免税/免补封顶 +20，禁贸/垄断封顶 +50，船舰转让封顶 +100。"),
            ("-(10+2×Δ)", "续签恶意改约惩罚", "重谈若比原约对 AI 更差，立即扣 10+2倍差值；条约港与法律承诺在续签中锁死。"),
        ],
        "discussion": {
            "title": "条约谈判与续签高阶技巧",
            "html": """
<ul>
  <li><strong>技巧一（15 年黄金约束期）</strong>：当你用「资金转让」向 AI 买东西（如买条约港、买法律承诺、买投资权）时，把约束期从 5 年拉到 <strong>15 年</strong>，你的出钱意愿分直接 <strong>翻倍（最高 +150）</strong>，而全局超长惩罚在 50 年才触发，白赚翻倍筹码！</li>
  <li><strong>技巧二（到期前主动续签防 AI 跑路）</strong>：当一份对己方极有利的条约快到约束期时，如果 AI 对该条约的当前评估已跌近 -50，千万别干等到期（到期后 AI 会立刻无惩罚退约），可提前发续签，加一点小甜头把新约垫回 ≥30 分，即可重新锁死未来 10–25 年！</li>
  <li><strong>技巧三（善用等值互换 +30 与双向游说 +30）</strong>：哪怕两边关系一般，凑出双方各取所需的等值互换就能白拿 <code>+30</code> 底分，直接跨过必签门槛。</li>
</ul>
"""
        },
        "quick_links": [
            ("外交条约意愿分交互模拟器", "treaty-calc.html"),
            ("全部 36 条约条款分值与上限全表", "ledgers.html#treaty_articles"),
            ("续签与违约恶名计算器", "lab.html"),
        ],
    },
    {
        "id": "ch08",
        "num": "08",
        "slug": "ch08-blocs-plays.html",
        "pillar": "diplomacy",
        "title": "国家集团、属国自由渴望、外交博弈与恶名",
        "en": "Power Blocs, Subject Liberty Desire, Diplomatic Plays & Infamy",
        "subtitle": "汇总 1.7–1.15.3 国际秩序核心常数：国家集团杠杆(200邀请/1000上限)与权争(1.2×威望)、自由渴望增减曲线、外交博弈三阶段(0–21–80–100)、退让信心与 1.15 恶名软上限计算。",
        "engine": "威望与力量投射 → 国家集团杠杆与凝聚力 / 属国自由渴望 / 外交博弈退让信心(Boldness+Confidence) → 和平协议与领土扩张。",
        "upstream": [
            ("外交条约与经济依赖", "ch07-treaties.html", "条约直接生成杠杆(如盟约+400)与经济依赖度(0–5)"),
            ("陆海军力投射与 GDP", "ch09-military-naval.html", "军力对比主导博弈信心、退让率与中立度"),
        ],
        "downstream": [
            ("包围网与恶名惩罚", "ch07-treaties.html", "恶名 25/50/100 依次拉高外交维护费(+25%/+50%/+100%)与条约扣分"),
            ("市场份额与集团原则", "ch03-market-trade.html", "关税同盟型国家集团共享统一大市场与 4 项满级原则"),
        ],
        "sections": [
            {
                "id": "power-blocs",
                "title": "8.1 国家集团：杠杆 (200 门槛)、凝聚力与权力斗争",
                "en": "Power Bloc Leverage, Cohesion & Power Struggles",
                "html": """
<ul>
  <li><strong>组建与维持</strong>：仅限位阶 ≥6（列强/主要强权）建立，领袖固定消耗 <code>500</code> 影响力，至少需要 <code>2</code> 名成员维持，最多激活 <code>4</code> 项原则（每满 <code>2,000</code> 委任进度获 1 点委任，上限存 3 点）。</li>
  <li><strong>杠杆 (Leverage)</strong>：单国总原始杠杆池 <code>MAX_LEVERAGE = 1,000</code>，每周向目标值漂移 <code>2%</code>（最低 ±1）。净杠杆优势达到 <code>200</code>（<code>leverage_threshold_to_invite = 200</code>）即可强制邀请入群！人口杠杆抗性每百万人口累加，在 <code>1 亿人口</code> 封顶；国内亲/反游说团提供 <code>500 × Clout</code> 杠杆。</li>
  <li><strong>权力斗争 (Power Struggle)</strong>：当非领袖成员威望超过领袖的 <strong>1.20 倍</strong>（<code>120%</code>）时自动发起夺权（掉破 1.15 倍则失败），持续 <strong>12 个月</strong>（原创始人夺权打 0.75 折仅需 9 个月）即夺走集团领袖宝座！</li>
</ul>
"""
            },
            {
                "id": "diplomatic-plays-infamy",
                "title": "8.2 外交博弈三阶段、退让机制与 1.15.3 恶名公式",
                "en": "Diplomatic Plays, Backing Down & 1.15.3 Infamy Formula",
                "html": """
<ul>
  <li><strong>博弈三阶段（每日 +1 升级，操作暂停 5 天上限 20 天）</strong>：<code>0–21</code> 开局阶段（守方设目标，禁止拉人）；<code>21–80</code> 外交拉拢期（可用义务/盟约/割地拉拢，升级 ≥10 后 AI 开始拉人）；<code>80–100</code> 战前倒计时（锁定双方阵营，不可再拉人）；<code>100</code> 正式开战。</li>
  <li><strong>退让条件</strong>：升级 ≥30 且 AI 的 <code>信心(Confidence) + 胆量(Boldness) &lt; 0</code> 时开始概率退让；若低于 <code>-75</code> 且升级 ≥95，AI <strong>必然退让</strong>。若一方退让，未执行的目标退还 <strong>75% 恶名</strong>（帮手退还 100%）；和谈未割让的目标退还 <strong>50% 恶名</strong>！</li>
  <li><strong>1.15.3 恶名软上限与减免</strong>：
    <ul>
      <li>基础恶名由目标州占世界人口与世界 GDP 份额共同计算（各占 <code>0.375</code> 权重，单州各在 <code>10</code> 点进入 <code>0.5×</code> 软衰减，上限 <code>15</code> 点），乘以地区地位系数（<strong>首都 ×2.0、主流文化本土 ×1.5、已整合 ×1.0、未整合 ×0.5</strong>）。</li>
      <li>关键减免项：有宣称 <code>-75%</code>、脚本统一博弈 <code>-70%</code>、未整合 <code>-50%</code>、本国本土 <code>-25%</code>（科技再 -10%）、同语族 <code>-15%</code>、接壤 <code>-10%</code>、镇压叛逆/低自由渴望(&lt;25)属国直接 <strong>×0.25</strong>！</li>
      <li>基础年衰减：<code>-5.0 恶名/年</code>（随剩余影响力加成）。</li>
    </ul>
  </li>
</ul>
"""
            },
        ],
        "redlines": [
            ("200 / 1.2×", "入群杠杆与夺权红线", "净杠杆 ≥200 可邀入国家集团；成员威望 ≥领袖 1.2 倍触发 12 个月夺权。"),
            ("21 / 80 / 100", "外交博弈三阶段", "21 开放拉拢，80 封锁阵营，100 开战；退让退 75% 恶名，和谈弃标退 50%。"),
            ("25 / 50 / 100", "恶名三档惩罚线", "依次加 25%/50%/100% 盟约影响力维护费；≥100 触发列强遏制战争。"),
            ("75 / 90", "属国自治/独立自由渴望", "自由渴望 ≥75 可打提高自治战争，≥90 可打独立战争；<25 时宗主吞并恶名 ×0.25。"),
        ],
        "discussion": {
            "title": "外交博弈与降恶名实战建议",
            "html": """
<ul>
  <li><strong>Q：为什么 1.15.3 吞并大清/印度核心大省不再动辄 80 恶名？</strong><br>A：1.15.3 引入了世界占比双指标（人口+GDP）与 <code>10 点软上限 / 15 点单州硬上限</code>，同时保留了未整合 <code>×0.5</code> 与宣称 <code>-75%</code>，使列强征服高人口未开发地区更加可控，而抢占欧洲高 GDP 首都（<code>×2.0</code>）依然代价惨重。</li>
</ul>
"""
        },
        "quick_links": [
            ("69 项国家集团原则全表", "ledgers.html#power_bloc_principles"),
            ("57 项外交行动全表", "ledgers.html#diplomatic_actions"),
        ],
    },
    {
        "id": "ch09",
        "num": "09",
        "slug": "ch09-military-naval.html",
        "pillar": "military",
        "title": "陆军作战、1.15 海军舰船实装与战争支持度",
        "en": "Land Warfare, 1.15 Individual Ship System, Blockades & War Support",
        "subtitle": "全面更新至 1.15.3 军事底层：战斗效率与伤亡公式、军官比例 75% 红线、1.15 全新独立舰船建造/改装/护航/命中率与炮击封锁系统、以及全新非线性战争支持度曲线。",
        "engine": "兵营/海军局产兵员与独立舰船 → 补给与军官比例维持组织度 → 陆战攻防效率 / 海战命中·护航·装甲·撤退 → 封锁/炮击与战争支持度逼迫投降。",
        "upstream": [
            ("军工产能与财政", "ch03-market-trade.html", "军火/补给短缺以 5 倍速叠加惩罚，严重拖垮部队组织度"),
            ("人口与军官资格", "ch01-pop-ledger.html", "战场伤亡 66% 伤残转为受抚养人口，军官短缺直降攻防"),
        ],
        "downstream": [
            ("和平协议与恶名", "ch08-blocs-plays.html", "战争支持度跌入红区(≤25)后呈非线性曲线催生激进与投降意愿"),
            ("外交威慑与海军威胁", "ch07-treaties.html", "海军打击力与炮舰破坏分直接驱动条约接受度"),
        ],
        "sections": [
            {
                "id": "land-combat",
                "title": "9.1 陆军作战、军官比例 (75%) 与组织度公式",
                "en": "Land Combat Efficiency, Officer Ratio & Organization",
                "html": """
<ul>
  <li><strong>兵力投射</strong>：<code>单位投射 = (攻 + 防) / 2 × 人力 / 1,000</code>（陆军投射威望上限 1,000，海军上限 1,100）。</li>
  <li><strong>军官缺编惩罚（75% 红线）</strong>：当兵营的军官/士兵实际比例跌破理想比例的 <strong>75%</strong>（<code>OFFICERS_TO_SERVICEMEN_RATIO_THRESHOLD = 0.75</code>）时，该营部队攻防开始线性下滑，完全无军官时直接 <strong>-50% 攻防</strong>！</li>
  <li><strong>战斗伤亡核心</strong>：每轮伤亡由 <code>0.5 × 纯兵力项 + 1.5 × 攻防战斗效率(CE)项</code> 共同决定——<strong>攻防质量权重是纯人海的 3 倍</strong>！战场伤亡中 <code>66%</code>（<code>SURVIVAL_RATE = 0.66</code>）存活伤残转化为受抚养人口，34% 阵亡。</li>
  <li><strong>特种兵超编惩罚</strong>：若骑兵/炮兵占比超过步兵允许比例，组织度上限按 <code>-50 × 超编比例</code> 扣减；军火完全短缺的营组织度目标跌至 <code>25%</code>；流亡部队组织度归零。</li>
  <li><strong>指挥官战绩与人气</strong>：险胜 50% 概率 +10 人气，常规胜 10% 概率 +5 人气，以弱胜强史诗大捷 <strong>100% 概率 +20 人气</strong>（持续 30 个月衰减）。</li>
</ul>
"""
            },
            {
                "id": "naval-115",
                "title": "9.2 1.15.3 全新海军：独立造船、命中率、护航与海岸炮击",
                "en": "1.15.3 Naval Overhaul: Ships, Hit Chance, Screening, Blockade & Bombardment",
                "html": """
<p><strong>版本重大甄别（1.15.3 Ivan-Chai）</strong>：旧版用「风帆战列舰/铁甲舰商品」维持抽象海军基地的模式已被废弃（<code>manowars</code> 与 <code>ironclads</code> 商品已在源码标记 <code># Deprecated</code>）！1.15.3 现采用<strong>真实独立舰船建造、船槽改装、战备度与护航体系</strong>：</p>
<ul>
  <li><strong>船员与停泊维护</strong>：每级海军局（Naval Administration）提供 <code>1,000</code> 名水手（每 <code>50</code> 名水手对应 1 个舰船指派槽）；舰船在港停泊时维护物资消耗直降 <strong>-80%</strong>（<code>SHIP_UPKEEP_GOODS_DOCKED_MULT = -0.8</code>），但每周仍需 <code>0.03%</code> 建造点维护（维护不足 50% 时舰船随机掉 HP）。船员存活率跌破 <code>10%</code> 时舰船瘫痪无法出航。</li>
  <li><strong>海战命中率公式</strong>：
    <div class="formula-box">
      未命中率 = clamp( 0.5 + 0.03 × (目标有效航速 - 攻击方精度 × 5), 0.05, 0.90 )<br>
      其中 目标有效航速 = 航速 - 目标可见度 / 15（即命中率区间锁定在 10%–95%）
    </div>
  </li>
  <li><strong>护航屏蔽（Screening）</strong>：护航值覆盖全队易损度时，可将高达 <strong>90%</strong>（<code>TARGETING_SCREENING_MAX_EFFECT = 0.9</code>）的敌火从高易损主力舰上引开，同时免受无护航额外增伤（<code>易损度 / 100</code>）！暴击时无视 50% 装甲。</li>
  <li><strong>封锁与海岸炮击</strong>：
    <ul>
      <li><strong>封锁 (Blockade)</strong>：需海域存在感 ≥50%；满封锁时削减对方 <strong>-75% 世界市场接入、-75% 航线效率、-75% 涉海建筑吞吐</strong>，且对方舰队出港时若封锁度达 100% 会被强行拦截开战！</li>
      <li><strong>海岸炮击 (Port Bombardment)</strong>：海域存在感 ≥10% 即可生效，每日叠加最高 <code>0.20</code> 荒废度（上限 25），且每日有 <code>2%</code> 基础概率直接炸毁 1 级沿海建筑！</li>
    </ul>
  </li>
</ul>
"""
            },
            {
                "id": "war-support-115",
                "title": "9.3 1.15.3 全新战争支持度曲线 (0–100) 与投降机制",
                "en": "1.15.3 War Support Curve (0–100) & Exhaustion Capitulation",
                "html": """
<p><strong>版本重大甄别</strong>：旧版 Vic3 的战争支持度区间是 <code>[-100, +100]</code>，<strong>1.15.3 已全面重构为 <code>[0, 100]</code> 正数区间！</strong></p>
<ul>
  <li><strong>开战初始值</strong>：从 100 起步，加上入战倾向偏移（下限 <code>50</code>，和平谈判主方下限 <code>75</code>）；平时自然向 <code>50</code> 漂移。</li>
  <li><strong>信心区 (≥ 75)</strong>：<code>WAR_SUPPORT_CONFIDENT_THRESHOLD = 75</code>，处于优势绝不因厌战求和。</li>
  <li><strong>红区惩罚 (≤ 25)</strong>：跌破 <code>25</code> 后进入红区，激进化（满值每月 <code>2%</code> 人口，上限 25%）、军事减益与属国自由渴望（满值每周 +1）按非线性曲线（线性度 <code>0.58</code>，越接近 0 越剧烈）恶化。</li>
  <li><strong>触底强降疲劳</strong>：当战争支持度归 <strong>0</strong> 后，每周自动叠加 <code>+8</code> 投降疲劳（上限 <code>+200</code>），最终压垮除 -1000 硬阻挡外的一切抵抗意愿！</li>
</ul>
"""
            },
        ],
        "redlines": [
            ("75% / -50%", "军官比例红线", "军官低于理想值 75% 即扣攻防，缺光时全军攻防直接腰斩。"),
            ("90% / -80%", "1.15 护航屏蔽与停港省费", "满护航转移 90% 主力舰受火；舰队停泊维护物资立省 80%。"),
            ("-75% 吞吐", "1.15 满封锁杀伤", "封锁 100% 砍掉敌方 75% 世界市场接入、航线与渔船/船厂吞吐。"),
            ("0–25–75–100", "1.15 新战争支持度区间", "已从旧版 ±100 改为 0–100！≤25 进红区惩罚，归 0 每周 +8 投降疲劳。"),
        ],
        "discussion": {
            "title": "1.15.3 陆海军事配兵建议",
            "html": """
<ul>
  <li><strong>Q：为什么我的无畏舰/战列舰队打不过 AI 的小船混编队？</strong><br>A：1.15.3 极度看重 <strong>护航 (Screening)</strong> 与 <strong>命中率</strong>：缺乏驱逐舰/巡洋舰护航的主力舰会被集火且吃满无护航增伤；同时大炮打高速小船未命中率极高（最高 90% 擦弹）。务必保持护航值 ≥ 全队总易损度！</li>
</ul>
"""
        },
        "quick_links": [
            ("41 陆军兵种与 1.15 舰型参数全表", "ledgers.html#military_units"),
            ("海军威胁条约模拟器", "treaty-calc.html"),
        ],
    },
    {
        "id": "ch10",
        "num": "10",
        "slug": "ch10-culture-versions.html",
        "pillar": "culture",
        "title": "文化接受度、民族觉醒与 1.15.3 版本甄别手册",
        "en": "Cultural Acceptance, National Awakening & Version Audit (1.0–1.15.3)",
        "subtitle": "整理 1.8–1.15.3 文化接受度(0–100)、文化狂热与民族觉醒机制、整合州耗时阶梯(2/5/10/15/25年)，并集中甄别社区旧攻略中已完全过时的 10 大版本陷阱！",
        "engine": "公民权/宗教法 + 文化社区适应 → 接受度(0–100) → 控制工资、晋升资格(×0.1)、移民门槛(≥30)与文化狂热(≥25 民族觉醒)。",
        "upstream": [
            ("公民权与宗教法律", "ch05-politics-laws.html", "决定不同文化血统/语言/传统的接受度基础分"),
            ("识字率与战争伤亡", "ch01-pop-ledger.html", "识字率(+35)、学者(+25)与战争伤亡(+30)共同推高文化狂热"),
        ],
        "downstream": [
            ("同化与归化速率", "ch01-pop-ledger.html", "基础月同化 0.2%、改信 0.2%（未整合州 ×0.1），狂热越高越难同化"),
            ("国家事件与日志链", "events.html", "民族觉醒、春之觉醒、独立运动与历史日志互相触发"),
        ],
        "sections": [
            {
                "id": "acceptance-fervor",
                "title": "10.1 文化接受度 (0–100)、整合州时间与民族觉醒",
                "en": "Cultural Acceptance, State Incorporation & National Awakening",
                "html": """
<ul>
  <li><strong>接受度关键阈值</strong>：
    <ul>
      <li><code>&lt; 30</code>：禁止大规模移民至该州（<code>MIN_REQUIRED_ACCEPTANCE_FOR_MIGRATION = 30</code>）；</li>
      <li><code>&lt; 60</code>：在殖民奴隶制下可能被奴役（<code>COLONIAL_SLAVERY_ACCEPTANCE_THRESHOLD = 60</code>）；低于 4 级接受度时高阶职业（资本家/学者/官僚/军官）晋升资格速度 <strong>×0.1</strong>！</li>
      <li>新迁入的文化社区自带 <code>-30%</code> 适应期扣减，每月衰减 <code>0.25</code> 点。</li>
    </ul>
  </li>
  <li><strong>整合州耗时阶梯（<code>00_defines.txt</code> 第 56–62 行）</strong>：
    <table class="data-table">
      <thead><tr><th>目标州本土文化与本国主流文化关系</th><th>基准整合耗时</th></tr></thead>
      <tbody>
        <tr><td>主流文化本土 (Same Culture)</td><td><strong>2 年</strong></td></tr>
        <tr><td>同血统且同语言 (Same Heritage &amp; Language)</td><td><strong>5 年</strong></td></tr>
        <tr><td>同血统或同语言 (Same Heritage or Language)</td><td><strong>10 年</strong></td></tr>
        <tr><td>同特征组 / 同传统 (Same Trait Group / Tradition)</td><td><strong>15 年</strong></td></tr>
        <tr><td>完全无共同特征 (No Match)</td><td><strong>25 年</strong></td></tr>
      </tbody>
    </table>
    <em>注：任何修正最多只能把整合耗时缩短到基准的 10%（<code>INCORPORATION_TIME_MIN_MULTIPLIER = 0.1</code>）。</em>
  </li>
  <li><strong>文化狂热 (Cultural Fervor) 与民族觉醒</strong>：狂热上限 100，由识字率（最高 +35）、战争伤亡（最高 +30）、学者（最高 +25）、民族主义/泛民族主义科技（各 +5）推高，接受度每点降 -0.05。狂热 <strong>≥ 25</strong> 后即可能爆发持续 10 年（120 月）的<strong>民族觉醒</strong>（狂热立刻再 +20），并大幅压低同化率、推高属国自由渴望！</li>
</ul>
"""
            },
            {
                "id": "version-audit",
                "title": "10.2 必看！社区旧攻略 vs Vic3 1.15.3 (Ivan-Chai) 版本陷阱甄别表",
                "en": "Outdated Community Guide Myths vs 1.15.3 Ground Truth",
                "html": """
<p>网上（贴吧、B站、Reddit、部分未更新的 Wiki 页面）大量流传着 1.2–1.9 时期的旧机制攻略，<strong>在 1.15.3 中已经完全失效甚至南辕北辙</strong>。请务必以本表甄别：</p>
<table class="data-table">
  <thead>
    <tr><th>过时旧认知（1.0–1.9 社区老攻略）</th><th>Vic3 1.15.3 (Ivan-Chai) 真实底层源码</th></tr>
  </thead>
  <tbody>
    <tr>
      <td>❌「二元歧视：文化要么接受要么被歧视」</td>
      <td>✅ <strong>0–100 五档接受度体系</strong>（1.8+），细分为血统/语言/传统/宗教多维积分，新移民还有 -30% 社区适应期。</td>
    </tr>
    <tr>
      <td>❌「手动建立一条条贸易路线赚差价、凑护航船」</td>
      <td>✅ <strong>世界市场 + 贸易中心自动贸易体系</strong>（1.9+），靠贸易优势、关税/补贴档位与威望商船博弈，最多 4 个世界市场枢纽。</td>
    </tr>
    <tr>
      <td>❌「造船厂产风帆战列舰/铁甲舰商品供给海军基地」</td>
      <td>✅ <strong>1.15 独立舰船系统</strong>！<code>manowars</code>/<code>ironclads</code> 已废弃，改由独立建造每艘舰船、配护航/装甲/航速改装槽与海军局水手槽，含海峡通行费与海盗系统。</td>
    </tr>
    <tr>
      <td>❌「战争支持度从 +100 掉到 -100 自动投降」</td>
      <td>✅ <strong>1.15 重构为 0–100 区间</strong>！≤25 进入红区非线性惩罚，归 0 后每周累加 +8 投降疲劳直至投降。</td>
    </tr>
    <tr>
      <td>❌「外交条约靠单点外交行动一个个签」</td>
      <td>✅ <strong>双边综合条约系统（36 种可组合条款）</strong>（1.9–1.15），含 1/10/30 随机接受曲线、同类叠加硬上限、续签 <code>bad_faith_factor</code> 与 1.15 海军威胁。</td>
    </tr>
    <tr>
      <td>❌「刷 IG 领袖意识形态全看 01_character_ideologies 几十点权重纯碰运气」</td>
      <td>✅ <strong>政治运动压力 ×1,000 加权 + 服役满 5 年将领/高管声望继承</strong>（1.8–1.15），扶持对应政治运动可直接把目标权重拉到千位数！</td>
    </tr>
    <tr>
      <td>❌「法律请愿运动是临时生成的，改法完就消失」</td>
      <td>✅ <strong>常驻政治运动（41 种）</strong>，按 34%人口+33%军事+33%财富算支持度，持续向 IG 施压并决定立法与内战。</td>
    </tr>
    <tr>
      <td>❌「受抚养人口收入是按工人周薪百分比算的」</td>
      <td>✅ <strong>按固定年薪 <code>dependent_wage</code> 除以 52 周</strong>（多数职业 <code>£0.5/人·年</code>，自给农 <code>£0.25</code>，贵族/资本家 <code>£0</code>），且免征所得税！</td>
    </tr>
  </tbody>
</table>
"""
            },
        ],
        "redlines": [
            ("2/5/10/15/25年", "五档整合耗时", "同文化 2 年，同血统+语言 5 年，单同 10 年，同传统 15 年，无关联 25 年。"),
            ("30 / 60", "移民与奴役接受度线", "<30 禁止大移民，<60 殖民奴隶制可奴役；<4 档高阶晋升慢 10 倍。"),
            ("25 狂热", "民族觉醒触发线", "文化狂热 ≥25 即可触发持续 10 年的民族觉醒，抵抗同化并抬高自由渴望。"),
            ("1.15.3 校验", "Ivan-Chai 实机基准", "本典全部 2,717 条 defines、36 条约、48 意识形态与 2,918 条日志事件均直采自 1.15.3。"),
        ],
        "discussion": {
            "title": "使用事件/日志查看器追踪国家专属路线",
            "html": """
<p>Vic3 1.15.3 拥有高达 <strong>449 条日志条目、2,407 个事件与 62 项决议</strong>（覆盖 193 个国家标签，包含最新 DLC 的西班牙/古巴/俄国/日本/奥斯曼/大清/印度/巴西/法国/美国全套路线）。请直接打开 <a href="events.html"><strong>国家事件与日志关联查看器</strong></a>，按国家筛选并一键追踪上下游触发链！</p>
"""
        },
        "quick_links": [
            ("★ 国家事件与日志关联查看器 (2,918条)", "events.html"),
            ("621 词条双语百科词典", "glossary.html"),
            ("全局概念因果星图", "map.html"),
        ],
    },
]
