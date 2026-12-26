# -*- coding: utf-8 -*-
"""
Victoria 3 1.15.3 (Ivan-Chai) Compendium — Chapters 6 to 10.
Deep-dive mechanics for Character Ideology Weights, Diplomatic Treaties & Renewal,
Power Blocs, Subject Liberty Desire & Plays, Military & 1.15 Naval Ship System, Culture & Version Audit.
"""

CHAPTERS_6_10 = [
    {
        "id": "ch06",
        "num": "06",
        "slug": "ch06-character-ideology.html",
        "pillar": "politics",
        "title": "人物系统与意识形态几率机制全解",
        "en": "Characters, Prominence & Ideology Generation Probability Engine",
        "subtitle": "拆解人物意识形态抽取公式：合法候选池、各意识形态差异化顺逆法律步长(±17/±25/±9/±7)、政治运动压力加权(+1,000)、潜在继任者逐人声望×职位(历史人物单人 ×2.0)，并附「稳定刷出市场自由地主」5 步实操。",
        "engine": "合法候选池(IG池 + 施压运动扩展) → 逐项计算有效权重 = 基础脚本权重(差异化顺逆法律/事件路线/满意度) + 1,000×运动压力 + [仅下任IG领袖] Σ(单人声望 × 职位权重 × 单人历史倍率) → 归一化概率 P(i) = W(i) / ΣW。",
        "upstream": [
            ("利益集团与政治运动", "ch05-politics-laws.html", "IG 满意度、施压运动支持度直接主导 +1000 运动压力项"),
            ("现行法律与科技", "ch05-politics-laws.html", "决定解锁哪些意识形态（如证券交易所解锁市场自由），以及顺逆法律调权"),
        ],
        "downstream": [
            ("立法通过率与改革路线", "ch05-politics-laws.html", "IG 领袖个人意识形态可逆转整个集团立场（如地主出市场自由）"),
            ("统治者权威与选举势头", "ch05-politics-laws.html", "统治者人气转权威力，党魁人气转选举势头"),
        ],
        "sections": [
            {
                "id": "ideology-formula",
                "title": "6.1 人物意识形态生成的完整概率公式",
                "en": "Complete Character Ideology Probability Formula",
                "html": """
<p>当游戏动态生成新人物（包括 <strong>IG 领袖、将领、海军上将、煽动者、高管、非预设继承人</strong>）且未在历史模板中指定固定意识形态时，引擎按三步确定其个人意识形态：</p>

<h4>第一步：筛选合法候选池</h4>
<ol>
  <li><strong>利益集团固有池</strong>：每个利益集团预设默认人物意识形态列表（例如实业家默认含温和、市场自由、贸易保护；知识分子含温和、共和、激进、改良、主权、人道、乌托邦等）。</li>
  <li><strong>政治运动与通用池扩展</strong>：48 种人物意识形态中凡满足国家条件与对应角色条件的均进入候选池；若某政治运动正在对该 IG 施压，其对应意识形态会被同步纳入高权重池。</li>
  <li><strong>煽动者特例</strong>：煽动者永不抽中温和主义者，且其主张必须与本国现行法律存在冲突。</li>
</ol>

<h4>第二步：计算每项意识形态的总权重 <code>W(i)</code></h4>
<div class="formula-box">
  W(i) = W<sub>script</sub>(i) + 1,000 × P<sub>mov</sub>(i, IG) + W<sub>succ</sub>(i)<br>
  W<sub>succ</sub>(i) = Σ<sub>k ∈ i</sub> ( Prom<sub>k</sub> × r<sub>role,k</sub> × m<sub>hist,k</sub> ) &nbsp;&nbsp;[仅在抽取下任 IG 领袖时计入]
</div>
<ul>
  <li><code>W<sub>script</sub>(i)</code>：基础脚本权重（基础分 + 顺逆法律加减 + 集团满意度与路线修正，见 6.2）。</li>
  <li><code>P<sub>mov</sub>(i, IG)</code>：支持意识形态 <code>i</code> 的政治运动对该 IG 的施压占比（满 100% 压力加 <code>+1,000</code> 权重）。</li>
  <li><code>Prom<sub>k</sub></code>、<code>r<sub>role,k</sub></code>、<code>m<sub>hist,k</sub></code>：潜在继任者 <code>k</code> 的个人声望、职位权重及历史人物倍率（历史人物 <code>2.0</code> 仅乘在对应人物自身声望上，普通候选人为 <code>1.0</code>）。</li>
  <li>最终抽中概率为归一化权重比 <code>P(i) = W(i) / Σ W(j)</code>；若所有候选权重均为 0，回退至温和主义者；未满 16 岁儿童固定为儿童意识形态，满 16 岁重抽。</li>
</ul>
"""
            },
            {
                "id": "script-weight-breakdown",
                "title": "6.2 第一项：脚本基础权重与各意识形态差异化法律步长",
                "en": "Script Weight Breakdown & Per-Ideology Law Coefficients",
                "html": """
<p>不同意识形态的法律顺逆加减步长彼此独立，不能一概按固定值估算：</p>
<table class="data-table">
  <thead>
    <tr><th>权重构成</th><th>精确数值规则</th><th>典型意识形态实测对照</th></tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>① 基础分</strong></td>
      <td>温和 <code>50</code>；主流意识形态 <code>100</code>；共产/先锋/无政/法西斯/实证/和平/沙文 <code>50</code>；乌托邦/小攘夷 <code>25</code>；技术反动 <code>10</code>；特定历史派系 <code>200</code>；杰克逊民主党 <code>300</code>。</td>
      <td>温和派基础分 <code>50 + 100 × 全国效忠率</code>；将领/上将抽非 IG 领袖时温和额外 <code>+50</code>。</td>
    </tr>
    <tr>
      <td><strong>② 差异化法律顺逆加减权</strong></td>
      <td>国家每实行 1 条该意识形态<strong>最反对的法律</strong>则加权；每实行 1 条<strong>最赞成的法律</strong>则减权。</td>
      <td>• <strong>传统主义者</strong>：每条 <code>±17</code><br>• <strong>共和主义者</strong>：每条 <code>±25</code><br>• <strong>激进主义者</strong>：每组条件 <code>±9</code>（上限 6 组）<br>• <strong>市场自由派</strong>：每条 <code>±7</code>，且硬性要求已研究<strong>证券交易所</strong>、1836 年后实业家不得边缘化（地主/小资/实业家可出）。</td>
    </tr>
    <tr>
      <td><strong>③ 集团满意度调权</strong></td>
      <td>温和主义者在 IG 不满（<code>≤ -5</code>）时 <code>-25</code>，开心（<code>≥ +5</code>）时 <code>+25</code>。</td>
      <td>安抚 IG 可提高温和派权重；压低满意度有助于刷出改革或激进派领袖。</td>
    </tr>
    <tr>
      <td><strong>④ 历史事件与路径锁定 (×0.1)</strong></td>
      <td>若该 IG 经由事件或日志确立意识形态路线（如选择共产或法西斯路线），对立意识形态权重乘以 <code>×0.1</code>。</td>
      <td>全部 48 种意识形态触发条件与脚本见 <a href="ledgers.html#character_ideologies">48 人物意识形态全表</a>。</td>
    </tr>
  </tbody>
</table>
"""
            },
            {
                "id": "movement-pressure",
                "title": "6.3 政治运动压力 (+1,000)、声望继承与「市场自由地主」5 步实操",
                "en": "Movement Pressure (+1000), Prominence Succession & Market Liberal Walkthrough",
                "html": """
<ul>
  <li><strong>政治运动压力项（满额 <code>+1,000</code>）</strong>：某政治运动对该 IG 的压力每达 100%，给对应意识形态直接加 <code>+1,000</code> 权重（25% 压力即有 +250，远超常规基础分）。运动在某 IG 内获得 <code>≥ 10%</code> 影响力支持即成为施压运动，每 IG 最多同时受 <strong><code>3</code> 个</strong>运动施压（若 3 个席位已被保皇/宗教等旧运动占满，须先镇压冗余运动腾出席位）。</li>
  <li><strong>潜在继任者声望继承（仅限 IG 领袖换届）</strong>：IG 领袖死亡、退位或被流放时，属于该 IG 的<strong>已服役满 5 年的将领/上将</strong>、公司高管、政治人物与煽动者，会将其 <code>声望 × 职位权重 × [历史人物 ×2.0]</code> 累加到自身所持意识形态权重上。</li>
</ul>

<h4>实操流程：稳定刷出「市场自由派地主」</h4>
<ol>
  <li><strong>① 满足双硬门槛</strong>：优先研发<strong>证券交易所</strong>，并确保<strong>实业家未陷入边缘化（Clout ≥ 5%）</strong>——1836 年后实业家边缘化会直接锁死市场自由派资格。</li>
  <li><strong>② 保留反对法律加权</strong>：传统主义、农奴制、重商主义、消费税制等均为市场自由派最反对法律（每条 <code>+7</code>），刷出前不必过早逐条改掉。</li>
  <li><strong>③ 引入自由派运动施压</strong>：扶持市场自由/自由主义运动，并清理占满地主 3 个施压席位的保守旧运动，一旦进入施压即可注入数百点权重。</li>
  <li><strong>④ 培养满阶将领或公司高管</strong>：招募带「市场自由」的地主将领升至满阶并服役满 <strong>5 年</strong>（或通过地主系公司产生市场自由高管）垫高声望项。</li>
  <li><strong>⑤ 压低地主满意度后流放旧领袖</strong>：先令地主处于不满（<code>≤ -5</code>）砍掉温和派 <code>-25</code>，再流放旧领袖，抽中市场自由派的概率通常可达 <strong>60%–85%</strong>。</li>
</ol>
"""
            },
            {
                "id": "character-lifecycle",
                "title": "6.4 人物寿命正态分布、特质生成与煽动者刷新周期",
                "en": "Life Expectancy, Trait Gain & Agitator Spawn Intervals",
                "html": """
<ul>
  <li><strong>寿命正态分布</strong>：基准健康（1.0）下，人物寿命服从正态分布 <code>μ = 75 岁, σ = 5 岁</code>（截断于 <code>[60, 90]</code> 岁）。健康低于 1.0 时每少 1.0 扣减 <code>30 × [0.5–1.5]</code> 年；高于 1.0 时每多 1.0 增加 <code>15 × [0.5–1.5]</code> 年。</li>
  <li><strong>特质成长</strong>：普通上限为性格 2 个 + 技能 2 个 + 状态 2 个（总预期特质值上限 12.0），每周预期值基础增长 <code>0.25/100</code>（强权政客/统治者 +0.1/100），掷百分骰低于 <code>预期值 - 当前值</code> 即获新特质。</li>
  <li><strong>煽动者生成间隔</strong>：0% 识字率平均每 <code>12 年</code> 刷 1 名，100% 识字率缩短至每 <code>2 年</code> 刷 1 名。</li>
  <li><strong>招募池刷将规律</strong>：将领招募池固定 3 人，超过 <code>55 岁</code> 移出池；边缘 IG 评分 -50，历史将领 +50（权重 ×2），与池内已有同 IG 扣 -40。</li>
</ul>
"""
            },
        ],
        "redlines": [
            ("+1,000", "政治运动施压权重", "政治运动 100% 压力直接加 1,000 权重，显著高于百位数基础分。"),
            ("±17/25/9/7", "差异化法律调权步长", "传统±17、共和±25、激进±9(限6组)、市场自由±7(需证券交易所)。"),
            ("5 年 / 单人×2", "将领接班与历史倍率", "将领须服役满 5 年才参与竞选；历史人物 ×2.0 仅作用于该人物自身声望。"),
            ("12 年 → 2 年", "煽动者刷新周期", "0% 识字率 12 年一刷，100% 识字率 2 年一刷；煽动者永不抽温和派。"),
        ],
        "discussion": None,
        "quick_links": [
            ("人物意识形态概率实时模拟器", "lab.html#calc"),
            ("48 种人物意识形态权重全表", "ledgers.html#character_ideologies"),
            ("41 种政治运动与对应意识形态表", "ledgers.html#political_movements"),
        ],
    },
    {
        "id": "ch07",
        "num": "07",
        "slug": "ch07-treaties.html",
        "pillar": "diplomacy",
        "title": "外交基础、外交态度、常规行动与条约机制",
        "en": "Diplomacy Fundamentals, Interest Tiers, AI Attitudes, Diplomatic Actions & Treaties",
        "subtitle": "全面拆解外交系统完整链路：国际地位与影响力容量、六档战略利益等级与介入度、七档外交关系与 14 种 AI 外交态度、外交诱因与常规外交行动（宿敌/禁运/义务/停战/游说团），以及双边外交条约的意愿分算法、续签规则与海军威胁。",
        "engine": "国际地位与战略利益等级决定外交权限与影响力容量 → 关系、恶名与外交诱因驱动 AI 态度与游说团 → 经常规外交行动与 36 项条约条款博弈（1 / 10 / 30 接受曲线、续签与海军威胁）重塑国际格局。",
        "upstream": [
            ("国内政治与游说团", "ch05-politics-laws.html", "亲/反外游说团直接改变外交维护费(±50%)、条约底分(±30)与宿敌收益"),
            ("国家集团、恶名与博弈", "ch08-blocs-plays.html", "恶名档位放大外交维护费(+25%~+100%)、压低条约意愿并触发包围网"),
            ("陆海军力与威望", "ch09-military-naval.html", "决定国际地位、战略介入度、军力威慑与炮舰海军威胁"),
        ],
        "downstream": [
            ("贸易优势与外国投资", "ch03-market-trade.html", "战略利益等级、贸易特权、条约港与禁运直接重塑世界市场贸易优势"),
            ("国家集团杠杆与属国", "ch08-blocs-plays.html", "条约与外交协定生成杠杆，关系与义务直接左右属国自由渴望与博弈站队"),
        ],
        "sections": [
            {
                "id": "diplo-capacity-interests",
                "title": "7.1 国际地位、影响力容量与六档战略利益等级",
                "en": "Country Rank, Influence Capacity & 6-Tier Strategic Interests",
                "html": """
<p>任何跨国互动都建立在两项基础设施之上：一是用于维持外交协定与条约的<strong>影响力 (Influence)</strong>，二是决定本国能在哪些地区开展外交、殖民与贸易的<strong>战略利益等级 (Interest Tiers)</strong>。</p>

<h4>1) 国际地位 (Country Rank) 与影响力容量</h4>
<p>国家的基础影响力为 <code>100</code>，其余主要来自国际地位（受威望排名驱动）及宣布宿敌收益。不同国际地位同时决定他国与你签署协定/条约时的维护费倍率：</p>
<table class="data-table">
  <thead>
    <tr><th>国际地位</th><th>位阶值</th><th>基础影响力</th><th>外交博弈行动点</th><th>他国签协定/条约维护倍率</th><th>关键附加效应</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>列强</strong> (Great Power)</td><td><code>7</code></td><td><code>+1,000</code></td><td><code>+100</code></td><td><code>×2.0</code></td><td>贷款利率 <code>-50%</code>；免费特许权 <code>+1</code>；杠杆抗性 <code>+1,000</code>；移民吸引 <code>+25%</code></td></tr>
    <tr><td><strong>主要强权</strong> (Major Power)</td><td><code>6</code></td><td><code>+750</code></td><td><code>+75</code></td><td><code>×1.5</code></td><td>贷款利率 <code>-25%</code>；杠杆抗性 <code>+750</code>；移民吸引 <code>+10%</code></td></tr>
    <tr><td><strong>未受认可主要强权</strong></td><td><code>5</code></td><td><code>+750</code></td><td><code>+75</code></td><td><code>×1.0</code></td><td>科技传播 <code>-15%</code>；贷款利率 <code>+50%</code>；主动征服恶名 <code>+50%</code>、挨打 <code>-30%</code></td></tr>
    <tr><td><strong>次要强权</strong> (Minor Power)</td><td><code>4</code></td><td><code>+600</code></td><td><code>+60</code></td><td><code>×1.0</code></td><td>杠杆抗性 <code>+500</code>；煽动者槽 <code>+1</code></td></tr>
    <tr><td><strong>未受认可区域强权</strong></td><td><code>3</code></td><td><code>+600</code></td><td><code>+60</code></td><td><code>×0.75</code></td><td>科技传播 <code>-20%</code>；贷款利率 <code>+75%</code>；主动恶名 <code>+40%</code>、挨打 <code>-40%</code></td></tr>
    <tr><td><strong>无足轻重 / 未受认可普通</strong></td><td><code>2 / 1</code></td><td><code>+500</code></td><td><code>+50</code></td><td><code>×1.0 / ×0.5</code></td><td>贷款利率 <code>+25% / +100%</code>；杠杆抗性 <code>+250</code></td></tr>
  </tbody>
</table>
<ul>
  <li><strong>影响力盈余与赤字</strong>：保持影响力盈余提供最高 <strong><code>+25%</code> 恶名衰减</strong>与 <strong><code>+25%</code> 杠杆生成</strong>（按盈余占比缩放）；陷入影响力赤字则会遭受最高 <strong><code>-50%</code> 国家威望</strong>惩罚，可能导致国际地位降级。</li>
  <li><strong>恶名与游说团对维护费的放大/折减</strong>：我方恶名处于臭名昭著（<code>≥25</code>）、声名狼藉（<code>≥50</code>）、众矢之的（<code>≥100</code>）时，全部外交协定维护费分别上浮 <strong><code>+25% / +50% / +100%</code></strong>（破坏关系除外）；国内亲/反外游说团则按其政治影响力增减对目标国条约/协定的维护费（每 <code>1%</code> Clout 变动 <code>1%</code>，封顶 <strong><code>±50%</code></strong>）。全部影响力与恶名衰减修正来源见 <a href="metrics.html#infamy_leverage"><strong>核心数值反查器 → 恶名与杠杆</strong></a>。</li>
</ul>

<h4>2) 战略利益等级 (Interest Tiers) 与介入度 (Involvement)</h4>
<p>国家在每个战略区域（Strategic Region）拥有 <code>0–10,000</code> 的<strong>介入度 (Involvement)</strong>，据此划分为 <strong>6 档利益等级</strong>。首都所在战略区域永远不会低于 3 级「颇具影响」。</p>
<ul>
  <li><strong>目标介入度来源</strong>：首都所在区 <code>+2,500</code>；拥有领土或宣称 <code>1,500–7,500</code>（每项宣称按 <code>0.20</code> 州权重计）；区域 GDP 占比最高 <code>+2,500</code>；驻扎陆军最高 <code>+5,000</code>（按攻防之和 <code>×0.33</code>）；海军投射最高 <code>+2,500</code>（<code>×1.0</code>）；区内条约与协定合计最高 <code>+5,000</code>；每名非属国国家集团成员 <code>+2,500</code>；以及陆地相邻的高等级战略区域自动外溢（3/4/5 级分别向邻区提供 <code>300 / 600 / 1,200</code> 目标介入度）。</li>
  <li><strong>演化与降级保护</strong>：当前介入度每周向目标值按差值的 <code>2%</code> 增长（每周最低 <code>+10</code>），高于目标时每周衰减 <code>-20</code>；每次升级后享有 <code>30 天</code> 防降级宽限期。</li>
</ul>
<table class="data-table">
  <thead>
    <tr><th>利益等级（官方中文）</th><th>介入度区间</th><th>区外/区内贸易优势</th><th>杠杆倍率</th><th>战争目标恶名</th><th>解锁的核心外交与殖民权限</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>0 · 无</strong> (None)</td><td><code>0 – 99</code></td><td>出口 <code>-50</code> / 进口 <code>0</code></td><td><code>-50%</code></td><td><code>+25%</code></td><td>仅边缘接触，不可在该区发起/加入博弈、不可殖民</td></tr>
    <tr><td><strong>1 · 边缘存在</strong> (Observant)</td><td><code>100 – 999</code></td><td><code>0 / 0</code></td><td><code>-25%</code></td><td><code>+25%</code></td><td>消除出口贸易惩罚，开始接收海峡军事封锁诱因</td></tr>
    <tr><td><strong>2 · 积极参与</strong> (Engaged)</td><td><code>1,000 – 2,499</code></td><td><code>+10 / +10</code></td><td><code>0%</code></td><td><code>+10%</code></td><td><strong>核心门槛</strong>：允许发起与加入外交博弈、签署防御条约/保证独立/外国投资权、开启殖民（殖民度满 <code>50%</code> 自动生宣称）</td></tr>
    <tr><td><strong>3 · 颇具影响</strong> (Influential)</td><td><code>2,500 – 4,999</code></td><td><code>+25 / +25</code></td><td><code>0%</code></td><td><code>0%</code></td><td>新增签署<strong>同盟</strong>、<strong>支持独立</strong>、未整合州「建立传教团」法令、对分散国家主张殖民宣称（向邻区外溢 <code>300</code>）</td></tr>
    <tr><td><strong>4 · 无孔不入</strong> (Pervasive)</td><td><code>5,000 – 8,999</code></td><td><code>+50 / +50</code></td><td><code>+25%</code></td><td><code>0%</code></td><td>扩展至可对<strong>未受认可国家</strong>主张殖民宣称（向邻区外溢 <code>600</code>）</td></tr>
    <tr><td><strong>5 · 霸权支配</strong> (Hegemonic)</td><td><code>9,000 – 10,000</code></td><td><code>+100 / +100</code></td><td><code>+50%</code></td><td><strong><code>-20%</code></strong></td><td>该区域本国州<strong>法令消耗 <code>-20%</code></strong>，对区内目标发动战争恶名直降 <code>-20%</code>（向邻区外溢 <code>1,200</code>）</td></tr>
  </tbody>
</table>
"""
            },
            {
                "id": "relations-attitudes",
                "title": "7.2 外交关系 (Relations)、AI 态度 (Attitude) 与外交诱因",
                "en": "Diplomatic Relations Tiers, All 14 AI Attitudes & Diplomatic Catalysts",
                "html": """
<p>理解 AI 外交行为的关键，在于区分<strong>「外交关系」</strong>与<strong>「AI 态度」</strong>：前者是两国共享的双向数值，后者是 AI 单方面基于地缘利益、实力对比、恶名与战略倾向做出的定性立场。</p>

<h4>1) 外交关系七档制（<code>-100</code> 至 <code>+100</code>）</h4>
<table class="data-table">
  <thead>
    <tr><th>关系档位（官方中文）</th><th>数值区间</th><th>外交条约底分</th><th>外交博弈站队权重</th><th>关键交互红线</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>亲密</strong> (Friendly)</td><td><code>+80 ~ +100</code></td><td><code>+10</code></td><td><code>+50</code></td><td>属国自由渴望 <code>-0.20/周</code>；同盟/防御条约可推升至此</td></tr>
    <tr><td><strong>友善</strong> (Amicable)</td><td><code>+50 ~ +79</code></td><td><code>+5</code></td><td><code>+25</code></td><td>「改善关系」行动自动上限；属国自由渴望 <code>-0.10/周</code>（仅打平基础增长）</td></tr>
    <tr><td><strong>善意</strong> (Cordial)</td><td><code>+20 ~ +49</code></td><td><code>0</code></td><td><code>+10</code></td><td>达到 <code>+20</code> 自动解除「宿敌」状态，且禁止常规主动进攻</td></tr>
    <tr><td><strong>中立</strong> (Neutral)</td><td><code>-19 ~ +19</code></td><td><code>0</code></td><td><code>0</code></td><td>大多数无历史纠葛国家的默认开局区间</td></tr>
    <tr><td><strong>较差</strong> (Poor)</td><td><code>-49 ~ -20</code></td><td><code>0</code></td><td><code>-10</code></td><td>宿敌持续恶化的最低下限（<code>-20</code>）；允许发动部分敌对行动</td></tr>
    <tr><td><strong>冷漠</strong> (Cold)</td><td><code>-79 ~ -50</code></td><td><code>0</code></td><td><code>-25</code></td><td>「破坏关系」行动自动下限（<code>-50</code>）；海峡关闭/重度海盗不满可压至此</td></tr>
    <tr><td><strong>敌意</strong> (Hostile)</td><td><code>-100 ~ -80</code></td><td><code>0</code></td><td><code>-50</code></td><td>极大推高 AI 敌对目标分（<code>+100</code>），易被驱逐外交官或纳入敌方阵营</td></tr>
  </tbody>
</table>
<p><em>变动机制</em>：「改善关系」（耗 <code>150</code> 影响力）与「破坏关系」（耗 <code>100</code> 影响力）均按每日 <code>±3</code> 进度累积，每满 <code>100</code> 进度（约 33 天）关系变动 <code>±1</code> 点，分别在 <code>+50</code> 与 <code>-50</code> 封顶；突破 <code>±50</code> 需依赖持续性条约（如同盟每日 <code>+1.5</code> 进度推至 <code>+80</code>）、兑现义务（<code>+30</code>）、驱逐外交官（<code>-30</code>）或历史事件。</p>

<h4>2) 14 种 AI 外交态度全解（10 种独立国态度 + 4 种属国态度）</h4>
<p>AI 对每个相关国家维护多套内部目标评分（交好、敌视、保护、征服、附庸等，强目标阈值 <code>100</code>、弱目标阈值 <code>50</code>），最终映射为下表 14 种态度之一：</p>
<table class="data-table">
  <thead>
    <tr><th>分类</th><th>官方态度名</th><th>AI 对你的战略定位与典型行为</th><th>条约底分</th><th>博弈站队 / 统合分</th></tr>
  </thead>
  <tbody>
    <tr><td rowspan="4"><strong>友好系</strong></td><td><strong>和善</strong> (Genial)</td><td>视你为理想盟友，主动寻求防御条约与同盟</td><td><code>+20</code></td><td>博弈 <code>+25</code> / 统一 <code>+50</code></td></tr>
    <tr><td><strong>合作</strong> (Cooperative)</td><td>视你为潜在友邦，乐于改善关系与签署经贸条约</td><td><code>+10</code></td><td>博弈 <code>+15</code> / 统一 <code>+25</code></td></tr>
    <tr><td><strong>和解</strong> (Conciliatory)</td><td>认为先前敌对是误判，主动缓和关系并解除宿敌</td><td><code>+20</code></td><td>博弈 <code>+10</code> / 统一 <code>0</code></td></tr>
    <tr><td><strong>保护</strong> (Protective)</td><td>视你为需要庇护的弱国，愿在博弈中保你或提议收为保护国</td><td><code>+10</code></td><td>博弈 <code>+25</code> / 统一 <code>-50</code></td></tr>
    <tr><td rowspan="2"><strong>观望系</strong></td><td><strong>谨慎</strong> (Cautious)</td><td>认为与自身利益相关，但尚未决定视你为友或为敌</td><td><code>-10</code></td><td>博弈 <code>0</code> / 统一 <code>-25</code></td></tr>
    <tr><td><strong>不感兴趣</strong> (Disinterested)</td><td>无利益交集，极少主动发起或接受非互惠外交提议</td><td><code>0</code></td><td>博弈 <code>0</code> / 统一 <code>-25</code></td></tr>
    <tr><td rowspan="4"><strong>敌对系</strong></td><td><strong>警惕</strong> (Wary)</td><td>视你为潜在威胁，抗拒外交合作并四处寻盟防你</td><td><code>0</code></td><td>博弈 <code>-10</code> / 统一 <code>-50</code></td></tr>
    <tr><td><strong>敌视</strong> (Antagonistic)</td><td>视你为现实威胁，亲近你的敌国并在博弈中联手遏制你</td><td><code>-50</code></td><td>博弈 <code>-50</code> / 统一 <code>-100</code></td></tr>
    <tr><td><strong>专横</strong> (Domineering)</td><td>视你为天然附庸，企图迫使你称臣或降低自治度</td><td><code>-50</code></td><td>博弈 <code>-10</code> / 统一 <code>-100</code></td></tr>
    <tr><td><strong>好战</strong> (Belligerent)</td><td>视你为直接征服目标，胜算占优时主动发起战争博弈</td><td><code>-50</code></td><td>博弈 <code>-50</code> / 统一 <code>-100</code></td></tr>
    <tr><td rowspan="4"><strong>属国系</strong></td><td><strong>忠心</strong> (Loyal)</td><td>视宗主为正当保护者，可能接受降低自治甚至和平吞并</td><td><code>+20</code></td><td>博弈 <code>+100</code> / 统一 <code>+100</code></td></tr>
    <tr><td><strong>冷淡</strong> (Aloof)</td><td>安于现状的法理属国，不主动谋独立但抗拒进一步整合</td><td><code>0</code></td><td>博弈 <code>+25</code> / 统一 <code>+25</code></td></tr>
    <tr><td><strong>抗拒</strong> (Defiant)</td><td>视宗主专横，蓄力谋求更高自治但不急于彻底独立</td><td><code>0</code></td><td>博弈 <code>-25</code> / 统一 <code>-50</code></td></tr>
    <tr><td><strong>叛逆</strong> (Rebellious)</td><td>视宗主为压迫者，一旦有外部靠山或胜算即发动独立战争</td><td><code>-50</code></td><td>博弈 <code>-100</code> / 统一 <code>-100</code></td></tr>
  </tbody>
</table>

<h4>3) 外交诱因 (Diplomatic Catalysts) 与 AI 战略切换</h4>
<ul>
  <li><strong>外交诱因（<a href="glossary.html?q=concept_diplomatic_catalyst">官方词条</a>，常称外交催化剂）</strong>：AI 态度不会在平静期无故跳变，而是在发生重大国际变动——<strong>外交诱因</strong>——时重新计算目标分并切换态度（同时有概率催生国内亲/反外游说团）。常见诱因包括：关系跨越档位、缔结或撕毁同盟/条约、宣布宿敌、与对方宿敌交好或结盟、新接壤或丢失边界、发动外交博弈、声望排名被超越、国有化外资建筑、政权意识形态剧变以及关闭海峡。</li>
  <li><strong>AI 三大战略倾向 (AI Strategies)</strong>：每个 AI 国家在行政、外交、政治三个维度各持有一项战略倾向（如「保卫边境」「扩张帝国」「经济帝国主义」等）。每当换届（<code>+100</code>）、成为/失去统一候选人（<code>+100</code>）、通过新法律（<code>+25</code>）、得失领土（<code>+10</code>）或每周 <code>20%</code> 概率自然积累 <code>1</code> 点变更值，累计满 <strong><code>100</code> 点</strong>即重新掷骰切换战略，进而引发一系列外交态度重排。</li>
</ul>
"""
            },
            {
                "id": "diplo-actions-lobbies",
                "title": "7.3 常规外交行动、义务、停战与政治游说团",
                "en": "Diplomatic Actions, Obligations, Truces & Political Lobbies",
                "html": """
<p>除综合双边条约外，日常外交博弈主要依靠单边/双边常规外交行动（全 57 项见 <a href="ledgers.html#diplomatic_actions">外交行动全表</a>）、义务筹码与国内政治游说团协同运作。</p>

<h4>1) 高频常规外交行动精确规则</h4>
<table class="data-table">
  <thead>
    <tr><th>外交行动</th><th>影响力消耗 / 收益</th><th>持续与冷却</th><th>核心实机效果与限制</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>改善 / 破坏关系</strong></td><td>消耗 <code>150 / 100</code></td><td>持续生效</td><td>每日 <code>±3</code> 进度（约 33 天 <code>±1</code> 点），封顶 <code>+50 / -50</code>；破坏关系不受恶名维护倍率放大</td></tr>
    <tr><td><strong>驱逐外交官</strong></td><td>即时行动（无维护）</td><td>持续 <strong><code>60 个月</code></strong></td><td>立刻降 <code>-30</code> 关系、60 个月内禁止对方改善关系并终止支持分离主义；按对方位阶产生 <strong><code>2.5–10</code> 恶名</strong>（列强/主要强权 10、次要/未认可主要 7.5 等）</td></tr>
    <tr><td><strong>宣布宿敌 (Rivalry)</strong></td><td><strong>产出影响力</strong>（基础按位阶，乘 <code>0.25×–2.0×</code>）</td><td>强制至少 <code>12 个月</code></td><td>需科技「国际关系」；按重叠利益区数每级 <code>+0.25</code> 缩放（对低阶国 <code>×0.5</code>，反/亲游说团 <code>±50%</code>）；每日 <code>-1</code> 进度压关系至 <code>-20</code>；对方对我杠杆 <code>-90%</code>；关系达善意 <code>≥20</code> 自动解除</td></tr>
    <tr><td><strong>贸易禁运 (Embargo)</strong></td><td>消耗 <code>100</code></td><td>强制至少 <code>12 个月</code></td><td>需科技「国际贸易」；令对方对本国贸易优势 <code>-100</code>、贸易偏好 <code>÷3</code>；每日 <code>-1</code> 进度降关系；不可禁运在本国享有投资权/贸易特权者或禁运禁用集团成员</td></tr>
  </tbody>
</table>

<h4>2) 义务 (Obligation) 与停战协议 (Truce)</h4>
<ul>
  <li><strong>义务有效期与锁定</strong>：债务、条约或外交博弈拉拢产生的义务持续 <strong><code>120 个月（10 年）</code></strong>（条约承诺的义务在约束期满或签约满 10 年取先者生效）。负有义务期间，债务方<strong>无法对债主发起外交博弈或站队对抗债主</strong>。</li>
  <li><strong>义务的三大用法</strong>：① 在双边条约中兑现或承诺义务（详见 7.4，<code>+30</code> 分）；② 在常规外交行动或外交要求中强行要求履行（<code>+50</code> 接受度），或在外交博弈中拉拢参战（<code>+100</code> 接受度，耗 10 行动点）；③ 直接点击「免除义务」一次性换取 <code>+30</code> 关系。</li>
  <li><strong>背信惩罚 (Repudiated Obligation)</strong>：若债主提出超过 <code>25</code> 恶名的无理要求，拒绝不构成背信；若拒绝合理履行要求，则会背负「背信弃义」惩罚：<strong>威望 <code>-25%</code>、恶名衰减 <code>-25%</code></strong>，且未来向他国开出义务筹码的意愿加分减半（<code>+30 → +15</code>），AI 对你义务的渴求度降至 <code>0.1×</code>。</li>
  <li><strong>停战协议</strong>：常规和平协议生成 <strong><code>60 个月（5 年）</code></strong> 停战，和平解除同盟或共同防御触发 <strong><code>12 个月</code></strong> 停战。停战期间禁止对目标发起进攻性外交博弈。</li>
</ul>

<h4>3) 政治游说团 (Political Lobbies) 的外交杠杆</h4>
<p>当外交诱因触发或外国使用「资助游说团」时，国内 <code>1–3</code> 个利益集团（至少含 1 个非边缘集团）可能组建针对某国的<strong>亲外或反外游说团</strong>：</p>
<ul>
  <li><strong>安抚度与集团满意度</strong>：游说团拥有 <code>[-10, +10]</code> 的安抚度（初始 0，每 <code>1,025</code> 天向 0 衰减 1 点），按 <code>1:1</code> 直接加减所有成员利益集团的满意度。</li>
  <li><strong>四项直接外交数值影响（全部按游说团总 Clout 缩放）</strong>：① 对目标国条约/协定影响力维护费最高 <strong><code>±50%</code></strong>；② 对目标国宿敌影响力产出最高 <strong><code>±50%</code></strong>；③ 国家集团杠杆 <strong><code>±500 × Clout</code></strong>；④ 双边条约接受度静态底分双向合计最高 <strong><code>±30</code></strong>（满足其专项诉求条款时再额外 <strong><code>+50</code></strong>）。</li>
</ul>
"""
            },
            {
                "id": "treaty-mechanics",
                "title": "7.4 外交条约机制：草案校验、静态底分与 36 条款意愿分",
                "en": "Diplomatic Treaties: Draft Validation, Static Acceptance & 36 Articles",
                "html": """
<p>双边综合条约允许两国将经济、军事、领土与法律条款打包谈判，并设定约束期。完整实时试算可使用 <a href="treaty-calc.html"><strong>外交条约意愿模拟器</strong></a>，全部 36 项条款原始脚本见 <a href="ledgers.html#treaty_articles"><strong>36 条约条款速查表</strong></a>。</p>

<h4 id="treaty-thresholds">1) 草案校验、接受曲线 (0 / 10 / 30) 与被拒记忆</h4>
<ol>
  <li><strong>合法性前置校验</strong>：草案不能为空（至少 1 项有效条款）；不能包含互斥条款（如同盟与共同防御互斥）；续签时不可删除无续签权限的锁死条款。</li>
  <li><strong>总意愿分接受曲线</strong>：总分 <strong><code>≤ 0</code></strong> 为 <code>0%</code> 必拒；<strong><code>1 – 29</code></strong> 为随机概率接受（<code>10</code> 分为 <code>50%</code> 中点）；<strong><code>≥ 30</code></strong> 为 <strong><code>100%</code> 必然接受</strong>。</li>
  <li><strong>被拒惩罚与 AI 拼约上限</strong>：提案被拒后 <code>7 天</code> 内不可重发，且 <strong><code>365 天</code></strong> 内 AI 会记住被拒方案——新方案总分若未比上次至少提高 <strong><code>+10</code> 分</strong>，直接承受 <strong><code>-1,000</code> 分</strong>否决。AI 主动提议条约最多打包 <code>6</code> 条，要求对方接受度 <code>≥ 15</code>、己方 <code>≥ 10</code>，默认约束期 <code>5 年</code>。</li>
</ol>

<h4 id="static-acceptance">2) 全局静态意愿底分逐项表</h4>
<div class="formula-box">
  S<sub>total</sub> = S<sub>static</sub> + Σ ( S<sub>inherent,i</sub> + S<sub>context,i</sub> ) + S<sub>oblig</sub> + S<sub>naval</sub>
</div>
<table class="data-table">
  <thead>
    <tr><th>全局静态因子</th><th>精确分值</th><th>生效条件说明</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>基础不情愿值</strong></td><td><code>-10</code></td><td>所有条约固定起步底分</td></tr>
    <tr><td><strong>外交声誉</strong></td><td><code>+外交声誉值</code></td><td>对方非委员会共和国而我方为委员会共和国时，承受双倍社会主义敌意扣分</td></tr>
    <tr><td><strong>AI 对我方态度</strong></td><td>和善/和解/忠心 <code>+20</code>；合作/保护 <code>+10</code>；谨慎 <code>-10</code>；敌视/专横/好战/叛逆 <code>-50</code></td><td>最大基础波动项之一（详见 7.2 态度表）</td></tr>
    <tr><td><strong>宗主国敌对连带</strong></td><td><code>-25</code></td><td>当 AI 为忠心属国，且其最高宗主国对我方呈敌视/好战/专横或宿敌时触发</td></tr>
    <tr><td><strong>外交关系</strong></td><td>友善(≥50) <code>+5</code>；亲密(≥80) <code>+10</code></td><td>低于 <code>+50</code> 时关系本身不给额外加分</td></tr>
    <tr><td><strong>我方恶名</strong></td><td>臭名昭著(≥25) <code>-10</code>；声名狼藉(≥50) <code>-25</code>；众矢之的(≥100) <code>-50</code></td><td>按我方恶名档位阶梯扣分</td></tr>
    <tr><td><strong>国际地位差</strong></td><td>我方更高 <code>+10</code>；我方更低 <code>-10</code></td><td>严格大于或小于判定，固定 <code>±10</code></td></tr>
    <tr><td><strong>陆军与海军威慑</strong></td><td>陆军 <code>[-10, +20]</code>（不接壤封顶 <code>+10</code>）；海军 <code>[-15, +25]</code>（不接壤下限可至 <code>-100</code>）</td><td>仅新签或续签时计入，已生效条约评估退约时不计</td></tr>
    <tr><td><strong>意识形态观点</strong></td><td>正值 <code>min(+0.25×分, +10)</code>；负值 <code>max(+0.5×分, -25)</code></td><td>政体与法律差异大最多扣 <code>-25</code></td></tr>
    <tr><td><strong>双向政治游说团</strong></td><td>AI 国内亲/反我 <code>±50×Clout</code>（上限 <code>±15</code>）；我方国内亲/反 AI <code>±100×Clout</code>（上限 <code>±15</code>）</td><td>双向合计最高 <code>±30</code> 分（专项条款机会另最高 <code>+50</code>）</td></tr>
    <tr><td><strong>纯赠礼 / 等值互换</strong></td><td>纯赠礼 <code>+1,000</code>；双方均得利等值互换 <code>+30</code></td><td>草案非空且满足双向得利条件</td></tr>
    <tr><td><strong>新签公平度惩罚</strong></td><td>若公平度 <code>&lt; 0</code>：<code>clamp(公平度 / 2, -50, -1)</code></td><td>仅新签条约生效；续签跳过此项，改按恶意改约系数核算</td></tr>
    <tr><td><strong>超长约束期断崖</strong></td><td><code>&lt; 50 年</code> 为 <code>0</code>；<code>≥ 50 年</code>：<code>-(25 + clamp(年数, 1, 150))</code></td><td>全局仅扣一次：50 年直扣 <code>-75</code>，99 年直扣 <code>-124</code></td></tr>
    <tr><td><strong>义务筹码</strong></td><td>AI 欠我义务 <code>-40</code>；我欠 AI 或兑现 AI 欠我义务 <code>+30</code>（背信期折半 <code>+15</code>）</td><td>条约承诺义务在约束期满或满 10 年取先者生效</td></tr>
  </tbody>
</table>

<h4 id="article-scores">3) 36 大外交条款分值区间与双向上限速查</h4>
<p>每项条款的意愿分由<strong>固有分</strong>与<strong>上下文/约束期/游说分</strong>叠加而成，部分类别受同类合并双向上限约束：</p>
<table class="data-table">
  <thead>
    <tr><th>外交条款</th><th>付出方 (AI 给) 分值区间</th><th>受惠方 (AI 拿) 分值区间</th><th>同类上限 / 约束期缩放</th></tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>资金转让</strong></td>
      <td><code>-周金额 / 25</code> × GDP/债务/赤字修正；违约中 <code>-1,000</code>；对外输血超收入 20% 额外 <code>-200</code></td>
      <td>基准 <code>B = min(周金额 / 100, 75)</code> × GDP/债务修正</td>
      <td>约束期按基准 <code>B</code> 线性加码：10 年 <code>+0.5B</code>，<strong>15 年及以上封顶 <code>+1.0B</code></strong>（仅加基准 <code>B</code>，非整体翻倍）</td>
    </tr>
    <tr>
      <td><strong>商品输送</strong></td>
      <td>按商品缺口与输量扣分，负向下限 <code>-500</code></td>
      <td>按 AI 市场紧缺度给正分</td>
      <td>双向硬封顶 <strong><code>[-500, +25]</code></strong></td>
    </tr>
    <tr>
      <td><strong>取消关税 / 取消补助金</strong></td>
      <td>基础 <code>-25</code>（孤立主义 <code>-100</code>），主力产出品额外扣分</td>
      <td>按对方产出排名给 <code>+2 ~ +10</code></td>
      <td>硬上限 <strong><code>+20</code></strong></td>
    </tr>
    <tr>
      <td><strong>禁贸世界市场 / 公司垄断</strong></td>
      <td>按受影响贸易与行业规模扣分</td>
      <td>对受益方或垄断公司给正分</td>
      <td>硬上限 <strong><code>+50</code></strong></td>
    </tr>
    <tr>
      <td><strong>外国投资权 / 贸易特权</strong></td>
      <td>放开投资 <code>-10</code>（孤立 <code>-300</code>，破产 <code>+25</code>）；给贸易特权 <code>-25</code></td>
      <td>获投资权 <code>+50</code>；获贸易特权正分；游说机会最高 <code>+50</code></td>
      <td>双向互换可叠加等值互换 <code>+30</code></td>
    </tr>
    <tr>
      <td><strong>保证独立 / 支持独立 / 军事援助</strong></td>
      <td>基础 <code>-10 / -20 / -10</code> + 军力与战略修正</td>
      <td>受保护/受援方正分；同宗主国支持独立 <code>+50</code></td>
      <td>超 5 年每多 1 年：付出方 <code>-2/年</code>（上限 <code>-50</code>），受惠方 <code>+1/年</code>（上限 <code>+25</code>）</td>
    </tr>
    <tr>
      <td><strong>同盟 / 共同防御 (双向)</strong></td>
      <td colspan="2">基础 <code>-10</code>，邻国 <code>+10</code>，共同宿敌每国 <code>+10</code>（上限 <code>+30</code>），同集团 <code>+15</code>，异集团 <code>-25</code>，每已有 1 盟友 <code>-20</code>，未受认可国 <code>-200</code>（共防 <code>-100</code>），游说最高 <code>+50</code></td>
      <td>两者互斥；需利益等级 3（同盟）/ 2（共防）；基础维护 150 / 100 影响力</td>
    </tr>
    <tr>
      <td><strong>地区转让 / 属国转让 / 条约港</strong></td>
      <td>地区 <code>-max(州价值, 100)</code>，海峡州 <code>-500</code>，飞地 <code>-1,000</code>；属国常驻 <code>-1,000</code></td>
      <td>受让方按州或属国价值得正分</td>
      <td>均不可在续签中修改或移除</td>
    </tr>
    <tr>
      <td><strong>船舰转让</strong></td>
      <td>付出方 <code>-7/25 × 建造价值</code>（过时舰船仅 <code>×0.3</code>，易低价甩卖老船）</td>
      <td>买方 <code>+min(7/100 × 建造价值, +75)</code></td>
      <td>硬上限 <strong><code>+100</code></strong>；一次性条款</td>
    </tr>
    <tr>
      <td><strong>受保护国 / 朝贡国 / 海峡与海盗六条款</strong></td>
      <td>受保护/朝贡基础 <code>-200 - 0.05 × 恶名²</code>；海峡/海盗条款 <code>-10 ~ -100</code></td>
      <td>依保护需求、海峡依赖度或海盗损失给正分</td>
      <td>多条款支持配合 7.5 节海军威胁施压</td>
    </tr>
  </tbody>
</table>
"""
            },
            {
                "id": "renegotiation-renewal",
                "title": "7.5 条约续签、到期撤约与海军威胁（炮舰外交）",
                "en": "Treaty Renegotiation, Expiration Withdrawal, Breach & Naval Threat",
                "html": """
<h4>1) 约束期到期撤约 vs 中途违约撕毁</h4>
<ul>
  <li><strong>到期自动延续</strong>：约束期走完后条约不会自动作废，而是无限期延续。此时任一方退出不再承受违约恶名与违约关系暴跌（当 AI 对既有条约的评估跌至 <code>≤ -50</code> 时，会在退出前 30 天发出预警）。</li>
  <li><strong>退约仍执行退出效果</strong>：即使和平到期撤约，条款自带的退出后效依然生效——例如和平解除<strong>同盟</strong>或<strong>共同防御</strong>，仍会触发 <strong><code>12 个月</code> 双向停战</strong>。</li>
  <li><strong>中途强行撕毁</strong>：在约束期未满时单方面撕约，将按剩余年限承受高额违约恶名（如同盟每剩余年 <code>3</code> 点、锁 <code>10–50</code>；共同防御每剩余年 <code>2</code> 点、锁 <code>5–35</code>）与大幅关系恶化（可用 <a href="lab.html#calc">违约恶名计算器</a> 精确测算）。</li>
</ul>

<h4>2) 主动续签 (Renegotiation) 改变的五项底层规则</h4>
<ol>
  <li><strong>恶意改约惩罚</strong>：若重谈方案对 AI 的总价值弱于原条约，立即扣除 <code>-(10 + 2 × 差值)</code>；若对仍在约束期内的历史条约改差，直接 <code>-1,000</code> 否决。</li>
  <li><strong>跳过新签公平度惩罚</strong>：续签界面不计入新签公平度扣分，改以原约对比与新条款净分结算。</li>
  <li><strong>10 项条款续签锁死</strong>：全部 36 条款中有 8 项一次性条款与 <strong>2 项持续条款（条约港、法律承诺）</strong> 不可在续签中修改或删除（欲终止须等约束期满后直接撤约）。</li>
  <li><strong>一次性条款防刷锁</strong>：续签重谈中不能重复套利一次性条款（触发 <code>-1,000</code> 防刷锁）。</li>
  <li><strong>失败零损失 / 成功重置约束期</strong>：AI 拒绝续签时原约毫发无损继续生效；接受续签后新约无缝替换旧约并按新约束期重新计时。</li>
</ol>

<h4 id="naval-threat">3) 海军威胁（炮舰外交）意愿加成公式</h4>
<p>拥有更强海军的国家可对支持炮舰外交的条款（如资金转让、条约港、禁止封锁海峡、免海峡通行费等）附加<strong>海军威胁</strong>（冷却 <code>5 年 = 1,825 天</code>）：</p>
<div class="formula-box">
  S<sub>naval</sub> = clamp( 5 × R<sub>navy</sub>, 5, 25 ) × ( 0.1 + 1.9 × V<sub>navy</sub> ) × m<sub>hist</sub> × m<sub>rank</sub>
</div>
<ul>
  <li><code>R<sub>navy</sub></code>：我方相对目标国的海军力量投射比值；基础威慑项锁在 <code>[5, 25]</code>。</li>
  <li><code>V<sub>navy</sub> ∈ [0, 1]</code>（<strong>目标海军脆弱度</strong>）：<code>0.75 × (对外贸易额 / GDP) + 0.5 × (沿海州 GDP / 总 GDP) + 1.0 × (海军威望 / 总威望)</code>。对依赖海贸的沿海/岛国威力极大，对内陆国几乎无效。</li>
  <li><code>m<sub>hist</sub></code>（<strong>历史威慑系数</strong>）：从未实际发动过炮舰威胁（无历史记录）时默认 <strong><code>1.0</code></strong>；一旦留下历史记录，则按 <code>clamp(历史平均破坏分 / 65, 0.1, 1.5)</code> 缩放——言出必行打穿敌国可达 <code>1.5</code>，光吓唬不动手（破坏分为 0）则跌至 <code>0.1</code>。</li>
  <li><code>m<sub>rank</sub></code>（<strong>位阶折减</strong>）：若我方国际地位低于对方，乘以 <code>0.25</code>；否则为 <code>1.0</code>。</li>
  <li><strong>恶名代价</strong>：基础 <code>5</code> 恶名，威胁列强 <code>×3.0 (15)</code>、主要强权 <code>×2.5 (12.5)</code>、其他受认可国 <code>×2.0 (10)</code>、未受认可主要强权 <code>×1.5 (7.5)</code>。</li>
</ul>
"""
            },
        ],
        "redlines": [
            ("2 级 / 3 级 / 5 级", "战略利益等级核心门槛", "2级(1000)解锁博弈/共防/投资/殖民；3级(2500)解锁同盟/支持独立；5级(9000)战争恶名 -20%。"),
            ("-80 至 +80 / 14 态度", "关系与 AI 态度核心差异", "关系共享且改善/破坏封顶±50；AI 态度为单向定性（敌视/专横/好战条约 -50），受外交诱因切换。"),
            ("1 / 10 / 30 · 15/50 年", "条约接受曲线与约束期", "≤0 必拒，10 分 50%，≥30 必签；资金 15 年按基准 B 翻倍，≥50 年全局扣 -(25+年数)。"),
            ("10 条锁死 / 120 月义务", "续签与义务红线", "条约港与法律承诺在续签中锁死；义务有效 10 年，背信扣 -25% 威望与 -25% 恶名衰减。"),
        ],
        "discussion": None,
        "quick_links": [
            ("外交条约意愿分交互模拟器", "treaty-calc.html"),
            ("全部 36 条约条款分值与上限全表", "ledgers.html#treaty_articles"),
            ("全部 57 项常规外交行动速查表", "ledgers.html#diplomatic_actions"),
            ("核心数值反查：恶名衰减与集团杠杆", "metrics.html#infamy_leverage"),
        ],
    },
    {
        "id": "ch08",
        "num": "08",
        "slug": "ch08-blocs-plays.html",
        "pillar": "diplomacy",
        "title": "国家集团、属国自由渴望、外交博弈与恶名",
        "en": "Power Blocs, Subject Liberty Desire, Diplomatic Plays & Infamy",
        "subtitle": "拆解国际秩序与危机博弈机制：国家集团杠杆(200 邀请资格)与五大集团身份凝聚力表、属国自由渴望每周明细账本、外交博弈三阶段(0–21–80–100)、双分项恶名上限(15+15)及三大退还比例。",
        "engine": "威望与力量投射 → 国家集团杠杆/凝聚力 & 属国自由渴望周增减 → 外交博弈退让信心(Boldness+Confidence) → 恶名双指标(人口+GDP)核算与和平协议。",
        "upstream": [
            ("外交条约与经济依赖", "ch07-treaties.html", "条约直接生成杠杆(如盟约+400)与经济依赖度(0–5)"),
            ("陆海军力投射与 GDP", "ch09-military-naval.html", "军力对比主导博弈信心、退让率与属国自由渴望"),
        ],
        "downstream": [
            ("包围网与恶名惩罚", "ch07-treaties.html", "恶名 25/50/100 依次拉高外交维护费(+25%/+50%/+100%)与条约扣分"),
            ("市场份额与集团原则", "ch03-market-trade.html", "贸易同盟型国家集团共享统一大市场与 4 项满级原则"),
        ],
        "sections": [
            {
                "id": "power-blocs",
                "title": "8.1 国家集团：200 邀请资格线、五大身份凝聚力与权力斗争",
                "en": "Power Bloc Leverage, 5 Identity Cohesion Drivers & Power Struggles",
                "html": """
<ul>
  <li><strong>组建与维持</strong>：仅限位阶 ≥6（列强/主要强权）建立，领袖消耗 <code>500</code> 影响力，至少 <code>2</code> 名成员维持，最多激活 <code>4</code> 项原则（每满 <code>2,000</code> 委任进度获 1 点委任，上限存 3 点）。</li>
  <li><strong>杠杆 (Leverage) 精确机制</strong>：单国总原始杠杆池上限为 <code>1,000</code>，每周向目标漂移 <code>2%</code>（最低 ±1）。净杠杆优势达到 <code>200</code> 是<strong>允许发出邀请入群的资格门槛（并非强制拉入，仍需通过 AI 接受度检定）</strong>。人口杠杆抗性在 <code>1 亿人口</code> 封顶；国内亲/反游说团提供 <code>±500 × Clout</code> 杠杆。全部杠杆与恶名修正来源见 <a href="metrics.html#infamy_leverage"><strong>核心数值反查器 → 恶名与杠杆</strong></a>。</li>
  <li><strong>权力斗争 (Power Struggle)</strong>：非领袖成员威望超领袖 <strong>1.20 倍</strong> 自动发起夺权（跌破 1.15 倍失败），持续 <strong>12 个月</strong>（原创始人 9 个月）即接任领袖。</li>
</ul>

<h4>五大国家集团身份（Power Bloc Identities）凝聚力驱动表</h4>
<table class="data-table">
  <thead><tr><th>集团身份</th><th>核心解锁特权</th><th>凝聚力 (Cohesion) 主要驱动因素</th></tr></thead>
  <tbody>
    <tr><td><strong>贸易同盟 (Trade League)</strong></td><td>成员自动并入领袖统一市场（原关税同盟）</td><td>成员经济依赖度 + 成员贸易/市场一体化，惩罚高关税壁垒</td></tr>
    <tr><td><strong>主权帝国 (Sovereign Empire)</strong></td><td>可对低阶非属国成员直接发动「收为附庸」</td><td>宗主权威与属国低自由渴望 + 成员位阶差，惩罚叛逆属国</td></tr>
    <tr><td><strong>军事条约 (Military Treaty)</strong></td><td>强军事防御与联合作战协同</td><td>成员陆海军实力投射 + 共同盟约/防御条约，惩罚和平主义/军力悬殊</td></tr>
    <tr><td><strong>意识形态联盟 (Ideological Union)</strong></td><td>可对成员发动「强加政体/法律」</td><td>成员与领袖的法律/政体意识形态契合度（差异大则凝聚力暴跌）</td></tr>
    <tr><td><strong>宗教大会 (Religious Convocation)</strong></td><td>强化同教传教、接纳与神圣经济原则</td><td>成员国教一致度 + 教士影响力，严惩政教分离/无神论</td></tr>
  </tbody>
</table>
"""
            },
            {
                "id": "liberty-desire",
                "title": "8.2 属国自由渴望 (Subject Liberty Desire) 每周精确明细账本",
                "en": "Subject Liberty Desire Weekly Ledger & Autonomy Thresholds",
                "html": """
<p>属国自由渴望（<code>0–100</code>）决定属国何时变得叛逆、要求提高自治（≥75）或发动独立战争（≥90），以及宗主何时能低恶名降级/吞并（&lt;25）。其每周变化严格由以下几项相加：</p>
<table class="data-table">
  <thead><tr><th>每周变动项</th><th>精确数值区间 / 机制</th><th>实战控属国要点</th></tr></thead>
  <tbody>
    <tr><td><strong>基础自然增长</strong></td><td><strong><code>+0.10 / 周</code></strong></td><td>即使无任何负面事件，属国每周仍自然增长 +0.10 自由渴望</td></tr>
    <tr><td><strong>外交关系档位</strong></td><td>亲密(≥80) <code>-0.20/周</code>；<strong>友善(50–79) <code>-0.10/周</code></strong>；冷漠 <code>0</code>；较差/敌意正涨</td><td>友善关系 (-0.10) 仅刚好抵消基础增长 (+0.10)；压低自由渴望须拉至亲密或叠加经济依赖与安抚</td></tr>
    <tr><td><strong>相对实力与声望</strong></td><td>属国军力/威望越接近宗主，每周大幅 <code>+</code> 自由渴望</td><td>宗主切忌在军力虚弱或战败时囤积巨型附庸</td></tr>
    <tr><td><strong>经济依赖度 (Economic Dependence)</strong></td><td>高经济依赖（市场买单/投资归宗主）提供强力持续 <strong><code>-</code> 自由渴望</strong></td><td>往属国猛建矿场/农场+让本国市场包圆其进出口，是最稳的免费铁链</td></tr>
    <tr><td><strong>支持政权 / 免除进贡 / 外交安抚</strong></td><td>宗主主动免贡、资助、知识共享均可稳定压低每周自由渴望</td><td>配合亲密关系可快速把大型属国压进 <code>&lt; 25</code> 安全线</td></tr>
    <tr><td><strong>文化狂热 / 民族觉醒 / 宗主恶名</strong></td><td>民族觉醒或宗主高恶名（≥25/50/100）大幅推高属国每周自由渴望</td><td>恶名破 50 后全球属国同时躁动，务必提前压低自由渴望</td></tr>
  </tbody>
</table>
<p><strong>低自由渴望 (&lt; 25) 的恶名减免</strong>：对自由渴望 <code>&lt; 25</code> 的温顺属国发动<strong>降低自治度</strong>享 <strong><code>0.5×</code> 恶名减免</strong>；对低自由渴望或叛逆属国吞并等目标可享低至 <strong><code>0.25×</code></strong> 恶名倍率。全部自由渴望修正来源见 <a href="metrics.html#liberty_desire"><strong>核心数值反查器 → 属国自由渴望</strong></a>。</p>
"""
            },
            {
                "id": "diplomatic-plays-infamy",
                "title": "8.3 外交博弈三阶段、退让机制与双分项恶名上限 (15+15)",
                "en": "Diplomatic Plays, Backing Down & Dual-Cap Infamy Formula",
                "html": """
<ul>
  <li><strong>博弈三阶段（每日 +1 升级，操作暂停 5 天上限 20 天）</strong>：<code>0–21</code> 开局设目标（禁拉人）；<code>21–80</code> 外交拉拢期（升级 ≥10 后 AI 开始拉人）；<code>80–100</code> 战前锁定阵营；<code>100</code> 正式开战。</li>
  <li><strong>退让条件与三大恶名退还比例</strong>：升级 ≥30 且 AI 的 <code>信心 + 胆量 &lt; 0</code> 开始概率退让；低于 <code>-75</code> 且升级 ≥95 必退。
    <ul>
      <li>对手在博弈中<strong>直接退让</strong>：未执行目标退还 <strong><code>75%</code> 恶名</strong>（如 20 恶名目标退 15 点）；</li>
      <li>以<strong>盟友/拉拢方身份</strong>添加的未执行目标：退还 <strong><code>100%</code> 恶名</strong>（20 退 20）；</li>
      <li>正式开战后<strong>和谈放弃</strong>未执行目标：退还 <strong><code>50%</code> 恶名</strong>（20 退 10）。</li>
    </ul>
  </li>
  <li><strong>恶名双分项软硬上限（<code>15 + 15 = 30</code> 基础上限）</strong>：
    <ul>
      <li>目标州基础恶名由<strong>世界人口占比分项</strong>与<strong>世界 GDP 占比分项</strong>分别计算（各占 <code>0.375</code> 权重）——<strong>两项各自在 <code>10</code> 点进入 <code>0.5×</code> 软衰减、各自在 <code>15</code> 点封顶</strong>。因此单个超高人口与超高 GDP 巨型州在乘以地区地位系数前，双分项合计最高可达 <strong><code>30</code> 点</strong>。</li>
      <li>再乘以地区地位系数：<strong>首都 ×2.0、主流文化本土 ×1.5、已整合 ×1.0、未整合 ×0.5</strong>。</li>
      <li>关键减免：有宣称 <code>-75%</code>、脚本统一博弈 <code>-70%</code>、未整合 <code>-50%</code>、本国本土 <code>-25%</code>（科技再 -10%）、同语族 <code>-15%</code>、接壤 <code>-10%</code>；基础年衰减 <code>-5.0 恶名/年</code>（随剩余影响力加成）。</li>
    </ul>
  </li>
</ul>
"""
            },
        ],
        "redlines": [
            ("200 / 1.2×", "入群资格与夺权红线", "净杠杆 ≥200 具备邀入资格(非强拉)；成员威望 ≥领袖 1.2 倍触发 12 月夺权。"),
            ("+0.10 / -0.10", "自由渴望基础抵消线", "属国每周自带 +0.10 自由渴望，友善关系 -0.10 仅刚好打平，需亲密或经济依赖压制。"),
            ("15 + 15 = 30", "单州恶名双分项上限", "人口与 GDP 分项各自 10 软上限 / 15 硬上限，再乘首都×2/本土×1.5/未整合×0.5。"),
            ("75% / 100% / 50%", "三大恶名退还比例", "对手退让退 75%，盟友未执行退 100%，开战后和谈弃标退 50%。"),
        ],
        "discussion": None,
        "quick_links": [
            ("核心数值反查：恶名杠杆与属国自由渴望", "metrics.html#liberty_desire"),
            ("69 项国家集团原则全表", "ledgers.html#power_bloc_principles"),
            ("57 项外交行动全表", "ledgers.html#diplomatic_actions"),
        ],
    },
    {
        "id": "ch09",
        "num": "09",
        "slug": "ch09-military-naval.html",
        "pillar": "military",
        "title": "陆军作战、独立舰船海军体系与战争支持度",
        "en": "Land Warfare, Individual Ship Naval System, Blockades & War Support",
        "subtitle": "拆解陆海军事底层规则：战斗效率与伤亡康复体系、军官比例 75% 红线、独立舰船建造/护航覆盖与单舰易损增伤、封锁与海岸炮击，以及四层战争支持度(0–100)与归零后每周 +8 投降意愿。",
        "engine": "兵营/海军局产兵员与独立舰船 → 补给与军官比例维持组织度 → 陆战攻防效率 / 海战命中·护航·装甲 → 封锁/炮击压垮 0–100 四层战争支持度 → 归零触发每周 +8 投降意愿迫降。",
        "upstream": [
            ("军工产能与财政", "ch03-market-trade.html", "军火/补给短缺以 5 倍速叠加惩罚，拖垮部队组织度"),
            ("人口与军官资格", "ch02-wages-hiring.html", "军官缺编直降攻防，战伤康复率决定兵员消耗与受抚养人增长"),
        ],
        "downstream": [
            ("和平协议与恶名", "ch08-blocs-plays.html", "战争支持度跌入红区(≤25)催生激进，归零叠加投降意愿"),
            ("外交威慑与海军威胁", "ch07-treaties.html", "海军打击力与炮舰破坏分直接驱动条约接受度"),
        ],
        "sections": [
            {
                "id": "land-combat",
                "title": "9.1 陆军作战、军官比例 (75%)、伤亡康复与组织度公式",
                "en": "Land Combat Efficiency, Officer Ratio & Casualty Recovery",
                "html": """
<ul>
  <li><strong>兵力投射</strong>：<code>单位投射 = (攻 + 防) / 2 × 人力 / 1,000</code>（陆军投射威望上限 1,000，海军上限 1,100）。</li>
  <li><strong>军官缺编惩罚（75% 红线）</strong>：当兵营的军官/士兵实际比例跌破理想比例的 <strong>75%</strong> 时，该营攻防开始线性下滑，完全无军官时直接 <strong>-50% 攻防</strong>（军官受文化接纳度门槛限制，殖民地兵营极易缺军官）。全部陆海军攻防、士气与恢复率修正来源见 <a href="metrics.html#military_combat"><strong>核心数值反查器 → 军事攻防</strong></a>。</li>
  <li><strong>战斗效率与伤亡康复</strong>：每轮交战的杀伤输出由纯兵力项与攻防战斗效率（CE）共同驱动——<strong>提升部队攻防质量与精锐编组带来的战损比收益远高于盲目堆人海</strong>。伤亡拆分为<strong>阵亡 (Killed)</strong>、<strong>受伤退伍转受抚养人口 (Wounded → Dependents)</strong> 与 <strong>经野战医院/救护队康复归队 (Recovered)</strong> 三路，并非固定死板的 66%/34% 二分（动员野战救护/急救显著提高康复归队率、减少永久阵亡与受抚养负担）。</li>
  <li><strong>特种兵超编与组织度</strong>：骑兵/炮兵占比超步兵允许上限时，组织度上限按 <code>-50 × 超编比例</code> 扣减；军火完全短缺的营组织度目标跌至 <code>25%</code>；流亡部队组织度归零。</li>
  <li><strong>指挥官战绩与人气</strong>：险胜 50% 概率 +10 人气，常规胜 10% 概率 +5 人气，以弱胜强史诗大捷 <strong>100% 概率 +20 人气</strong>（持续 30 个月衰减）。</li>
</ul>
"""
            },
            {
                "id": "naval-115",
                "title": "9.2 独立舰船海军体系：命中率、护航覆盖与炮击封锁",
                "en": "Individual Ship System: Hit Chance, Screening, Blockade & Bombardment",
                "html": """
<p>海军采用<strong>独立舰船建造、船槽改装与护航屏蔽体系</strong>（全部 22 种舰型参数见 <a href="ledgers.html#military_units">陆军与舰船全表</a>，以主力<strong>风帆战列舰</strong>为例：<code>耐久 1,600 / 船员 800 / 装甲 12 / 航速 4.0 / 精度 5 / 易损度 48 / 护航 5</code>）：</p>
<ul>
  <li><strong>船员与停泊维护</strong>：每级海军局提供 <code>1,000</code> 水手（每 <code>50</code> 水手提供 1 个指派槽）；舰船在港停泊时物资维护降低 <strong>-80%</strong>，但仍需周建造点维护——<strong>维护覆盖率低于 100% 即开始影响战备，跌至 50% 为满额惩罚红线</strong>。船员存活率跌破 <code>10%</code> 时舰船瘫痪。</li>
  <li><strong>海战命中率公式</strong>：
    <div class="formula-box">
      P<sub>miss</sub> = clamp( 0.5 + 0.03 × ( V<sub>eff</sub> - 5 × Acc ), 0.05, 0.90 )<br>
      其中 V<sub>eff</sub> = 航速 - 目标可见度 / 15（实际命中率锁在 10%–95%）
    </div>
  </li>
  <li><strong>护航覆盖率 (舰队级) 与无护航增伤 (单舰级)</strong>：
    <ul>
      <li><strong>舰队护航覆盖率</strong>：<code>C<sub>scr</sub> = min(1, 舰队总护航值 / 舰队总易损度)</code>。满覆盖（100%）可将高达 <strong><code>90%</code></strong> 的敌火从主力舰引开。因此编队须保证总护航值不低于总易损度，避免缺乏驱逐/巡洋护航的主力舰被高速小船集火。</li>
      <li><strong>单舰无护航额外增伤</strong>：<code>(被命中单舰易损度 / 100) × (1 - C<sub>scr</sub>)</code>（例如易损度 48 的风帆战列舰在 0% 护航下承受 <code>+48%</code> 额外伤害，护航 50% 时降至 <code>+24%</code>，满护航降为 <code>0%</code>）。暴击无视 50% 装甲。</li>
    </ul>
  </li>
  <li><strong>封锁与海岸炮击</strong>：
    <ul>
      <li><strong>封锁 (Blockade)</strong>：海域存在感 ≥50% 生效；满封锁削减对方 <strong>-75% 世界市场接入、-75% 航线效率、-75% 涉海建筑吞吐</strong>，100% 封锁会强行拦截出港敌舰。</li>
      <li><strong>海岸炮击 (Port Bombardment)</strong>：存在感 ≥10% 生效，每日叠加最高 <code>0.20</code> 荒废度（上限 25），每日 <code>2%</code> 基础概率炸毁 1 级沿海建筑。</li>
    </ul>
  </li>
</ul>
"""
            },
            {
                "id": "war-support-115",
                "title": "9.3 四层战争支持度 (0–100) 与归零投降意愿机制",
                "en": "4-Layer War Support (0–100) & Capitulation Desire",
                "html": """
<p>战争支持度采用 <strong><code>[0, 100]</code> 四层正数区间</strong>：</p>
<table class="data-table">
  <thead><tr><th>战争支持度层级</th><th>核心区间</th><th>实机效果</th></tr></thead>
  <tbody>
    <tr><td><strong>① 信心区 (Confident)</strong></td><td><code>75 – 100</code></td><td>士气高昂，不因厌战主动求和（和平谈判主方开局下限即 75）</td></tr>
    <tr><td><strong>② 稳定区 (Steady)</strong></td><td><code>26 – 74</code></td><td>常规作战区间（开战非主方下限 50；无重大压迫时自然向 50 缓漂）</td></tr>
    <tr><td><strong>③ 红区惩罚 (Low / Critical)</strong></td><td><code>1 – 25</code></td><td>按非线性曲线（线性度 0.58，越近 0 越陡峭）恶化：每月激进化最高 <code>2%</code> 人口（上限 25%）、压低部队战力、属国自由渴望每周最高 <code>+1</code></td></tr>
    <tr><td><strong>④ 触底崩溃 (Zero → 投降意愿)</strong></td><td><code>= 0</code></td><td>战争支持度归 0 后，每周自动累加 <strong><code>+8</code> 投降意愿 (Capitulation Desire)</strong>（脱离 0 时每周 -8 衰减，上限 <strong><code>200</code></strong>），直至压垮全部抵抗分数迫使其投降</td></tr>
  </tbody>
</table>
"""
            },
        ],
        "redlines": [
            ("75% / -50%", "军官比例红线", "军官低于理想值 75% 即线性降攻防，缺光时全军攻防腰斩。"),
            ("90% / -80%", "护航遮蔽与停港省费", "满护航转移 90% 集火并免除单舰易损增伤；在港停泊物资立省 80%。"),
            ("-75% 吞吐", "满封锁杀伤", "封锁 100% 削减敌方 75% 世界市场接入、航线与涉海建筑吞吐。"),
            ("0–25–75–100", "四层战争支持度", "≤25 进红区非线性惩罚，归 0 每周 +8 投降意愿（上限 200）迫降。"),
        ],
        "discussion": None,
        "quick_links": [
            ("核心数值反查：陆海军攻防与恢复率", "metrics.html#military_combat"),
            ("41 陆军与 22 种舰型全参数表", "ledgers.html#military_units"),
            ("海战命中率与护航屏蔽计算器", "lab.html#calc"),
            ("海军威胁条约模拟器", "treaty-calc.html"),
        ],
    },
    {
        "id": "ch10",
        "num": "10",
        "slug": "ch10-culture-versions.html",
        "pillar": "culture",
        "title": "文化接纳度、移民同化、民族觉醒与版本甄别",
        "en": "Cultural Acceptance, Migration, Assimilation, Fervor & Version Audit",
        "subtitle": "完整列出官方五档文化接纳度(0–100)、新社区适应衰减、市场内移民与大移民门槛、同化与改信(0.2%/月，未整合×0.1)、整合州耗时(2–25年)与民族觉醒，并集中甄别 8 大社区过时攻略误区。",
        "engine": "公民权/宗教法 + 文化社区适应 → 五档接纳度(0–100) → 控制工资、晋升资格、移民门槛(≥30)、同化改信速率与文化狂热(≥25 爆发 120 月民族觉醒)。",
        "upstream": [
            ("公民权与宗教法律", "ch05-politics-laws.html", "决定不同文化血统/语言/传统的接纳度基础分"),
            ("识字率与战争伤亡", "ch01-pop-ledger.html", "识字率(+35)、学者(+25)与战争伤亡(+30)共同推高文化狂热"),
        ],
        "downstream": [
            ("同化、改信与整合州", "ch01-pop-ledger.html", "基础月同化 0.2%、改信 0.2%（未整合州 ×0.1），狂热越高越难同化"),
            ("国家事件与日志链", "events.html", "民族觉醒、春之觉醒、独立运动与历史日志互相触发"),
        ],
        "sections": [
            {
                "id": "acceptance-fervor",
                "title": "10.1 官方五档文化接纳度 (0–100)、移民/同化/改信与整合州阶梯",
                "en": "5-Tier Acceptance Status, Migration, Assimilation, Conversion & Incorporation",
                "html": """
<h4>1) 官方五档文化接纳度全表</h4>
<table class="data-table">
  <thead><tr><th>接纳度区间</th><th>官方中文档位</th><th>核心实战限制与影响</th></tr></thead>
  <tbody>
    <tr><td><strong><code>0 – 19</code></strong></td><td><strong>暴力对抗 (Violent Hostility)</strong></td><td>禁止大移民(&lt;30)；极低工资与政治力量；极高激进化与分离运动倾向；殖民奴隶制下可奴役(&lt;60)</td></tr>
    <tr><td><strong><code>20 – 39</code></strong></td><td><strong>文化抹除 (Cultural Erasure)</strong></td><td>30 以下禁止大移民；强烈压低政治权与高阶晋升；可触发同化但伴随高动乱</td></tr>
    <tr><td><strong><code>40 – 59</code></strong></td><td><strong>公开歧视 (Open Prejudice)</strong></td><td>跨过 30 允许大移民，但仍 &lt;60（殖民奴隶制可奴役、军官/官僚/高阶晋升受强阻）</td></tr>
    <tr><td><strong><code>60 – 79</code></strong></td><td><strong>二等公民 (Second-Class Citizen)</strong></td><td>免于殖民奴役，正常参与多数职场晋升，略低于完全接纳的政治权重</td></tr>
    <tr><td><strong><code>80 – 100</code></strong></td><td><strong>完全接纳 (Full Acceptance)</strong></td><td>享受完整工资、政治力量、无障碍晋升与最低激进化（完全接纳者不再向主流文化同化）</td></tr>
  </tbody>
</table>
<p><em>新文化社区适应期</em>：新迁入某州的文化社区会先带一个初始负面适应偏移，随后按<strong>每月 +0.25 点</strong>逐步衰减归零。</p>

<h4>2) 市场内移民 vs 大移民、同化 vs 改信、整合州耗时</h4>
<ul>
  <li><strong>市场内移民 (Intra-Market Migration)</strong>：受目标州移民吸引力与原州求职者/低满意度驱动，主要受移民法（闭关锁国/移民控制/开放边境）约束。</li>
  <li><strong>大移民 (Mass Migration)</strong>：独立于市场边界。爆发条件通常要求来源文化在本国动乱 <code>≥ 15%</code>、目标文化规模 <code>≥ 100,000</code> 人；且目标接收州须同时满足：该文化在目标国接纳度 <strong><code>≥ 30</code></strong>、市场接入度 <strong><code>≥ 70%</code></strong>、以及至少 <strong><code>≥ 10</code> 块可用耕地 (Arable Land)</strong>。</li>
  <li><strong>同化 (Assimilation) 与改信 (Conversion)</strong>：两者基础月速率均为 <strong><code>0.2% / 月</code></strong>（<code>0.002</code>），区别在于——① 在<strong>未整合州</strong>速率乘以 <strong><code>×0.1</code></strong>；② 处于自身<strong>文化本土 (Homeland)</strong> 的人群默认<strong>不发生文化同化</strong>（但仍可发生宗教改信）；③ 文化狂热越高，同化速率越低。</li>
  <li><strong>整合州耗时阶梯（取决于目标州本土文化 Homeland 与本国主流文化的关系，而非当地多数人口）</strong>：
    <table class="data-table">
      <thead><tr><th>目标州本土文化 (Homeland) 与本国主流文化关系</th><th>基准整合耗时</th></tr></thead>
      <tbody>
        <tr><td>主流文化本土 (Same Culture)</td><td><strong>2 年</strong></td></tr>
        <tr><td>同血统且同语言 (Same Heritage &amp; Language)</td><td><strong>5 年</strong></td></tr>
        <tr><td>同血统或同语言 (Same Heritage or Language)</td><td><strong>10 年</strong></td></tr>
        <tr><td>同特征组 / 同传统 (Same Trait Group / Tradition)</td><td><strong>15 年</strong></td></tr>
        <tr><td>完全无共同特征 (No Match)</td><td><strong>25 年</strong></td></tr>
      </tbody>
    </table>
    <em>注：任何加速修正最多只能将整合耗时缩短至基准的 <code>10%</code>。</em>
  </li>
  <li><strong>文化狂热 (Cultural Fervor) 与民族觉醒</strong>：狂热上限 100，由识字率（+35）、战争伤亡（+30）、学者（+25）、民族主义/泛民族主义科技（各 +5）推高，接纳度每点降 -0.05。狂热 <strong><code>≥ 25</code></strong> 即可爆发持续 <strong><code>120 个月（10 年）</code></strong> 的民族觉醒（狂热再 +20），强力抵抗同化并推高属国自由渴望。</li>
</ul>
"""
            },
            {
                "id": "version-audit",
                "title": "10.2 社区旧攻略 vs 现版机制（1.15.3）八大版本甄别表",
                "en": "8 Outdated Community Guide Myths vs 1.15.3 Ground Truth",
                "html": """
<p>社区流传的部分早期（1.0–1.9）攻略与现版 1.15.3 (Ivan-Chai) 底层机制已发生重大变化，以下 8 项为最易踩坑的机制演进对照：</p>
<table class="data-table">
  <thead>
    <tr><th>过时旧认知（早期社区攻略）</th><th>现版（1.15.3）实际机制</th></tr>
  </thead>
  <tbody>
    <tr>
      <td>① 二元歧视：文化要么接受要么被歧视</td>
      <td><strong>0–100 五档接纳度体系</strong>（暴力对抗/文化抹除/公开歧视/二等公民/完全接纳），细分为血统/语言/传统/宗教多维积分。</td>
    </tr>
    <tr>
      <td>② 手动建立一条条贸易路线倒卖、凑护航船</td>
      <td><strong>世界市场 + 贸易中心自动贸易体系</strong>，靠贸易优势、法定上限比例关税与名贵商船（×1.25）运作。</td>
    </tr>
    <tr>
      <td>③ 造船厂产风帆战列舰/铁甲舰商品供给海军基地</td>
      <td><strong>独立舰船系统</strong>：旧舰船商品已废弃，改由独立建造舰船、配护航/装甲改装槽与海军局水手槽，并新增海峡税与海盗。</td>
    </tr>
    <tr>
      <td>④ 战争支持度从 +100 掉到 -100 自动投降</td>
      <td><strong>四层 [0, 100] 正数区间</strong>：≤25 进入红区非线性惩罚，归 0 后每周累加 +8 投降意愿（上限 200）迫降。</td>
    </tr>
    <tr>
      <td>⑤ 外交靠单点行动签，不存在综合条约与续签</td>
      <td><strong>36 条款双边综合条约系统</strong>，含 1/10/30 接受曲线、新签公平度、同类双向上限、续签恶意改约惩罚、10 条锁死条款与海军威胁。</td>
    </tr>
    <tr>
      <td>⑥ 刷 IG 领袖意识形态全看几十点基础权重碰运气</td>
      <td><strong>政治运动压力 ×1,000 加权 + 服役满 5 年将领/高管声望继承</strong>，扶持对应运动可直接灌入千位数权重。</td>
    </tr>
    <tr>
      <td>⑦ 法律请愿运动是临时生成的，改法完就消失</td>
      <td><strong>41 种常驻政治运动</strong>，按 34%人口+33%军事+33%财富算支持度，持续向 IG 施压并驱动立法与内战。</td>
    </tr>
    <tr>
      <td>⑧ 受抚养人口收入按工人周薪百分比算，强制教育扣 -30%</td>
      <td><strong>按固定年薪除以 52 周且免所得税</strong>（劳工 £0.5、自耕农 £0.25、贵族/资本家 £0）；童工法三档为 <code>+30% / +15% / 0%</code>。</td>
    </tr>
  </tbody>
</table>
"""
            },
        ],
        "redlines": [
            ("0/20/40/60/80", "官方五档接纳度", "暴力对抗 / 文化抹除 / 公开歧视 / 二等公民 / 完全接纳；<30 禁大移民，<60 可殖民奴役。"),
            ("2/5/10/15/25年", "五档整合州耗时", "判定看该州 Homeland 与本国主流文化关系，而非当地多数人口。"),
            ("0.2%/月 · ×0.1", "同化与改信速率", "基础月速率 0.2%，未整合州 ×0.1；本土文化不同化但可宗教改信。"),
            ("25 狂热 / 120 月", "民族觉醒红线", "文化狂热 ≥25 即可爆发持续 10 年的民族觉醒，抵抗同化并抬高属国自由渴望。"),
        ],
        "discussion": None,
        "quick_links": [
            ("国家事件与日志关联查看器 (2,918条)", "events.html"),
            ("621 词条双语百科词典", "glossary.html"),
            ("全局概念因果星图", "map.html"),
        ],
    },
    {
        "id": "ch11",
        "num": "11",
        "slug": "ch11-companies.html",
        "pillar": "economy",
        "title": "公司、五大特许权、垄断与名贵商品",
        "en": "Companies, Charters, Regional HQs, Prosperity, Monopolies & Prestige Goods",
        "subtitle": "系统拆解公司架构与全部底层规则：建司条件与区域总部、五大特许权（投资/贸易/垄断/行业/殖民）、高管与繁荣度 100/75 滞回模型、公司垄断与国家垄断对比，以及名贵商品在工业、贸易、消费与军事上的四大全局效应。",
        "engine": "设立公司并分配建筑 → 授予五大特许权拓展海外投资、贸易、垄断与殖民 → 提升相对生产率与规模推满 100 繁荣度 → 激活全国繁荣奖励与名贵商品，全面放大工业吞吐、贸易优势与人口消费结构。",
        "upstream": [
            ("建筑利润与吞吐", "ch04-buildings-finance.html", "公司收购高产建筑形成总部利润池，并受投资池效率与经济法约束"),
            ("科技、法律与集团原则", "metrics.html#company_slots", "决定全国可用公司槽位上限与免费特许权数量"),
        ],
        "downstream": [
            ("世界市场与贸易优势", "ch03-market-trade.html", "贸易特许权 +50、名贵出口最高 +100、名贵商船 ×1.25 放大国际贸易利润"),
            ("闭环经济与牛消费", "econ-model.html", "公司槽位选型决定投入品 +20% 吞吐与消费品替代方向"),
        ],
        "sections": [
            {
                "id": "company-basics",
                "title": "11.1 公司设立、总部、区域总部与槽位上限",
                "en": "Establishing Companies, HQs, Regional HQs & Company Slots",
                "html": """
<p>公司是中后期替代零散金融区与庄园的超级所有权实体，同时提供高额建筑吞吐加成、建造效率加成与专属名贵商品产出。</p>
<ul>
  <li><strong>设立门槛与槽位上限</strong>：设立公司时，本国须拥有至少 <strong><code>5</code> 级</strong>该公司涵盖的目标建筑用于组建公司总部。全国公司槽位上限由科技、经济法律与国家集团原则共同决定（全部来源见 <a href="metrics.html#company_slots"><strong>核心数值反查器 → 公司槽位与免费特许权</strong></a>）。</li>
  <li><strong>超额惩罚与锁定期</strong>：
    <ul>
      <li>若因改法或脱群导致现存公司数超出槽位上限，全部公司的建造效率与吞吐加成按超额比例削减，最低保底至原加成的 <strong><code>33%</code></strong>。</li>
      <li>新建公司享有 <strong><code>60 个月</code></strong> 不可解散锁定期（不影响设立其他公司）；主动解散某公司后需等待 <strong><code>48 个月</code></strong> 方可重新设立同一家公司。</li>
    </ul>
  </li>
  <li><strong>基础双加成</strong>：公司持股的建筑默认享有 <strong><code>+30%</code> 建造效率</strong>与 <strong><code>+10%</code> 基础吞吐加成</strong>（并随国家威望排名进一步放大）。</li>
  <li><strong>区域总部 (Regional HQ)</strong>：授予<strong>投资特许权</strong>后，公司可在签有投资权的外国市场设立区域总部，直接在海外建厂或私有化当地建筑，并将海外利润持续汇回母国总部的资本家与本国投资池。区域总部上限公式为：
    <div class="formula-box">N<sub>reg_hq</sub> = 1 + floor( L<sub>comp</sub> / 50 )</div>
    其中 <code>L<sub>comp</sub></code> 为该公司当前持有的建筑总级数（基础 <code>1</code> 座，每多持 <code>50</code> 级增加 <code>1</code> 座）。
  </li>
</ul>
"""
            },
            {
                "id": "company-charters",
                "title": "11.2 五大公司特许权全解",
                "en": "The Five Company Charters: Investment, Trade, Monopoly, Industry & Colonization",
                "html": """
<p>除法律与科技赠送的<strong>免费特许权额度</strong>外，每额外授予一项公司特许权消耗 <strong><code>100</code> 权威力</strong>（撤回后返还）。五类特许权各司其职：</p>
<table class="data-table">
  <thead>
    <tr><th>特许权类型</th><th>核心权限与精确数值</th><th>冷却 / 锁定期</th><th>战略适用场景</th></tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>① 投资特许权</strong><br><small>Investment Charter</small></td>
      <td>允许公司在拥有投资权的外国设立<strong>区域总部</strong>（<code>1 + floor(L/50)</code> 座）并购置海外资产</td>
      <td>5 年变更冷却</td>
      <td>列强资本输出，把资源丰富的弱国变成母国投资池与资本家分红来源</td>
    </tr>
    <tr>
      <td><strong>② 贸易特许权</strong><br><small>Trade Charter</small></td>
      <td>允许公司拥有并经营<strong>贸易中心</strong>；该公司对应商品出口获得 <strong><code>+50</code> 贸易优势</strong></td>
      <td>5 年变更冷却</td>
      <td>外向型经济与名贵商品出口龙头，同时把贸易中心利润纳入公司体系</td>
    </tr>
    <tr>
      <td><strong>③ 垄断特许权</strong><br><small>Monopoly Charter</small></td>
      <td>授予该公司某类建筑的<strong>独家建造权</strong>；产生最高 <strong><code>+20%</code> 垄断溢价</strong>；私有化买厂享 <strong><code>×0.2</code></strong> 折扣（叠加仅限公司私有化 <code>×0.1</code> 达 <code>0.2 折</code>）</td>
      <td><strong>60 个月</strong>撤销锁定期</td>
      <td>快速低价吞并全国核心产业并抬高产品利润率（注意创建时对外资国扣 <code>-10</code> 关系）</td>
    </tr>
    <tr>
      <td><strong>④ 行业特许权</strong><br><small>Industry Charter</small></td>
      <td>为该公司额外扩展 <strong><code>1</code> 种</strong>可经营的关联建筑类型</td>
      <td>5 年变更冷却</td>
      <td>补齐上游原料或下游精加工环节（如把铜矿、铁矿或下游工厂纳入主力公司吃吞吐加成）</td>
    </tr>
    <tr>
      <td><strong>⑤ 殖民特许权</strong><br><small>Colonization Charter</small></td>
      <td>仅<strong>受承认国家</strong>可用；对应殖民地增长速度与上限乘以 <strong><code>×1.2</code></strong>，并可设立<strong>特许公司属国</strong>（向宗主国上缴 <code>30%</code> 财政收入）</td>
      <td>—</td>
      <td>加速抢占非洲与东南亚无主殖民地，以低行政成本托管海外橡胶/矿产产区</td>
    </tr>
  </tbody>
</table>
"""
            },
            {
                "id": "company-prosperity",
                "title": "11.3 公司高管与繁荣度模型 (100 激活 / 75 失活)",
                "en": "Company Executives & Prosperity Hysteresis Model (100 / 75)",
                "html": """
<p>每家公司均由一名<strong>公司高管 (Executive)</strong> 领导。高管在满足服役年限后可参与其所属利益集团领袖的声望竞争（详见 <a href="ch06-character-ideology.html#movement-pressure">第六章 6.2</a>），同时其个人受欢迎度直接为公司提供最高 <code>+10</code> 目标繁荣度。</p>
<div class="formula-box">
  P<sub>target</sub> = min( 50 × r<sub>prod</sub>, 100 ) + min( L<sub>full</sub>, 50 ) + clamp( 0.1 × Pop<sub>exec</sub>, 0, 10 )
</div>
<ul>
  <li><code>r<sub>prod</sub></code>：该公司全部建筑的加权平均生产率除以全球同类建筑平均生产率（达到全球均值的 <code>2.0×</code> 即拿满 <code>100</code> 分）。</li>
  <li><code>L<sub>full</sub></code>：公司持有的满编建筑总级数（达到 <code>50</code> 级拿满 <code>50</code> 分）。</li>
  <li><code>Pop<sub>exec</sub></code>：公司高管受欢迎度（仅正向计分，最高 <code>+10</code> 分）。</li>
</ul>
<h4>繁荣度滞回线与周变动速率</h4>
<ul>
  <li><strong>激活与失活红线</strong>：繁荣度从低往高爬升至 <strong><code>100</code></strong> 时，正式激活该公司的<strong>全国繁荣奖励</strong>与<strong>名贵商品产出</strong>；激活后享有 <code>25</code> 点滞回缓冲，只有跌破 <strong><code>75</code></strong> 才会失去繁荣奖励与名贵产出。</li>
  <li><strong>增长与衰减速度</strong>：
    <ul>
      <li>当当前繁荣度 <code>&lt; P<sub>target</sub></code> 时，每周增长 <code>0.2 + min(0.04 × L<sub>full</sub>, 0.8)</code>（持满 <code>20</code> 级即达上限 <code>+1.0 / 周</code>）；</li>
      <li>当当前繁荣度 <code>&gt; P<sub>target</sub></code> 时，每周衰减 <code>-1.0 + min(0.02 × L<sub>full</sub>, 0.8)</code>（建筑越多抗跌越强，最慢 <code>-0.2 / 周</code>）。</li>
    </ul>
  </li>
</ul>
"""
            },
            {
                "id": "company-monopoly",
                "title": "11.4 垄断机制：公司垄断 vs 国家垄断",
                "en": "Monopoly Mechanics: Company Monopoly vs Country Monopoly",
                "html": """
<p>垄断的核心本质是<strong>限制新增供给竞争并收取垄断溢价</strong>。两种垄断形式共享同一套市场溢价算法与外交惩罚，但在所有权与建设权上截然不同：</p>
<table class="data-table">
  <thead><tr><th>对比维度</th><th>公司垄断 (Company Monopoly)</th><th>国家垄断 (Country Monopoly)</th></tr></thead>
  <tbody>
    <tr><td><strong>设立方式</strong></td><td>向指定公司授予<strong>垄断特许权</strong></td><td>国家直接对指定建筑类型颁布国家垄断</td></tr>
    <tr><td><strong>数量与权威成本</strong></td><td>受公司免费特许权额度制约，超额每项 <code>100</code> 权威力</td><td>全国硬上限 <strong><code>5</code> 个</strong>，每个消耗 <code>100</code> 权威力</td></tr>
    <tr><td><strong>建造与私有化权</strong></td><td>仅该公司可新建该类建筑；私有化买厂享 <code>×0.2</code> 折扣（叠加仅公司私有化达 <code>0.2 折</code>）</td><td>仅国家政府可新建该类建筑，禁止私营资本扩张该行业</td></tr>
    <tr><td><strong>市场价格溢价</strong></td><td colspan="2">完全一致：按该商品在市场总卖单中由垄断建筑产出的占比 <code>f<sub>mono</sub></code> 线性施加 <code>ΔP<sub>mono</sub> = +20% × f<sub>mono</sub></code></td></tr>
    <tr><td><strong>外交关系惩罚</strong></td><td colspan="2">完全一致：创建垄断瞬间，对所有在本国持有投资权的国家立即扣除 <strong><code>-10</code> 关系</strong></td></tr>
    <tr><td><strong>撤销限制</strong></td><td>授予后锁定 <strong><code>60 个月</code></strong> 内不可撤销</td><td>可按政策随时解除</td></tr>
  </tbody>
</table>
"""
            },
            {
                "id": "company-prestige",
                "title": "11.5 名贵商品的四大全局效应",
                "en": "Four Global Effects of Prestige Goods",
                "html": """
<p>当公司繁荣度达到 <code>100</code>（且维持在 <code>≥ 75</code>）时，该公司持有的目标建筑产出的商品转化为对应的<strong>名贵商品 (Prestige Goods)</strong>（全 76 种列表与闭环强弱排名见 <a href="econ-model.html#prestige">名贵商品评级台</a> 与 <a href="ledgers.html#prestige_goods">76 名贵商品全表</a>）。名贵商品同时在四个维度产生实质增益：</p>
<ol>
  <li><strong>工业投入端（最高 <code>+20%</code> 建筑吞吐）</strong>：下游建筑消耗名贵商品作为原料时，按名贵原料占总投入基准价的比例 <code>f<sub>prestige</sub></code> 获得最高 <code>+20%</code> 吞吐加成（详见 <a href="ch04-buildings-finance.html#building-throughput">第四章 4.3</a>）。这是工业类名贵商品（钢、工具、发动机、玻璃、炸药）统治中后期经济的核心原因。</li>
  <li><strong>世界贸易端（<code>+100</code> 出口优势 / 商船 <code>×1.25</code>）</strong>：本国市场某商品的名贵供给占比越高，出口该商品时获得最高 <code>+100</code> 贸易优势；若贸易中心投入 100% <strong>名贵商船</strong>，则直接使该国全部进出口贸易优势整体乘以 <strong><code>×1.25</code></strong>（详见 <a href="ch03-market-trade.html#world-market-trade">第三章 3.2</a>）。</li>
  <li><strong>人口消费端（权重 <code>×1.5</code>、痴迷 <code>×5</code>、SoL <code>+0.2</code>）</strong>：消费类名贵商品不增加人群消费组总预算，但在需求组替代公式中获得 <code>×1.5 (+50%)</code> 权重、<code>×5</code> 文化痴迷触发率与最高 <code>+0.2</code> 额外生活水平。若该商品闭环产值高于同组竞品，可正向拉升全国人均 GDP；若低于同组竞品，反而会通过「牛消费」拉低国家效率（详见 <a href="ch01-pop-ledger.html#pop-needs-prestige">第一章 1.5</a> 与 <a href="econ-model.html#needs">牛消费矩阵</a>）。</li>
  <li><strong>军事与威望端（部队攻防 + <code>3×</code> 威望榜）</strong>：军需类名贵商品（轻武器、火炮、弹药等）按供给占比直接强化对应陆军部队攻防；同时，任何名贵商品的产量在计算全球主要生产国威望排名时均按 <strong><code>3×</code></strong> 权重折算。</li>
</ol>
"""
            },
        ],
        "redlines": [
            ("5 级 / 60 月 / 48 月", "建司、锁定期与冷却", "至少 5 级对应建筑建司；新建后 60 个月不可解散，解散后 48 个月方可重建。"),
            ("100 / 75 繁荣度", "繁荣滞回双红线", "满 100 激活全国奖励与名贵商品，跌破 75 失活；满 20 级建筑最快每周 +1.0。"),
            ("100 权威 / ×0.2", "特许权与垄断折扣", "超免费额度每项特许权 100 权威；公司垄断提供最高 +20% 溢价与 ×0.2 私有化折扣。"),
            ("+20% / +100 / ×1.5", "名贵商品核心数值", "投入最高 +20% 吞吐、出口最高 +100 优势（名贵商船 ×1.25）、消费权重 ×1.5。"),
        ],
        "discussion": None,
        "quick_links": [
            ("61 建筑闭环与 41 类名贵商品评级", "econ-model.html"),
            ("核心数值反查：公司槽位与建筑吞吐量", "metrics.html#company_slots"),
            ("231 家公司与繁荣奖励全表", "ledgers.html#company_types"),
            ("76 种名贵商品速查全表", "ledgers.html#prestige_goods"),
        ],
    },
]
