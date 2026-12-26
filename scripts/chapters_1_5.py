# -*- coding: utf-8 -*-
"""
Victoria 3 1.15.3 (Ivan-Chai) Compendium — Chapters 1 to 5.
Deep-dive mechanics verified directly against local 1.15.3 00_defines.txt, 00_ai.txt, pop_types, buy_packages, laws, buildings.
"""

CHAPTERS_1_5 = [
    {
        "id": "ch01",
        "num": "01",
        "slug": "ch01-pop-ledger.html",
        "pillar": "population",
        "title": "人口结构、自耕农账本、需求包与收支全拆解",
        "en": "Pop Demography, Subsistence Ledger, Buy Packages & Prestige Goods",
        "subtitle": "逐项推导游戏内普通雇工与自耕农(Peasants)收支账本的每一行数字：工资、分红、受抚养人口年薪（dependent_wage/52）、自给产出、消费包 1–99、替代权重/痴迷/禁忌/名贵商品、五类税基、粮食安全与财富 102%/98% 红线。",
        "engine": "人口(Workforce + Dependents) → 收入汇总(工资/分红/受抚养收入/福利/自给) vs 支出汇总(消费包替代分配×本地价 + 五类税) → 结余率 ≥102%下级升财富 / <98%当级降财富 → 生活水平(SoL)驱动出生死亡、粮食安全、激进度与政治力量。",
        "upstream": [
            ("工资与雇佣", "ch02-wages-hiring.html", "建筑工资率与分红决定劳工/资本家主收入"),
            ("市场价格与MAPI", "ch03-market-trade.html", "本地价决定消费包真实支出与粮食安全"),
            ("税收与福利法", "ch05-politics-laws.html", "税法与社会保障机构决定税基与福利金"),
        ],
        "downstream": [
            ("工作满意度与跳槽", "ch02-wages-hiring.html#job-satisfaction", "SoL 与收支能否负担开销直接加减 +1000/-100 满意度"),
            ("利益集团与政治运动", "ch05-politics-laws.html", "财富值查 buy_packages 决定政治力量与激进/效忠"),
            ("市场需求与 GDP", "ch03-market-trade.html", "消费包乘以人口消费单位直接生成市场买单"),
        ],
        "sections": [
            {
                "id": "pop-composition",
                "title": "1.1 人口切分：劳动力与受抚养人口",
                "en": "Workforce vs Dependents Split",
                "html": """
<p>在《维多利亚 3》(1.15.3) 中，任意一个独立人群（Pop，由 <strong>州 × 建筑 × 职业 × 文化 × 宗教</strong> 唯一确定）按经济角色切分为两部分：<strong>劳动力（W）</strong> 与 <strong>受抚养人口（D）</strong>，总人数 <code>P = W + D</code>。</p>
<ul>
  <li><strong>基准劳动力占比</strong>：默认 <code>25%</code>（即 25% 劳动力 + 75% 受抚养人口）。例外：<strong>贵族</strong>为 <code>20%</code>，<strong>奴隶</strong>为 <code>50%</code>。</li>
  <li><strong>妇女权利法目标占比（在基准之上叠加）</strong>：
    <ul>
      <li><strong>法定监护</strong>：<code>+0%</code>（目标 <code>25%</code>）</li>
      <li><strong>妇女财产权</strong>：<code>+5%</code>（目标 <code>30%</code>）</li>
      <li><strong>妇女工作权</strong>：<code>+10%</code>（目标 <code>35%</code>）</li>
      <li><strong>妇女选举权</strong>：<code>+15%</code>（目标 <code>40%</code>）</li>
    </ul>
  </li>
  <li><strong>偏离与回归</strong>：战争伤残（战场重伤员转化为受抚养人口）或修法后比例偏离目标时，引擎按最高 <code>2.0×</code> 的纠偏倍率随时间逐步回归目标比例。劳动力与受抚养人口如何折算为消费需求，详见 <a href="#pop-needs-prestige">1.5 消费单位与需求包</a>。</li>
</ul>
"""
            },
            {
                "id": "pop-income-ledger",
                "title": "1.2 Pop 每周收入账本逐项公式（统一基准：单个 Pop 群体每周 £）",
                "en": "Line-by-Line Weekly Pop Income Formulas",
                "html": """
<p>打开游戏内任意 Pop 面板的「经济」标签页，其<strong>每周总收入（<code>I<sub>total</sub></code>，单位：该 Pop 群体每周 £）</strong>由五大项相加构成。先明确<strong>基准与量纲统一规则</strong>：</p>
<ul>
  <li><strong>为何工资项除以 <code>10,000</code>？</strong>游戏底层把建筑基础工资率 <code>R<sub>w</sub></code> 定义为<strong>「每 10,000 名劳动力每周的英镑数（£ / 万人·周）」</strong>（全国默认回退值 £500/万人·周）。因此 <code>W</code> 名劳动力必须先换算为 <code>W / 10,000</code> 份标准万人包——例如 <strong>1,000 名劳工 = 0.1 份万人包</strong>，建筑工资率 £400 时周工资总额 = <code>0.1 × 400 = £40</code>。</li>
  <li><strong>为何受抚养收入与自给产出除以 <code>52</code>？</strong>二者的底层参数（受抚养年薪 <code>w<sub>d</sub></code>、自给年产出 <code>s<sub>0</sub></code>）均定义为<strong>「每名单个个体每年的英镑数（£ / 人·年）」</strong>，换算为周收入时直接乘以人数再除以一年 <code>52</code> 周。</li>
</ul>

<table class="data-table">
  <thead>
    <tr><th style="width:17%">账本收入项</th><th style="width:28%">精确公式（该 Pop 每周 £）</th><th>符号定义与 1.15.3 常数口径</th></tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>① 工资收入</strong></td>
      <td><code>I<sub>wage</sub> = (W / 10,000) × R<sub>w</sub> × k<sub>p</sub> × k<sub>c</sub></code></td>
      <td>
        • <code>W</code>：该 Pop 劳动力人数；<code>R<sub>w</sub></code>：所在建筑基础工资率（£ / 万人·周）。<br>
        • <code>k<sub>p</sub></code>（<strong>职业工资系数</strong>）：劳工 <code>1.0</code>，技工/职员/军人 <code>1.5</code>，农民 <code>2.0</code>，教士/工程师/店主 <code>3.0</code>，学者/官僚 <code>4.0</code>，军官 <code>5.0</code>，自耕农 <code>0.2</code>；<strong>贵族、资本家、奴隶 = 0</strong>（贵族与资本家在私营建筑不领工资，仅靠分红）。<br>
        • <code>k<sub>c</sub></code>（<strong>文化工资系数</strong>）：由<strong>公民权法 × 五档文化接纳度</strong>共同决定（<code>1 + 接纳度工资修正</code>）。例如<strong>民族至上</strong>法下五档依次为 <code>0.6 / 0.7 / 0.8 / 0.9 / 1.2</code>（暴力对抗 -40% 至完全接纳 +20%）；民族国家为 <code>0.5 ~ 1.25</code>；多元文化为 <code>0.8 ~ 1.0</code>（五档接纳度详见 <a href="ch10-culture-versions.html#acceptance-fervor">第十章 10.1</a>）。
      </td>
    </tr>
    <tr>
      <td><strong>② 受抚养人口收入</strong></td>
      <td><code>I<sub>dep</sub> = (D × w<sub>d</sub> / 52) × (1 + m<sub>d</sub>)</code></td>
      <td>
        • <code>D</code>：受抚养人口人数。<br>
        • <code>w<sub>d</sub></code>（<strong>职业受抚养年薪</strong>，£ / 人·年）：劳工/技工/职员/农民/工程师/学者/官僚/教士/店主/军人/军官均为 <code>£0.5</code>（即每万人每周 £96.15）；自耕农 <code>£0.25</code>（每万人每周 £48.08）；<strong>贵族、资本家、奴隶 = £0</strong>。<br>
        • <code>m<sub>d</sub></code>（<strong>受抚养收入修正</strong>）：童工法三档精确值为<strong>童工 <code>+30%</code> / 限制童工 <code>+15%</code> / 强制初等教育 <code>0%</code></strong>（非 -30%）。此项<strong>免征所得税</strong>。
      </td>
    </tr>
    <tr>
      <td><strong>③ 分红收入</strong></td>
      <td><code>I<sub>div</sub> = Π<sub>net</sub> × (S<sub>pop</sub> / S<sub>total</sub>) × (1 - r<sub>inv</sub>)</code></td>
      <td>
        • <code>Π<sub>net</sub></code>：建筑扣除现金储备存入后的周可分配利润；<code>S<sub>pop</sub> / S<sub>total</sub></code>：该 Pop 所占股权份额；<code>r<sub>inv</sub></code>：阶层再投资扣除率（先扣入投资池，剩余才发个人分红）。完整瀑布流、每股含义与 UI 查看路径详见 <a href="ch04-buildings-finance.html#profit-flow">第四章 4.1</a>。
      </td>
    </tr>
    <tr>
      <td><strong>④ 福利金</strong></td>
      <td><code>I<sub>wel</sub> = (W / 10,000) × R<sub>norm</sub> × β<sub>wel</sub> × L<sub>inst</sub></code></td>
      <td>
        • <code>R<sub>norm</sub></code>：国家基准工资（详见 <a href="ch02-wages-hiring.html#normal-wage">第二章 2.1</a>）；<code>β<sub>wel</sub></code> 与 <code>L<sub>inst</sub></code> 为社会保障法律倍率与机构等级。济贫法补贴失业与低薪群体；养老金直接挂钩受抚养人口，工业化后基准工资暴涨会大幅推高财政支出。
      </td>
    </tr>
    <tr>
      <td><strong>⑤ 自给产出</strong></td>
      <td><code>I<sub>sub</sub> = (W × s<sub>0</sub> / 52) × (1 + m<sub>s</sub>)</code></td>
      <td>
        • 仅自耕农拥有。<code>s<sub>0</sub></code>（<strong>每名自耕农劳动力年自给实物额</strong>）：免农奴/宅地/自耕农产权为 <strong><code>£4 / 人·年</code></strong>（每 1,000 劳动力每周 £76.92），农奴制/劳役庄园降至 <strong><code>£3 / 人·年</code></strong>；未整合州附加 <code>m<sub>s</sub> = -20%</code>。<br>
        • <strong>财务边界</strong>：自给产出属于非货币实物等价收入，<strong>不归属建筑商品产值，不由建筑营收支付，且免征所得税</strong>。
      </td>
    </tr>
  </tbody>
</table>

<div class="callout tip">
  <strong>童工法三档对低薪家庭的精确影响（实算：<code>W = 1,000</code> 劳工、<code>D = 3,000</code> 受抚养人、<code>R<sub>w</sub> = £500/万人·周</code>、<code>k<sub>p</sub> = 1.0, k<sub>c</sub> = 1.0</code>）：</strong><br>
  • 工资收入 = <code>(1,000 / 10,000) × 500 = £50.00 / 周</code><br>
  • <strong>童工 (<code>m<sub>d</sub> = +30%</code>)</strong>：受抚养收入 = <code>3,000 × 0.5 / 52 × 1.30 = £37.50</code>（占总收入 £87.50 的 <strong>42.9%</strong>）<br>
  • <strong>限制童工 (<code>m<sub>d</sub> = +15%</code>)</strong>：受抚养收入 = <code>£33.17</code>（占总收入 £83.17 的 <strong>39.9%</strong>）<br>
  • <strong>强制初等教育 (<code>m<sub>d</sub> = 0%</code>)</strong>：受抚养收入 = <code>£28.85</code>（占总收入 £78.85 的 <strong>36.6%</strong>）<br>
  在工业早期工资偏低时直接从「童工」切「强制初等教育」，该家庭免税现金流立刻减少 <code>£8.65 / 周 (-9.9%)</code>，往往导致底层 SoL 立刻跌 1 级。
</div>
"""
            },
            {
                "id": "pop-taxes",
                "title": "1.3 五类税收如何影响人口收入与支出",
                "en": "How All 5 Tax Types Affect Pop Income, Expenses & Expected SoL",
                "html": """
<p>税收直接从 Pop 每周账本扣除，分为<strong>定额人头/土地税</strong>、<strong>比例收入/分红税</strong>与<strong>嵌入式消费税</strong>三大形态。下表统一按单个 Pop 群体每周 £ 列出扣税公式与 1.15.3 五大税法精确税率：</p>

<table class="data-table">
  <thead>
    <tr><th>税种</th><th>每周扣税公式（单个 Pop £/周）</th><th>纳税对象</th><th>1.15.3 税法数值（极低 → 极高五档）</th></tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>① 土地税</strong></td>
      <td><code>T<sub>land</sub> = W × τ<sub>land</sub> / 52</code></td>
      <td>仅<strong>自耕农、农民</strong></td>
      <td>土地税制 <code>£0.40 → £1.00 / 劳动力·年</code>；人头税制减半为 <code>£0.20 → £0.50</code>；比例/累进税制为 0。</td>
    </tr>
    <tr>
      <td><strong>② 人头税</strong></td>
      <td><code>T<sub>poll</sub> = W × τ<sub>poll</sub> / 52</code></td>
      <td>所有<strong>非自耕农、非奴隶</strong>劳动力</td>
      <td>仅人头税制征收：<code>£0.40 → £1.00 / 劳动力·年</code>。极度累退（低薪劳工与富豪交一样多），重创底层 SoL。</td>
    </tr>
    <tr>
      <td><strong>③ 所得税</strong></td>
      <td><code>T<sub>inc</sub> = I<sub>wage</sub> × τ<sub>inc</sub></code></td>
      <td>所有领工资的劳动力</td>
      <td>人头税制 <code>5%–15%</code>；比例税制 <code>10%–30%</code>；累进税制 <code>10%–20%</code>。<strong>仅征工资，免征受抚养收入、分红与自给产出！</strong></td>
    </tr>
    <tr>
      <td><strong>④ 分红税</strong></td>
      <td><code>T<sub>div</sub> = I<sub>div</sub> × τ<sub>div</sub></code></td>
      <td>领取个人分红的持股人群</td>
      <td>比例税制 <code>2.5%–20%</code>；累进税制 <code>10%–30%</code>。<strong>仅对扣完投资池再投资后的到手个人分红征收</strong>，不直接扣减再投资基数。</td>
    </tr>
    <tr>
      <td><strong>⑤ 消费税</strong></td>
      <td><code>T<sub>cons</sub> = Σ<sub>g∈征税品</sub> (实际买单额<sub>g</sub> × τ<sub>cons</sub>)</code></td>
      <td>购买对应征税商品的所有 Pop</td>
      <td>全税法统一 <code>15% / 20% / 25% / 30% / 35%</code>（随税级变动）。内嵌于 Pop 商品支出账本；因在市场层加价，低市场接入度州效果同步打折。</td>
    </tr>
  </tbody>
</table>

<ul>
  <li><strong>税级对预期生活水平的额外惩罚（隐形激进源）</strong>：除直接抽走现金外，五档全国税级还会直接改动各阶层预期 SoL（极低 <code>-1/-2/-3</code>、低 <code>-0.5/-1/-1.5</code>、中 <code>0</code>、高 <code>+1.5/+2.5/+3.5</code>、极高 <code>+3/+5/+7</code>，依次对应下/中/上层）并缩放政府合法性（<code>+10 / +5 / 0 / -10 / -20</code>）。</li>
  <li><strong>未征收税款 vs 税收浪费（不会帮百姓省钱！）</strong>：州征税能力不足（每 1 点征税能力覆盖 <code>10,000</code> 人）或动乱导致的税收浪费，均只减少国库实收，<strong>Pop 账本依然按 100% 税率全额扣款</strong>，差额直接蒸发销毁。</li>
</ul>
"""
            },
            {
                "id": "subsistence-vs-wage",
                "title": "1.4 自耕农家庭 vs 普通雇工家庭核心账本对比",
                "en": "Subsistence Peasants vs Wage Laborers Household Comparison",
                "html": """
<p>自耕农与普通工厂雇工的经济表现差异，集中体现为三点：<strong>① 自耕农 95% 生活需求靠每名劳动力每年 £4（农奴 £3）的非货币自给产出满足，市场消费仅为常人的 5%，抗物价波动极强；② 脱离土地税制后几乎不贡献税收与工业品市场需求；③ 庄园持有自给农会将其再投资效率最高腰斩 -50%，因此工业化中后期必须拆光自给农。</strong></p>

<table class="data-table">
  <thead>
    <tr><th>账本维度</th><th>自耕农家庭（自给农场）</th><th>普通雇工家庭（私营工厂）</th><th>关键机制影响</th></tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>市场消费倍率 <code>c<sub>pop</sub></code></strong></td>
      <td><strong><code>0.05</code>（仅 5%）</strong></td>
      <td><strong><code>1.00</code>（100% 全额）</strong></td>
      <td>100 万自耕农产生的市场有效买单仅相当于 5 万工人。</td>
    </tr>
    <tr>
      <td><strong>工资与自给实物</strong></td>
      <td>职业工资系数 <code>k<sub>p</sub> = 0.2</code>；另有<strong>每名劳动力 <code>£4 / 年</code></strong> 非货币自给产出（农奴/劳役 <code>£3</code>，不归建筑产值）</td>
      <td><code>k<sub>p</sub> = 1.0</code>（技工 1.5 / 工程师 3.0）；自给产出 <code>£0</code></td>
      <td>自给产出免税且不受粮价暴涨致命冲击，托住 SoL 6–8 底座；折算全国基准工资时每 £1 自给产出计 £150 等效工资率。</td>
    </tr>
    <tr>
      <td><strong>受抚养年薪 <code>w<sub>d</sub></code></strong></td>
      <td><code>£0.25 / 人·年</code></td>
      <td><code>£0.50 / 人·年</code></td>
      <td>虽仅为工人一半，但在 5% 市场消费下已轻松覆盖大半现金支出。</td>
    </tr>
    <tr>
      <td><strong>纳税结构</strong></td>
      <td>仅缴<strong>土地税</strong> + 极少量消费税</td>
      <td>缴<strong>人头税 + 所得税 + 全额消费税</strong></td>
      <td>去农化是扩充国家税基与国内工业市场的第一引擎。</td>
    </tr>
    <tr>
      <td><strong>雇佣、预期与政治</strong></td>
      <td>始终允许无业流入且豁免 10% 比例锁（见 <a href="ch02-wages-hiring.html#hiring-engine">Ch02 2.3</a>）；识字率预期仅 <code>×0.25</code>（见 <a href="#literacy-qualifications">1.6</a>）；政治参与基数低（见 <a href="ch05-politics-laws.html#pop-political-power">Ch05 5.1</a>）</td>
      <td>受 10% 比例锁与 +10% 挖人门槛约束；全额计入识字预期与较高政治参与</td>
      <td>自给农是完美的“工业劳动力蓄水池”，拆光前庄园再投资率最多被扣 <code>-50%</code>（见 <a href="ch04-buildings-finance.html#profit-flow">Ch04 4.1</a>）。</td>
    </tr>
  </tbody>
</table>

<div class="callout warn">
  <strong>同规模周账本对照（<code>W = 1,000</code> 劳动力 + <code>D = 3,000</code> 受抚养人 = <code>0.25</code> 份消费单位，按 Wealth 8 基准包 £280、物价 0%）：</strong><br>
  • <strong>普通工厂劳工</strong>：市场需全额买 <code>0.25 × £280 = £70.00 / 周</code>。若新厂基础工资率 <code>R<sub>w</sub> = £400 / 万人·周</code>，因 1,000 人为 <code>0.1</code> 份万人包，周工资 = <code>0.1 × 400 = £40.00</code>，加受抚养收入 £28.85 = <code>£68.85</code>，交 15% 所得税 (£6) 后仅剩 <code>£62.85</code> → <strong>直接跌破 Wealth 8</strong>。<br>
  • <strong>非农奴自耕农</strong>：市场只需买 <strong>5%</strong> 消费包 = <code>0.25 × £280 × 0.05 = £3.50 / 周</code>；仅受抚养现金就有 <code>£14.42 / 周</code>，外加微薄工资与每劳动力 £4/年 的免税自给实物抵扣 95% 生活包，轻松稳住 SoL 7–8。<br>
  👉 可前往 <a href="pop-economy.html">Pop &amp; 自耕农账本实算器</a> 切换预设亲自拉动参数对比。
</div>
"""
            },
            {
                "id": "pop-needs-prestige",
                "title": "1.5 消费单位、需求包组成与商品替代完整数学公式",
                "en": "Consumer Units, Buy Packages & Complete Goods Substitution Math",
                "html": """
<h4>1) 有效消费单位（Consumer Units）与消费包基准总额</h4>
<p>计算商品需求时，受抚养人口仅按劳动力的一半（<code>0.5×</code>）消耗商品，因此一个 Pop 的有效消费单位为：</p>
<div class="formula-box">
  U = ( W + 0.5 × D ) / 10,000
</div>
<ul>
  <li><strong>妇女权利法的数学红利</strong>：同样 <code>40,000</code> 总人口，25% 劳动力下为 <code>10,000 劳 + 30,000 受抚养 → U = 2.50 份</code>；开启妇女选举权（40% 劳动力）变为 <code>16,000 劳 + 24,000 受抚养 → U = 2.80 份</code>——领工资人数暴涨 <strong>+60%</strong>，但总消费包仅增 <strong>+12%</strong>。</li>
  <li><strong>Wealth 1–99 基准消费包</strong>：<code>00_buy_packages.txt</code> 定义了每 <code>1.0</code> 份消费单位在各财富等级下每个需求组 <code>N</code> 的基准英镑预算 <code>B<sub>N</sub>(w)</code>（如 <code>wealth_10</code> 总额 <strong>£355</strong>，<code>wealth_11</code> <strong>£392</strong>，<code>wealth_20</code> <strong>£921</strong>；全表见 <a href="pop-economy.html">消费包 1–99 矩阵</a>）。Pop 在需求组 <code>N</code> 的周基准预算为：<code>E<sub>N</sub> = U × B<sub>N</sub>(w) × c<sub>pop</sub></code>（<code>c<sub>pop</sub></code> 自耕农为 0.05，其余为 1.0）。</li>
</ul>

<h4>2) 需求组内部「商品替代」四步完整公式（1.15.3 源码逻辑）</h4>
<p>先明确两个极易混淆的口径：① 替代权重依据的是本国所属<strong>「共同市场（Market）」层级的卖单总量 <code>S<sub>g</sub></code></strong>（并非单州本地卖单）；② 公式里的<strong>基准价 <code>P<sub>g,base</sub></code> 是商品固定的基础定价</strong>（如谷物 £20、鱼 £20、肉 £30，见 <a href="ledgers.html#goods">54 商品表</a>），<strong>不是</strong>实时波动的市场价。</p>

<div class="formula-box">
  步骤① 市场基准供给额占比：<code>s<sub>g</sub> = ( S<sub>g</sub> × P<sub>g,base</sub> ) / Σ<sub>j∈N</sub> ( S<sub>j</sub> × P<sub>j,base</sub> )</code><br>
  步骤② 按组内上下限截断：<code>s̃<sub>g</sub> = clamp( s<sub>g</sub>, s<sub>g,min</sub>, s<sub>g,max</sub> )</code><br>
  步骤③ 乘偏好与名贵系数并归一化：<code>u<sub>g</sub> = s̃<sub>g</sub> × ω<sub>g</sub> × μ<sub>g</sub></code>，<code>θ<sub>g</sub> = u<sub>g</sub> / Σ<sub>j∈N</sub> u<sub>j</sub></code><br>
  步骤④ 折算每周购买件数与实际支出：<code>q<sub>g</sub> = ( E<sub>N</sub> × θ<sub>g</sub> ) / P<sub>g,base</sub></code>，<code>实际支出<sub>g</sub> = q<sub>g</sub> × P<sub>g,local</sub></code>
</div>

<ul>
  <li><strong>符号逐项说明</strong>：
    <ul>
      <li><code>s<sub>g,min</sub>, s<sub>g,max</sub></code>：<code>00_pop_needs.txt</code> 中该商品的供给份额下限与上限（如基础食品各品 <code>s<sub>max</sub> = 0.9</code>，取暖木材 <code>s<sub>max</sub> = 0.5</code>）。若市场中某商品卖单为 0 且 <code>s<sub>min</sub> = 0</code>，则 <code>s̃<sub>g</sub> = 0</code>；若全组供给为 0，100% 需求由该组 <code>default</code> 默认商品兜底（按 +75% 极值价硬买）。</li>
      <li><code>ω<sub>g</sub></code>：商品基础权重（如基础食品：谷物 <code>0.85</code>、鱼/肉/水果 <code>1.0</code>、加工食品 <code>1.15</code>；取暖：木材 <code>0.75</code>、煤 <code>2.0</code>、油 <code>3.0</code>）。</li>
      <li><code>μ<sub>g</sub></code>：偏好与名贵综合乘数（详见下表）。</li>
      <li><code>P<sub>g,local</sub></code>：该商品在 Pop 所在州的实际本地成交价（受 MAPI 与市场接入度决定，见 <a href="ch03-market-trade.html#price-shortage">Ch03 3.1</a>）。可见：<strong>消费包固定的是购买件数 <code>q<sub>g</sub></code> 而非花费金额</strong>——本地价越低，同等收入越能托起更高 SoL。</li>
    </ul>
  </li>
</ul>

<h4>3) 文化痴迷、宗教禁忌与名贵商品的精确作用（含“预算匀出”机制）</h4>
<table class="data-table">
  <thead><tr><th>机制</th><th>对消费包各需求组预算 <code>E<sub>N</sub></code> 的影响</th><th>对组内替代乘数 <code>μ<sub>g</sub></code> 与份额的影响</th><th>其他 1.15.3 常数</th></tr></thead>
  <tbody>
    <tr>
      <td><strong>文化痴迷</strong></td>
      <td><strong>总预算守恒、组间重分配</strong>：含痴迷商品的需求组预算先 <strong><code>+25%</code></strong>，同时<strong>将其余不含痴迷的需求组预算按比例等幅下调</strong>（把省出的基准英镑额度“匀”给痴迷组），保证整个消费包的总基准额 <code>B(w)</code> 不变。</td>
      <td><code>μ<sub>g</sub> × 1.5</code>，且该商品份额下限强制拉至 <code>50%</code></td>
      <td>基础年生成率 <code>0.5%</code> × 供给倍率（上限 3×）；供给含名贵商品时生成率再乘最高 <strong><code>×5.0</code></strong>（<code>1 + 4.0</code>）。</td>
    </tr>
    <tr>
      <td><strong>宗教禁忌</strong></td>
      <td>与痴迷对称：含禁忌的需求组预算 <strong><code>-25%</code></strong>，省出的基准英镑额度按比例分摊给同消费包其余需求组。</td>
      <td><code>μ<sub>g</sub> × 0.5</code></td>
      <td>无替代品时仍会少量购买；大幅压低本国该商品消费。</td>
    </tr>
    <tr>
      <td><strong>名贵商品</strong></td>
      <td>不改变需求组总预算 <code>E<sub>N</sub></code>。</td>
      <td><code>μ<sub>g</sub> × (1 + 0.5 × f<sub>prestige</sub>)</code>（纯名贵供给时 <strong><code>×1.5</code></strong>）</td>
      <td>同组抢份额产生「正牛/负牛」效应（详见 <a href="econ-model.html#needs">经济模型页</a>）；按名贵占比提供最高 <strong><code>+0.2 SoL</code></strong>（缩放 0.4×）；工业投入端更给最高 <strong><code>+20% 吞吐</code></strong>。</td>
    </tr>
  </tbody>
</table>
"""
            },
            {
                "id": "literacy-qualifications",
                "title": "1.6 识字率、预期生活水平、职业资质与人口晋升",
                "en": "Literacy, Expected Standard of Living, Qualifications & Pop Promotion",
                "html": """
<p>识字率既是现代科技与职业晋升的发动机，也是推高国民「预期生活水平（Expected SoL）」并引发中后期激进浪潮的双刃剑。</p>

<h4>1) 预期生活水平（Expected SoL）完整公式</h4>
<div class="formula-box">
  E<sub>SoL</sub> = ( E<sub>strata</sub> + 5 × L<sub>lit</sub> × k<sub>sub</sub> + Δ<sub>tax</sub> ) × m<sub>state</sub>
</div>
<ul>
  <li><code>E<sub>strata</sub></code>（<strong>阶层基础预期</strong>）：下层 <code>5</code>、中层 <code>10</code>、上层 <code>15</code>。</li>
  <li><code>5 × L<sub>lit</sub> × k<sub>sub</sub></code>（<strong>识字率抬升项</strong>）：识字率 <code>L<sub>lit</sub> ∈ [0, 1]</code> 每满 100% 固定抬高 <code>+5</code> 预期 SoL；但<strong>自耕农享有 <code>k<sub>sub</sub> = 0.25</code> 折减</strong>（满识字最多仅 +1.25，因此自耕农远比工厂工人安贫乐道）。</li>
  <li><code>Δ<sub>tax</sub></code>（<strong>税级修正</strong>）：极低税 <code>-1 / -2 / -3</code>，高税 <code>+1.5 / +2.5 / +3.5</code>，极高税 <code>+3 / +5 / +7</code>（下/中/上层）。</li>
  <li><code>m<sub>state</sub></code>（<strong>州修正</strong>）：已整合州 <code>1.0</code>，<strong>未整合州 <code>0.67</code>（-33%）</strong>。当实际 SoL 低于预期 SoL 时，Pop 每月按差值持续转化为激进分子（<code>0.3%/月 × 差值</code>），同时在工作满意度中扣分（<code>3 × (SoL - E<sub>SoL</sub>)</code>）。</li>
</ul>

<h4>2) 识字率增长、科研上限与生育惩罚</h4>
<ul>
  <li><strong>识字率增速</strong>：受「教育获取度（学校机构等级 + Pop 财富 + 促进社会流动法令）」牵引，基础月增长率 <code>0.2%/月</code>（向教育获取度上限收敛）。</li>
  <li><strong>科技双引擎</strong>：全国平均识字率直接提供最高 <code>+150</code> 每周创新力上限（基础 <code>50</code> → 满识字 <code>200</code>）与最高 <code>+75</code> 科技传播速率。</li>
  <li><strong>生育率副作用</strong>：Pop 识字率每升高，承受线性递增的出生率惩罚（满 100% 识字时 <code>-10%</code> 出生率）。</li>
</ul>

<h4>3) 职业资质（Qualifications）与人口晋升</h4>
<div class="formula-box">
  月新增某职业资质人数 = 0.0003 × W × 职业资质潜力分 × ( 1 + 接纳度资质修正 + 州法令修正 )
</div>
<ul>
  <li><strong>公民权法接纳度资质惩罚（1.15.3 源码实锤）</strong>：低接纳度文化的资质增速惩罚由公民权法统一施加——<strong>暴力对抗 <code>-50%</code>、文化抹除 <code>-30%</code>、公开歧视 <code>-10%</code></strong>（二等公民与完全接纳 <code>0%</code>）。</li>
  <li><strong>各职业差异化门槛</strong>：例如工程师要求非农奴且识字率 &gt; 20%（技工 ×5、职员 ×4 飞速晋升），军官要求高接纳度或现役军人晋升——完整分职业资格矩阵与 10% 比例锁详见 <a href="ch02-wages-hiring.html#hiring-engine">第二章 2.3</a>。</li>
</ul>
"""
            },
            {
                "id": "wealth-sol-growth",
                "title": "1.7 财富升降红线 (102%/98%)、粮食安全饥荒与人口增长曲线",
                "en": "Wealth Progression, Food Security, Famine & Demographic Curve",
                "html": """
<p>每周结算完总收入 <code>I<sub>total</sub></code> 与总支出（商品实际支出 + 五类直接税）后，引擎判定财富等级 <code>w</code> 变动：</p>
<ul>
  <li><strong>升财富红线</strong>：当 <code>I<sub>total</sub> ≥ 1.02 × 下一级(w+1)总支出</code> 时，财富进度按基础速度 <code>0.2</code>（随盈余加速）上涨，满 100% 升至 <code>w + 1</code>。</li>
  <li><strong>降财富红线</strong>：当 <code>I<sub>total</sub> &lt; 0.98 × 当前级(w)总支出</code> 时，财富进度按 <code>0.1 × 5</code>（5 倍赤字倍率）下跌，归零降至 <code>w - 1</code>。介于两线之间则稳定维持当前财富等级。</li>
  <li><strong>最终生活水平</strong>：<code>SoL = w + 医疗/名贵商品消费加成(最高 +0.2) - 污染/饥荒惩罚</code>。</li>
  <li><strong>粮食安全与州饥荒红线</strong>：个体粮食安全分低于 <code>0.6</code> 预警、低于 <code>0.4</code> 轻度饥饿（政治参与度 +25%）、低于 <code>0.2</code> 重度饥饿（死亡率暴涨、政治参与度 +75%）。单州<strong>饥饿人口 ≥ 35%</strong> 或 <strong>重度饥饿 ≥ 15%</strong> 时爆发州级饥荒。</li>
  <li><strong>人口自然增长四拐点（月率）</strong>：
    <ul>
      <li><code>SoL &lt; 5</code>：死亡率高于出生率（SoL=0 时月死 <code>0.55%</code> &gt; 月生 <code>0.45%</code>），人口萎缩；</li>
      <li><code>SoL = 5 → 10</code>：死亡率骤降、出生率维持 <code>0.45%/月</code> 平台期，净增速起飞；</li>
      <li><code>SoL = 15</code>：<strong>自然净增速理论峰值</strong>（此时死亡率跌至出生率的 <code>35%</code>）；</li>
      <li><code>SoL = 15 → 25</code>：出生率线性滑至 <code>0.06%/月</code>、死亡率 <code>0.045%/月</code>，超过 25 进入低生低死稳态。</li>
    </ul>
  </li>
</ul>
"""
            },
        ],
        "redlines": [
            ("10,000 / 52", "账本双量纲换算", "建筑工资率按每 10,000 劳动力/周计；受抚养年薪、自给产出(£4/年)与人头/土地税按单人/年÷52计。"),
            ("+30%/+15%/0%", "童工法三档精确值", "童工+30%、限制+15%、强制初等教育 0%（非-30%）；受抚养收入免征所得税。"),
            ("5% / £4年", "自耕农核心底座", "市场消费仅 5%，非农奴每劳动力年自给 £4（不归建筑产值），但压低庄园再投资 -50%。"),
            ("102% / 98%", "财富升降缓冲红线", "周收入 ≥ 下级支出 102% 升财富；< 当级支出 98% 按 5× 赤字倍率降财富。"),
        ],
        "discussion": None,
        "quick_links": [
            ("Pop & 自耕农账本对比实算器", "pop-economy.html"),
            ("1.15.3 需求替代与名贵商品评级", "econ-model.html"),
            ("15 大职业收支参数全表", "ledgers.html#pop_types"),
        ],
    },
    {
        "id": "ch02",
        "num": "02",
        "slug": "ch02-wages-hiring.html",
        "pillar": "economy",
        "title": "工资定价、职业资格、雇佣闭环与炼钢算例",
        "en": "Wage Determination, Qualifications, Hiring Engine & Steel Mill Case Study",
        "subtitle": "彻底拆解 Vic3 1.15.3 劳动力市场黑盒：基准工资(Normal Wage)、建筑每周 ±10% 调薪闭环、200 雇员忽略规则、职业资格精确条件、10%/30% 比例锁、工作满意度公式，并附「炼钢厂是否切贝塞麦转炉」6 步贯穿算例。",
        "engine": "建筑利润率 & 现金储备 → 触发涨薪(+10%/周) / 降薪(-10%/周) / 裁员(-5%) → 检定职业资格池、+10% 挖人红线与工作满意度(Job Satisfaction) → 在 1%–10% 周速率与 10% 比例锁内完成转职。",
        "upstream": [
            ("人口资格与收支", "ch01-pop-ledger.html", "识字率/财富/接受度生成职业资格池；消费价决定员工实际 SoL"),
            ("建筑盈亏与商品价", "ch04-buildings-finance.html", "毛利润率、生产率与现金储备决定建筑是否肯加薪/扩招"),
        ],
        "downstream": [
            ("去农化与工业化速度", "ch04-buildings-finance.html", "决定自耕农能否迅速流入工厂、高阶工厂是否卡缺工程师"),
            ("国内迁移与求职者", "ch01-pop-ledger.html", "工作满意度为负的在职者成为求职者，直接推动州际移民"),
            ("政府与军费开支", "ch04-buildings-finance.html", "国库发给官僚/学者/军人的工资直接锚定国家基准工资"),
        ],
        "sections": [
            {
                "id": "normal-wage",
                "title": "2.1 国家基准工资 (Normal Wage) 与政府/最低工资锚点",
                "en": "Normal Wage, Government Wages & Minimum Wage Anchor",
                "html": """
<p><strong>国家基准工资 (Normal Wage)</strong> 是整个国家所有<strong>已整合州（Incorporated States）</strong>内所有<strong>非政府建筑</strong>基础工资率的加权平均值（若全国无任何私营建筑，回退至 <code>NORMAL_WAGE_RATE_FALLBACK = £500 / 万人·周</code>）。</p>
<ul>
  <li><strong>自耕农的折算权重</strong>：自给农建筑也会参与基准工资计算，每 <code>1.0</code> 单位自给产出折算为 <code>SUBSISTENCE_OUTPUT_AVERAGE_WAGE_RATE_FACTOR = 150</code> 的等效工资率。</li>
  <li><strong>全局硬上下限</strong>：任何建筑的基础工资率不得低于 <code>MINIMUM_WAGE_RATE = £10</code>，不得高于 <code>MAXIMUM_WAGE_RATE = £100,000</code>（每 10,000 劳工每周）。</li>
  <li><strong>三大传导链路</strong>：
    <ol>
      <li><strong>政府与军队工资</strong>：行政机构、大学、兵营、海军基地直接按 <code>国家基准工资 × 预算档位倍率（极低/低/中/高/极高）</code> 发薪。</li>
      <li><strong>最低工资法 (Minimum Wage)</strong>：按 <code>国家基准工资 × 机构倍率</code> 强制锁死全国私营建筑工资下限。<em>陷阱：一旦高利润工业（汽车/石油/金融区）把全国基准工资拉高，高档最低工资会把低利润基础产业（粮农/电厂/铁路）压到永久亏损！</em></li>
      <li><strong>福利金（济贫法/养老金）</strong>：同样锚定国家基准工资。</li>
    </ol>
  </li>
</ul>
"""
            },
            {
                "id": "wage-adjustment",
                "title": "2.2 私营建筑每周调薪闭环（涨薪、降薪、裁员与 200 雇员忽略规则）",
                "en": "Weekly Building Wage Adjustment Loop (1.15.3 Exact Constants)",
                "html": """
<p>新建建筑在前 <code>BUILDING_INITIAL_WAGE_WEEKS = 2</code> 周内锁定初始工资（<code>STARTING_WAGE_RATE_MULTIPLIER = 1.0</code>，自给农 <code>0.5</code>）。此后每周最多调整 <code>MAX_WAGE_STEP_CHANGE = ±10%</code>。调薪决策同时检查<strong>建筑利润率</strong>与<strong>显著员工目标财富</strong>：</p>

<table class="data-table">
  <thead>
    <tr><th>决策动作</th><th>常规工业利润率红线</th><th>所有权建筑(金融区/庄园)</th><th>自给农建筑</th><th>员工财富/目标 SoL 判定条件</th></tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>① 主动涨薪 (+10%/周)</strong></td>
      <td>利润率 <code>≥ 20%</code></td>
      <td>利润率 <code>≥ 50%</code></td>
      <td>利润率 <code>≥ 70%</code></td>
      <td>满足以下任一即涨薪：<br>1) <strong>安抚防激进</strong>：建筑内任意显著 Pop 的调整后财富 <code>≤ 0.9 × 目标财富</code>；<br>2) <strong>高薪抢人</strong>：建筑招不到人且当前雇佣率 <code>≤ 50%</code>（<code>BUILDING_MAX_EMPLOYMENT_FRACTION_TO_RAISE_WAGES = 0.5</code>，雇佣率过半后不再盲目加薪抢人！）。</td>
    </tr>
    <tr>
      <td><strong>② 允许扩招雇佣</strong></td>
      <td>利润率 <code>≥ 15%</code></td>
      <td>利润率 <code>≥ 50%</code></td>
      <td>—</td>
      <td>同时要求非补贴建筑预计年人均产值不低于 <code>£3</code>；若现金储备 <code>&gt; 75%</code> 且雇佣率 <code>&lt; 50%</code>，即使低利润也允许继续招人。</td>
    </tr>
    <tr>
      <td><strong>③ 降薪 (-10%/周)</strong></td>
      <td>利润率 <code>≤ 10%</code></td>
      <td>利润率 <code>≤ 30%</code></td>
      <td>利润率 <code>≤ 50%</code></td>
      <td>当利润率跌破阈值（或亏损且现金储备 <code>≤ 50%</code>），或<strong>全部显著 Pop</strong> 的调整后财富均 <code>≥ 1.2 × 目标财富</code> 时，建筑压低工资。</td>
    </tr>
    <tr>
      <td><strong>④ 宁愿裁员 (-5%) 不降薪</strong></td>
      <td>持续亏损且储备不足</td>
      <td>同左</td>
      <td>—</td>
      <td>若任意显著 Pop 财富已跌破 <code>0.66 × 目标财富</code>（<code>BUILDING_PREFER_LAYOFFS_TARGET_WEALTH_MULT = 0.66</code>），建筑优先裁员 <code>5%</code> 并锁定 <code>4 周</code> 禁止重招；被裁人口中有 <code>10%</code> 立刻激进化。</td>
    </tr>
  </tbody>
</table>

<p><strong>关于「200 雇员忽略小 Pop」规则（精确边界）</strong>：为了防止建筑里某一个只有几十人的零星少数文化/宗教 Pop 绑架整座大厂的调薪决策，1.15.3 规定：<strong>当建筑总雇员 ≥ 200 人时，劳动力不足 50 人的微小 Pop 会被调薪评估忽略</strong>；若建筑本身总雇员不足 200 人，则所有 Pop 都会参与评估。</p>

<h4>目标财富（Target Wealth）与四大修正因子（1.15.3 源码实锤）</h4>
<div class="formula-box">
  基准目标财富 = 0.67 × 员工预期生活水平(Expected SoL) × 生产率慷慨系数 × (1 + 外资折减) × [所有权建筑 ×0.75]
</div>
<ul>
  <li><strong>基准折扣 <code>0.67</code></strong>（<code>BUILDING_WAGES_EXPECTED_SOL_TARGET_FACTOR = 0.67</code>）：资本家只以预期 SoL 的 67% 作为基准线，再乘以 <code>0.9</code>（涨薪线）/ <code>1.2</code>（降薪线）/ <code>0.66</code>（裁员线）。</li>
  <li><strong>高生产率慷慨加成</strong>：当该建筑生产率超过同类全国平均的 <code>75%</code> 时，超出部分按 <code>0.5</code> 系数提高发薪慷慨度（最高在 <code>2.5×</code> 封顶）。</li>
  <li><strong>分红与福利防压薪保护</strong>：领分红员工评估财富乘以 <code>1 - 0.5 × 分红占收入比</code>；领福利乘以 <code>1 - 0.8 × 福利占收入比</code>，防止雇主因员工有外快就恶意压薪。</li>
  <li><strong>外资持股克扣（<code>BUILDING_FOREIGN_OWNERSHIP_WAGE_FACTOR = -0.25</code>）</strong>：100% 外国资本持股的建筑，目标工资直接 <strong>-25%</strong>！</li>
</ul>
"""
            },
            {
                "id": "hiring-engine",
                "title": "2.3 雇佣队列、职业比例锁 (10%/30%)、挖人门槛与职业资格精确矩阵",
                "en": "Hiring Rate, Employment Proportionality, Poaching & Exact Qualifications",
                "html": """
<p>工厂利润爆表却招不到人，100% 由以下四条源码硬规则控制：</p>
<ol>
  <li><strong>动态周雇佣速率（1% → 10%）</strong>：每周最少招满编的 <code>1%</code>，最多 <code>10%</code>。招人成功则下周上限 +1%，失败则 -1% 并触发 <code>4 周冷却</code>（除非期间加薪或调率）。</li>
  <li><strong>职业比例锁（10% / 30%）与自耕农豁免</strong>：不同职业的雇佣率差值达到 <code>10%</code> 时，工厂立刻停招领先职业（如工程师雇佣率 20%、劳工达 30% 即停招劳工）；差值达 <code>30%</code> 时甚至强制解雇多余职业。<strong>自耕农例外</strong>：自给农建筑享有两项特权——① <strong>始终允许吸纳失业者</strong>（不受常规建筑利润率 ≥15% 扩招红线限制），② <strong>豁免 10% 职业比例锁</strong>（农地里多少自耕农都能直接进出，不会互相卡死）。</li>
  <li><strong>在职挖人门槛（+10% 涨薪）</strong>：从失业或自耕农抽人几乎无阻力；但从<strong>其他在职建筑挖人</strong>，新岗位预计综合收入（工资 + <code>2.0×</code> 预估分红）必须比原岗位高出至少 <code>+10%</code>！</li>
  <li><strong>职业资格（Qualifications）精确条件矩阵（破除「全职业统一 ×0.1 文化惩罚」误解）</strong>：不同高阶职业在 <code>common/pop_types/*.txt</code> 中的门槛各不相同，并非一刀切：
    <table class="data-table">
      <thead><tr><th>高阶职业</th><th>核心资格门槛与加速来源（1.15.3 源码）</th><th>文化接纳度限制</th></tr></thead>
      <tbody>
        <tr><td><strong>工程师 (Engineers)</strong></td><td><strong>排除农奴制下的自耕农</strong>；要求识字率 <code>&gt; 20%</code>，基础分 <code>(识字率 - 0.2)×10 + 财富/20</code>；<strong>技工 ×5、职员 ×4</strong> 飞速晋升</td><td><strong>无统一 ×0.1 文化惩罚</strong>！主要卡在识字率与农奴制</td></tr>
        <tr><td><strong>军官 (Officers)</strong></td><td>识字率与基础资格驱动，现役军人晋升极快</td><td><strong>硬性接纳门槛</strong>：要求文化接纳度 <code>&gt; 二等公民阈值</code>（或本身已是现役军人）！被歧视文化极难出军官</td></tr>
        <tr><td><strong>资本家 / 贵族</strong></td><td>极高财富与识字率驱动，店主/工程师/官僚更易晋升</td><td>受文化接纳度显著约束（低接纳度大幅削减晋升速率）</td></tr>
        <tr><td><strong>学者 / 官僚 / 教士</strong></td><td>高识字率（&gt;20%–30%）核心驱动，职员与中产晋升快</td><td>官僚/学者受文化与宗教接纳度强约束，殖民地常需移民或开「促进社会流动」</td></tr>
      </tbody>
    </table>
  </li>
</ol>
"""
            },
            {
                "id": "job-satisfaction",
                "title": "2.4 工作满意度 (Job Satisfaction) 公式与教育/科技跨代成本",
                "en": "Job Satisfaction Exact Formula, Literacy & Tech Era Penalty",
                "html": """
<p>工作满意度 <code>&lt; 0</code> 且不在政府/补贴建筑工作的在职成年人即为<strong>求职者 (Jobseekers)</strong>（主动跳槽、晋升或推动州际移民）：</p>
<div class="formula-box">
  Job Satisfaction = -130 (基础值)<br>
  + 1000（新雇佣保护期，或能负担当前消费包与税收时 +1000；负担不起时 <strong>-100</strong>）<br>
  + 100 × 岗位吸引力(下限 0.10) + 50（政府岗位）<br>
  + 3 × (当前SoL - 预期SoL) + 2 × (当前SoL - 本州同阶层均值) + 1 × (当前SoL - 全国同阶层均值)<br>
  + 1 × (建筑基础工资率 - 国家基准工资) + 50 × clamp(分红/工资, -5, +5)<br>
  - 1 × (具备更高基础 SoL 职业资格的劳动力百分比，如 80% 劳工有技工资质 → -80)
</div>
<p><strong>教育、识字率与科技研发跨代惩罚</strong>：每 <code>1%</code> 识字率直接提升创新力软上限（基准 <code>50 + 1.5 × 识字率%</code>，满识字上限 200 点有效创新，超出部分按 <code>20%</code> 溢入科技传播）。同时，提前跨时代研究高阶科技会承受<strong>跨时代成本惩罚</strong>：每超前当前已解锁时代的缺口，研究基础点固定增加 <strong><code>+25%</code>（每多缺一项前置时代门槛叠加）</strong>——因此盲目直冲跨两代黑科技往往性价比极低，不如先补齐本时代关键工业前置。</p>
"""
            },
            {
                "id": "steel-case-study",
                "title": "2.5 实战 6 步贯穿算例：炼钢厂到底要不要切「贝塞麦转炉」？",
                "en": "6-Step Practical Case Study: Switching Steel Mills to Bessemer Process",
                "html": """
<p>把前两章所有机制串成一条实操决策链：假设你在 1850 年代解锁了<strong>贝塞麦转炉 (Bessemer Process)</strong>，单级炼钢厂投入从「铁30 + 煤30 → 钢65」升级为「<strong>铁60 + 煤30 → 钢90</strong>」，雇员结构变为 <code>3,000 劳工 + 1,000 技工 + 500 工程师</code>，同时产生 <code>+15</code> 州污染。切换前必须顺次过一遍这 6 步检定：</p>
<ol>
  <li><strong>① 查投入品短缺红线（Ch03）</strong>：铁消耗瞬间翻倍（30→60）！若本州/全国铁矿买单会超过卖单 2 倍（<code>卖/买 &lt; 0.5</code>），不仅铁价顶到 +75%，钢厂还会吃最高 <code>-50%</code> 短缺惩罚，切换瞬间由盈转亏。</li>
  <li><strong>② 查工程师资格与 10% 比例锁（Ch02 2.3）</strong>：转炉需要 <code>500</code> 名工程师。如果本州仍是农奴制或识字率 &lt;20%，工程师雇佣率会死卡在 30%，触发 10% 比例锁把劳工和技工全卡死在 40%！</li>
  <li><strong>③ 查钢价跌幅与毛利润率 20%/15%/10%（Ch02 2.2）</strong>：钢产量 +38% 后，若下游工具厂/钢构建造部门没同步扩建，钢价跌到 -40% 会让炼钢厂利润率跌破 <code>15%</code>（停招）甚至 <code>10%</code>（降薪抽储备）。</li>
  <li><strong>④ 查 MAPI 同州配套（Ch03）</strong>：把贝塞麦炼钢厂建在<strong>有铁矿+煤矿的同州</strong>，能绕开 (1 - MAPI) 的本地溢价直接吃廉价本地铁煤，利润率往往比无矿州高出 15–25 个百分点！</li>
  <li><strong>⑤ 查污染对本地 SoL 的反噬（Ch01）</strong>：每级转炉 +15 污染，大规模堆在低医疗等级人口大州会压低当地 SoL、拉高死亡率（提前备好医疗机构或分散到矿业州）。</li>
  <li><strong>⑥ 查闭环建力效率（<a href="econ-model.html">闭环模型页</a>）</strong>：在铁矿供应充足且下游消化良好时，贝塞麦转炉能把<strong>单级建点（600 CP）对应的钢产出大幅拉升</strong>，配合钢构建造部门把全国基建成本从 £720/点砍到 £540/点，是中期工业化的核心跃迁点！</li>
</ol>
"""
            },
        ],
        "redlines": [
            ("±10% / 周", "MAX_WAGE_STEP_CHANGE", "私营建筑每周最多涨薪或降薪 10%，新建建筑前 2 周锁薪。"),
            ("20% / 15% / 10%", "利润率三道红线", "常规工业：≥20% 涨薪，≥15% 扩招，≤10% 降薪/抽储备（所有权建筑为 50/50/30%）。"),
            ("10% / 30%", "职业比例锁红线", "两职业雇佣率差 ≥10% 停招领先职业；≥30% 强制解雇多余职业。"),
            ("≥200 雇员", "忽略小 Pop 调薪线", "总雇员 ≥200 时忽略 <50 劳力的小 Pop，避免零星人群绑架大厂调薪。"),
        ],
        "discussion": {
            "title": "雇佣卡死与工资螺旋实战排障",
            "html": """
<ul>
  <li><strong>Q：为什么我的高利润钢铁厂/汽车厂只雇了 20% 就彻底卡住不动了？</strong><br>A：90% 是触发了 <code>10% 职业比例锁</code>：查看雇员面板，往往是<strong>工程师</strong>缺口严重（当地仍在农奴制或识字率 ≤20% 导致无资格增长），锁死了劳工与技工招募。解法：废农奴制、在当地开「促进社会流动」法令、降一级低工程师 PM 过渡。</li>
  <li><strong>Q：为什么开补贴 (Subsidies) 后，补贴建筑瞬间吸干全州劳动力并拖垮全国财政？</strong><br>A：补贴建筑无视利润率红线强制加薪抢人，按 +10% 挖人门槛把全州工厂抽干，并把<strong>国家基准工资</strong>推上天，连带拉爆行政费、军费、福利金与最低工资。开补贴前务必先切省人自动化 PM 并确认本州有闲置劳动力。</li>
</ul>
"""
        },
        "quick_links": [
            ("建筑调薪与满意度实算器", "lab.html#calc"),
            ("1.15.3 61 建筑闭环模型评级", "econ-model.html"),
            ("15 大职业工资权重与资格表", "ledgers.html#pop_types"),
        ],
    },
    {
        "id": "ch03",
        "num": "03",
        "slug": "ch03-market-trade.html",
        "pillar": "economy",
        "title": "商品市场、MAPI、世界市场与海峡贸易",
        "en": "Market Pricing, MAPI, World Market Hubs, Trade Profit, Strait Tolls & Piracy",
        "subtitle": "系统拆解商品定价公式、MAPI 与市场接入度联动、垄断判定与溢价、短缺两档惩罚、世界市场枢纽评分、贸易优势价格乘数、国际贸易利润分配，以及海上贸易航线、海峡通行费、贸易偏好与海盗劫掠机制。",
        "engine": "本地买卖单与全国市场买卖单 → 有效权重 (MAPI × 市场接入度) 合成州成交价(±75%) → 贸易中心经世界市场枢纽按贸易优势自动进出口，利润在港口、国库、海峡控制国与贸易中心间分账。",
        "upstream": [
            ("建筑生产与消费包", "ch01-pop-ledger.html", "生产方式产生工业买卖单，人口消费包产生终端买单"),
            ("公司特许与垄断", "ch11-companies.html", "公司垄断产生最高 +20% 价格溢价，贸易特许权与名贵出口推高贸易优势"),
            ("外交条约(贸易特权/过境)", "ch07-treaties.html", "贸易特权 +100 优势、条约港 +200 优势、禁运 -100 优势、过境权打通内陆出海口"),
        ],
        "downstream": [
            ("人口生活水平", "ch01-pop-ledger.html", "州本地成交价直接缩放人群消费包支出"),
            ("工业利润与吞吐", "ch04-buildings-finance.html", "投入品短缺最高压减 -50% 至 -75% 建筑产出，价差决定工业与贸易中心盈利"),
        ],
        "sections": [
            {
                "id": "price-shortage",
                "title": "3.1 商品定价公式 (±75%)、MAPI、垄断溢价与短缺惩罚",
                "en": "Price Formula, Effective MAPI, Monopoly Impact & Input Shortage Penalties",
                "html": """
<h4>1) 市场定价与有效 MAPI 公式</h4>
<p>所有可交易商品的价格围绕基准价（<code>P<sub>base</sub></code>，见 <a href="ledgers.html#goods">54 种商品全表</a>）在 <code>[-75%, +75%]</code> 区间内浮动，满幅供需比为 <code>2:1</code>：</p>
<div class="formula-box">
  P<sub>market</sub> = clamp( P<sub>base</sub> × [ 1 + 0.75 × ( B - S ) / min( B, S ) ], 0.25 × P<sub>base</sub>, 1.75 × P<sub>base</sub> )<br>
  P<sub>local</sub> = P<sub>state</sub> + ( P<sub>market</sub> - P<sub>state</sub> ) × ( MAPI × M<sub>acc</sub> )
</div>
<ul>
  <li><code>P<sub>base</sub></code>：商品基准价；<code>B</code>、<code>S</code>：该市场（或该州本地）的总买单量与总卖单量。</li>
  <li><code>P<sub>state</sub></code>：仅按本州自身买卖单算出的纯本地价；<code>P<sub>market</sub></code>：整个国家市场的统一市场价。</li>
  <li><code>MAPI</code>（市场接入价格影响）：全国基础值为 <code>75%</code>，未整合州 <code>-10%</code>，法律与科技来源见 <a href="metrics.html#mapi"><strong>核心数值反查器 → MAPI</strong></a>。</li>
  <li><code>M<sub>acc</sub></code>（州市场接入度）：由本州基础设施与港口提供，上限 <code>100%</code>。有效联动权重为 <code>MAPI × M<sub>acc</sub></code>。</li>
</ul>
<p><strong>算例</strong>：若某州纯本地铁价 <code>£25</code>、全国市场铁价 <code>£55</code>，该州 <code>MAPI = 80%</code>、因缺铁路 <code>M<sub>acc</sub> = 50%</code>，则有效权重仅 <code>0.8 × 0.5 = 0.40</code>，最终成交价为 <code>£25 + (£55 - £25) × 0.40 = £37</code>。缺基础设施会同时压低矿区售价、抬高工业区原料进价。</p>

<h4>2) 垄断判定与垄断溢价</h4>
<ul>
  <li><strong>垄断如何判定</strong>：当国家对某类建筑授予<strong>公司垄断</strong>（通过向公司授予垄断特许权）或设立<strong>国家垄断</strong>（全国上限 <code>5</code> 个，每个消耗 <code>100</code> 权威力）时，仅垄断持有方有权新建该类建筑（完整规则与私有化折扣见 <a href="ch11-companies.html#company-monopoly">第十一章 11.4 垄断机制</a>）。</li>
  <li><strong>价格溢价机制</strong>：受垄断建筑生产的商品在市场上会产生最高 <strong><code>+20%</code></strong> 的额外价格上浮，按该商品卖单中「垄断方供给占比 <code>f<sub>mono</sub></code>」线性缩放：
    <div class="formula-box">ΔP<sub>mono</sub> = +20% × f<sub>mono</sub></div>
    若市场内某商品 <code>50%</code> 的卖单由垄断建筑产出，则价格额外上浮 <code>+10%</code>；若 <code>100%</code> 由垄断产出，则上浮满额 <code>+20%</code>。
  </li>
</ul>

<h4>3) 短缺惩罚的定义、触发条件与两档影响</h4>
<p><strong>定义</strong>：当建筑所需投入品在市场或本州处于严重供不应求状态时，建筑将承受持续扩大的产出削减惩罚（<code>Shortage Penalty</code>）。</p>
<ul>
  <li><strong>触发红线</strong>：当且仅当供给满足 <strong><code>S / B &lt; 0.5</code></strong>（卖单严格不足买单的一半）时触发。恰好 <code>S / B = 0.5</code> 时价格封顶 <code>+75%</code>，但尚未触发短缺。</li>
  <li><strong>两档影响上限</strong>：
    <table class="data-table">
      <thead><tr><th>供需状态</th><th>最大产出惩罚</th><th>适用情形说明</th></tr></thead>
      <tbody>
        <tr><td><strong>部分短缺</strong>（<code>0 &lt; S / B &lt; 0.5</code>）</td><td>最高 <strong><code>-50%</code></strong></td><td>市场仍有部分卖单供给，惩罚上限随缺口比例线性增长至 <code>-50%</code></td></tr>
        <tr><td><strong>完全断供</strong>（<code>S = 0</code> 且 <code>B &gt; 0</code>）</td><td>最高 <strong><code>-75%</code></strong></td><td>该项投入品在市场内卖单完全归零，惩罚直接跃升至 <code>-75%</code></td></tr>
      </tbody>
    </table>
  </li>
  <li><strong>爬坡与恢复速度</strong>：触发后每日向目标惩罚推进 <code>1%</code>（军工建筑恶化速度 <code>×5</code>）；供需恢复至 <code>S / B ≥ 0.5</code> 后，每日按最大上限的 <code>1%</code> 消退（满 <code>-50%</code> 惩罚需约 50 天完全清除）。</li>
</ul>
<p><em>注：名贵商品作为建筑投入品提供的最高 <code>+20%</code> 吞吐加成属于建筑产出乘区，详见 <a href="ch04-buildings-finance.html#building-throughput">第四章 4.3 建筑吞吐量总览</a> 与 <a href="ch11-companies.html#company-prestige">第十一章 11.5 名贵商品效应</a>。</em></p>
"""
            },
            {
                "id": "world-market-trade",
                "title": "3.2 世界市场枢纽、贸易优势、关税与世界贸易利润分配",
                "en": "World Market Hubs, Trade Advantage, Tariffs & Profit Distribution",
                "html": """
<p>对外贸易由各州的<strong>贸易中心 (Trade Center)</strong> 自动对接<strong>世界市场 (World Market)</strong> 完成：贸易中心消耗商船与贸易容量，根据本国市场价与世界市场价的差额自主决定进出口品类与规模。</p>

<h4>1) 世界市场枢纽与「枢纽评分」的作用</h4>
<p><strong>枢纽评分的作用</strong>：每个连续的市场区域最多设立 <strong><code>4</code> 个世界市场枢纽</strong>（相邻枢纽海距须 <code>≥ 700</code>）。市场内所有州都必须经由最近的枢纽接入世界市场，且该枢纽也是所有对外海上贸易航线的起终点。<strong>枢纽评分用于评选本市场区域内哪几个沿海州当选世界市场枢纽</strong>：</p>
<ul>
  <li>州距离最近枢纽越远，其<strong>世界市场接入度 (World Market Access)</strong> 越低（随距离线性衰减，距离达 <code>1,000</code> 时跌至最低 <code>25%</code>）；枢纽所在海域冬季中度结冰降 <code>-15%</code>、重度结冰降 <code>-33%</code>，遭海军满封锁降 <code>-75%</code>。因此将高阶港口与贸易中心集中在温暖、贴近主产区的沿海州，可稳固枢纽选址并最大化全国世界市场接入度。</li>
</ul>
<div class="formula-box">
  H = ( 10 × L<sub>port</sub> + GDP / 100,000 + 0.1 × C<sub>trade</sub> + B<sub>cap</sub> ) × m<sub>ice</sub> × m<sub>stick</sub>
</div>
<ul>
  <li><code>L<sub>port</sub></code>：该州港口等级；<code>GDP</code>：该州年 GDP；<code>C<sub>trade</sub></code>：该州总贸易容量。</li>
  <li><code>B<sub>cap</sub></code>：市场首都所在州固定加 <code>100</code>，其余州为 <code>0</code>。</li>
  <li><code>m<sub>ice</sub></code>：海冰修正（无冰 <code>1.0</code>、中度结冰 <code>0.75</code>、重度结冰 <code>0.50</code>）；<code>m<sub>stick</sub></code>：已成为枢纽的州享有 <code>2.0</code> 粘性倍率，避免枢纽频繁跳动。</li>
</ul>

<h4>2) 贸易优势 (Trade Advantage) 与价格乘数如何影响市场</h4>
<p>每一种商品的<strong>进口</strong>与<strong>出口</strong>分别独立计算本国的贸易优势 <code>A</code>，并与世界市场中参与该商品交易的全局加权平均优势对比，得到<strong>相对优势 <code>A<sub>rel</sub> = A<sub>本国</sub> / A<sub>世界均</sub></code></strong>。相对优势通过<strong>价格乘数</strong>直接改写贸易中心的国际结算价：</p>
<div class="formula-box">
  P<sub>trade</sub> = P<sub>world</sub> × [ 1 + 0.25 × ( A<sub>rel</sub> - 1 ) ]
</div>
<ul>
  <li><strong>对出口市场的影响</strong>：当出口相对优势 <code>A<sub>rel</sub> &gt; 1</code> 时，本国贸易中心能以<strong>高于世界均价</strong>的实际结算价售出商品（例如 <code>A<sub>rel</sub> = 1.8</code> 时卖价上浮 <code>+20%</code>），扩大出口价差、拉高贸易中心利润并吸引更多出口运量，进而支撑国内工厂维持高价高产。</li>
  <li><strong>对进口市场的影响</strong>：当进口相对优势 <code>A<sub>rel</sub> &gt; 1</code> 时，本国贸易中心能以<strong>低于世界均价</strong>的等效采购价抢购国际紧缺原料，既压低国内下游工厂的原料成本，又在世界市场紧缺时挤出低优势竞争对手。</li>
  <li><strong>核心影响因素</strong>（全部法律、科技、集团原则与州特质修正来源见 <a href="metrics.html#trade_advantage"><strong>核心数值反查器 → 贸易优势</strong></a>）：
    <ul>
      <li><strong>基础与产能</strong>：基础值 <code>100</code>；本国市场区域产量占全球比例最高 <code>+200</code>（乘以市场接入度，仅出口）。</li>
      <li><strong>公司与名贵</strong>：本国名贵商品供给占比最高 <code>+100</code>（仅出口）；公司<strong>贸易特许权</strong>提供 <code>+50</code>；贸易中心投入 100% <strong>名贵商船</strong>令总贸易优势整体 <strong><code>×1.25</code></strong>。</li>
      <li><strong>外交与条约</strong>：贸易特权条约最高 <code>+100</code>、条约港最高 <code>+200</code>（按对向贸易覆盖占比缩放）；被禁运 <code>-100</code> 或交战 <code>-75</code>（取较重一项）。</li>
    </ul>
  </li>
</ul>

<h4>3) 关税与补贴档位</h4>
<p>各商品的进出口关税并非固定百分数，而是按<strong>当前贸易法法定上限的比例</strong>分档：低档 <code>25%</code>、高档 <code>50%</code>、最高档 <code>100%</code>（例如重商主义法定上限为进口 50% / 出口 20%，其高档关税实际为进口 <code>25%</code> / 出口 <code>10%</code>）。调整税档后有 7 天反悔期与 3 个月冷却。对世界市场新交易商品启用进口补贴会触发 <code>×20</code> 贸易中心抢购意愿。</p>

<h4>4) 世界贸易的利润是如何分配的？</h4>
<p>贸易中心赚取的毛差价为国际结算价与国内本地价之差（出口为 <code>P<sub>export</sub> - P<sub>local</sub></code>，进口为 <code>P<sub>local</sub> - P<sub>import</sub></code>），这笔交易总收入按如下链路在五大主体间分配：</p>
<table class="data-table">
  <thead><tr><th>分配去向</th><th>收款主体</th><th>结算规则与分配比例</th></tr></thead>
  <tbody>
    <tr><td><strong>① 商船运费</strong></td><td>本国<strong>港口 (Ports)</strong></td><td>每级贸易中心按生产方式固定采购 <code>3 / 4 / 5 / 6</code> 单位商船，货款直接构成港口建筑的营业收入</td></tr>
    <tr><td><strong>② 进出口关税 / 补贴</strong></td><td>本国<strong>政府国库</strong></td><td>按过境货值 × 对应档位税率划归国库（若开启进出口补贴，则反方向由国库向贸易中心拨款补差）</td></tr>
    <tr><td><strong>③ 海峡通行费</strong></td><td><strong>海峡控制国国库</strong></td><td>若海运航线途经收税海峡，按过境货值 × 海峡税率（最高 <code>20%</code>，控制两岸翻倍至 <code>40%</code>）划归控制国国库</td></tr>
    <tr><td><strong>④ 陆地过境权</strong></td><td>无直接利润抽成</td><td>过境权协议<strong>不从贸易利润中抽成</strong>；它的作用是允许内陆国借道邻国的世界市场枢纽，使内陆国贸易中心获得出海交易资格</td></tr>
    <tr><td><strong>⑤ 贸易中心净利</strong></td><td>员工工资 → <strong>所有者建筑</strong></td><td>扣除前三项支出及 <code>800</code> 职员 + <code>200</code> 店主工资后，剩余净利按 <a href="ch04-buildings-finance.html#profit-flow">第四章 4.1 瀑布流</a> 依次存入储备、汇入金融区 / 持有贸易特许权的公司总部 / 国营，并按规则提取投资池再投资与个人分红</td></tr>
  </tbody>
</table>
"""
            },
            {
                "id": "straits-piracy",
                "title": "3.3 海上贸易航线、海峡通行费、贸易偏好与海盗劫掠",
                "en": "Maritime Trade Lanes, Strait Tolls, Trade Preference, Diplomatic Catalysts & Piracy",
                "html": """
<h4>1) 逻辑前提：海上贸易航线从哪里来？</h4>
<p>当两个市场的贸易中心通过世界市场发生跨国商品往来时，引擎会自动在双方<strong>世界市场枢纽</strong>之间沿最短可通航海道生成<strong>海上贸易航线 (Maritime Trade Lanes)</strong>，由商船承运。当这些海道必须穿过关键咽喉水道（如博斯普鲁斯、直布罗陀、苏伊士、巴拿马、丹麦海峡、霍尔木兹、马六甲等）时，便进入海峡管辖范围。</p>

<h4>2) 海峡通行权限、海峡通行费率与「单国控制两岸翻倍」</h4>
<p>任何国家只要控制某条海峡的<strong>任意一侧海岸</strong>，即成为该海峡的控制方，有权独立设定两项政策（调整后有 7 天宽限期与 6 个月冷却）：</p>
<ul>
  <li><strong>通行权限</strong>：<code>开放通行</code>、<code>禁止军事通行</code> 或 <code>完全关闭</code>（直布罗陀海峡例外，须同时控制两岸方可完全关闭）。</li>
  <li><strong>海峡通行费率（针对经过该海峡的国际贸易货值征收）</strong>：分为四档——无费 <code>0%</code>、低费 <code>5%</code>、中费 <code>10%</code>、高费 <code>20%</code>，税金直接归入控制国国库。</li>
  <li><strong>单国控制两岸税率翻倍（<code>×2.0</code>）</strong>：若同一国家同时控制海峡的<strong>两侧陆地</strong>，上述四档通行费率直接翻倍为 <strong><code>0% / 10% / 20% / 40%</code></strong>（并非两岸分别计算，而是直接以双倍税率向过境贸易征收）。</li>
</ul>

<h4>3) 什么是「贸易偏好 (Trade Preference)」？通行费如何迫使航线改道？</h4>
<p><strong>定义</strong>：贸易偏好是引擎用来决定本国贸易中心<strong>优先与哪一个外国市场/枢纽成交</strong>的权重指标。除常规外交与距离因子（同国家集团 <code>+50%</code>、贸易协定 <code>+400%</code>、无利益区 <code>÷1.25</code>、禁运 <code>÷3</code>、海距衰减）外，途经收税海峡的航线还会承受如下折减：</p>
<div class="formula-box">
  W<sub>pref,after</sub> = W<sub>pref,base</sub> / ( 1 + 0.05 × R<sub>toll</sub> )
</div>
<p>其中 <code>R<sub>toll</sub></code> 为海峡通行费百分数（如 <code>20</code> 或 <code>40</code>）：当单岸收高费 <code>20%</code> 时，经过该海峡的贸易偏好被直接 <strong><code>÷ 2</code></strong>；当两岸同控收高费 <code>40%</code> 时，贸易偏好被 <strong><code>÷ 3</code></strong>，迫使世界各国贸易中心减少经由该海峡的贸易量并转向其他贸易伙伴。</p>

<h4>4) 海峡不满与外交催化剂</h4>
<ul>
  <li><strong>海峡依赖度</strong>：当某国经由该海峡的国际贸易货值达到其年 GDP 的 <code>25%</code> 时，依赖度计为满额 <code>100</code>。依赖度达到 <code>≥ 5</code> 即开始产生<strong>海峡不满 (Strait Grievance)</strong>，每日持续削减双方关系直至对应档位下限：低费 <code>20</code>、中费 <code>0</code>、高费 <code>-20</code>、禁止军事通行 <code>0</code>、完全关闭 <code>-50</code>。</li>
  <li><strong>外交诱因（<a href="glossary.html?q=concept_diplomatic_catalyst">官方词条</a>，亦称外交催化剂）</strong>：外交诱因是引擎用来通知 AI 国家<strong>重算外交态度、调整战略目标或催生游说团</strong>的触发事件（详见 <a href="ch07-treaties.html#relations-attitudes">第七章 7.2</a>）。一旦控制国完全关闭海峡，对高依赖国家会立刻触发<strong>「海峡关闭」外交诱因</strong>，驱动 AI 转向敌对态度、以 <code>10%</code>（若封锁方国际地位更高则提高至 <code>20%</code>）概率催生反对封锁方的政治游说团，并可能借助 <a href="ch07-treaties.html#naval-threat">海军威胁</a> 发起强迫重开海峡的条约博弈。</li>
</ul>

<h4>5) 海盗劫掠机制</h4>
<ul>
  <li><strong>劫掠对象与上限</strong>：海盗舰队拦截公海上的枢纽间贸易航线；单条枢纽航线最多被劫走 <strong><code>25%</code></strong> 的过境货量，每点舰船航速对应劫掠 <code>0.3%</code> 贸易量。</li>
  <li><strong>变现与外交反噬</strong>：海盗将劫掠货物按 <strong><code>50%</code></strong> 折价变现直接入国库。当受害国被劫货值达到年 GDP 的 <code>0.1%</code>（轻度）或 <code>0.5%</code>（重度，严重度 <code>≥ 5</code>）时，触发海盗不满并每日持续拉低关系，下限分别压至 <code>-20</code> 与 <code>-50</code>。</li>
</ul>
"""
            },
        ],
        "redlines": [
            ("严格 < 0.5", "短缺触发与两档惩罚", "卖/买 = 0.5 仅顶到 +75% 价；严格 <0.5 触发最高 -50% 惩罚，完全断供直达 -75%。"),
            ("MAPI × 接入", "本地价有效联动权重", "缺基础设施会让 MAPI 80% × 接入 50% 仅剩 40% 联动，双向压缩产区与工业区利润。"),
            ("0 / 10 / 20 / 40%", "两岸同控海峡费率", "单岸最高 20%（偏好 ÷2），控制两岸翻倍至 40%（偏好 ÷3），关闭海峡触发外交催化剂。"),
            ("25% / 50%", "海盗劫掠与变现红线", "单枢纽航线最高被劫 25% 货量，赃物按 50% 折现入国库，重度不满压关系至 -50。"),
        ],
        "discussion": None,
        "quick_links": [
            ("核心数值反查：贸易优势与 MAPI 全来源", "metrics.html#trade_advantage"),
            ("第十一章：公司、五大特许权、垄断与名贵商品", "ch11-companies.html"),
            ("54 种商品基准价与威望系数表", "ledgers.html#goods"),
            ("外交条约贸易特权/免税条款表", "ledgers.html#treaty_articles"),
        ],
    },
    {
        "id": "ch04",
        "num": "04",
        "slug": "ch04-buildings-finance.html",
        "pillar": "economy",
        "title": "建筑利润去向、所有权、吞吐量、建造与财政",
        "en": "Building Profit Flow, Ownership, Throughput, Construction & National Finance",
        "subtitle": "完整拆解建筑利润五级瀑布流（储备、股权分红、投资池再投资与 UI 查看路径、政府分红蒸发），结合私有化折上折、建造部门四档成本、建筑吞吐量（含名贵投入 +20%）与信用违约红线。",
        "engine": "建筑周毛利 → 现金储备(25%–50%) → 剩余净利按所有权股数汇入金融区/庄园/公司/工人/国库 → 私营先扣阶层再投资入池再发个人分红征分红税，国营按政府分红效率(25%+法律)入库。",
        "upstream": [
            ("商品价与工资", "ch02-wages-hiring.html", "决定建筑利润率、现金储备充盈速度与公司生产率"),
            ("经济体制法律", "ch05-politics-laws.html", "自由放任/干预/计划经济决定再投资效率、政府分红效率与私有化权限"),
        ],
        "downstream": [
            ("人群分红与政治力量", "ch01-pop-ledger.html", "所有权决定利润流向地主(庄园)、实业家(金融区)还是工人(合作社)"),
            ("国家威望与列强排名", "ch08-blocs-plays.html", "每 100 万 GDP 提供 3 点威望（属国 GDP 提供 1.5 点）"),
        ],
        "sections": [
            {
                "id": "profit-flow",
                "title": "4.1 核心专题：建筑利润的完整去向（哪些进储备、哪些进分红、哪些进投资池与国库）",
                "en": "Complete Building Profit Waterfall: Cash Reserves, Dividends, Reinvestment & Gov Efficiency",
                "html": """
<p>这是理解 Vic3 宏观资本滚雪球的绝对核心。一座盈利建筑每周赚到的钱，严格按照以下 <strong>5 级瀑布流</strong> 分配（全部常数直采 1.15.3 <code>00_defines.txt</code>、<code>00_code_static_modifiers.txt</code>、<code>01_economic_system.txt</code> 与 <code>11_private_infrastructure.txt</code>）：</p>

<ol>
  <li><strong>第一级：计算周毛利润 (Weekly Balance)</strong>
    <div class="formula-box">周毛利润 = 商品总产值 - 投入品总成本 - 员工总工资支出（亏损时若有补贴先由国库补平，否则抽取现金储备）</div>
  </li>
  <li><strong>第二级：优先存入现金储备 (Cash Reserves Deposit)</strong>
    <ul>
      <li>储备未满时，常规生产建筑每周抽走 <strong><code>25%–50%</code></strong> 利润存入自身现金储备（所有权建筑金融区/庄园仅抽 <strong><code>12.5%–25%</code></strong>）。</li>
      <li>按投资回报率（ROI）动态决定存满周期：高回报（ROI ≥ 25%）目标 <code>26 周</code> 存满，中回报（15%）<code>52 周</code>，低回报（≤ 5%）<code>78 周</code>。</li>
      <li><strong>储备一旦存满 100%</strong>，存入比例归零，<strong>周毛利润 100% 进入第三级总分红池！</strong></li>
    </ul>
  </li>
  <li><strong>第三级：按每级所有权（Ownership Shares）切分总分红——「每股」究竟是什么意思？</strong>
    <p>同一座建筑的不同等级可归不同所有者持有，剩余利润按持股等级归属先打给对应所有者建筑（金融区/庄园/公司总部），再按所有者建筑内部各职业的<strong>人均权重股数（Shares per Person）</strong>分配。具体算法为：</p>
    <div class="formula-box">
      某职业分得总分红比例 = ( 该职业劳动力人数 × 该职业每股权重 ) / Σ( 各持股职业劳动力人数 × 对应每股权重 )
    </div>
    <p><em>示例</em>：1 级私营金融区雇佣 <code>50 名资本家（每人 10 股 → 500 股）</code> 与 <code>25 名店主（每人 1 股 → 25 股）</code>，总股数 <code>525</code> 股——资本家群体分走 <code>500/525 ≈ 95.2%</code>，店主群体分走 <code>25/525 ≈ 4.8%</code>，同职业内部再按人头平分！（此外若国家破产，持股人群每股还会额外叠加 +5% 激进化。）</p>
    <table class="data-table">
      <thead><tr><th>所有者类型</th><th>股权分配结构（1.15.3 源码）</th><th>后续流向</th></tr></thead>
      <tbody>
        <tr><td><strong>金融区 (Financial District)</strong></td><td>私营：<code>资本家 10 股/人 + 店主 1 股/人</code>（公开募股后 <code>资本家 10 股/人</code>，另雇 25 官僚+25 职员；神圣经济原则加教士 2 股/人）</td><td>打入金融区盈利 → 扣自身工资与储备后，按股分给资本家/店主</td></tr>
        <tr><td><strong>庄园 (Manor House)</strong></td><td>私营：<code>贵族 10 股/人</code>（神圣经济原则加教士 1 股/人；国家无神论转官僚持有）</td><td>打入庄园盈利 → 分给贵族（受自耕农占比压低再投资）</td></tr>
        <tr><td><strong>公司总部 / 区域总部</strong></td><td>公司总部资本家/高管持股（合作社法律划给工人；计划经济划给政府）</td><td>海外区域总部将利润汇回母国总部的资本家与投资池</td></tr>
        <tr><td><strong>工人合作社 / 自营农场</strong></td><td>直接归本厂雇员（技工/工程师/劳工/农民）按岗位股权持有</td><td>拉高底层 SoL 与内需消费，但低阶层再投资率低于资本家</td></tr>
        <tr><td><strong>政府国有 (Government-Owned)</strong></td><td>无私有股权，直接进入第五级「政府分红」结算</td><td>受<strong>政府分红效率</strong>折损（大头会被直接蒸发）</td></tr>
      </tbody>
    </table>
  </li>
  <li><strong>第四级（私有部分）：先扣「投资池再投资」，剩余才发个人分红并征分红税！（附 UI 查看位置）</strong>
    <ul>
      <li><strong>极易搞反的顺序</strong>：每个持股阶层在拿到个人可支配分红<strong>之前</strong>，系统先按阶层基准再投资率切出一块直接打入<strong>国家投资池 (Investment Pool)</strong>：
        <ul>
          <li><strong>资本家 (Capitalists)</strong>：基准 <strong><code>30%</code></strong></li>
          <li><strong>贵族 / 店主 / 教士</strong>：基准 <strong><code>20%</code></strong></li>
          <li><strong>工程师 / 官僚</strong>：基准 <strong><code>15%</code></strong></li>
          <li><strong>技工 / 农民</strong>：基准 <strong><code>10%</code></strong></li>
        </ul>
      </li>
      <li><strong>投资池效率放大/缩水（白印钱或蒸发！）</strong>：实际进入投资池的钱 = <code>扣出额 × (1 + 经济法再投资效率修正) × (1 - 0.5 × 自耕农持股比)</code>。例如<strong>自由放任</strong>给资本家与店主巨额正效率修正（相当于凭空多印投资资金！），而<strong>传统主义</strong>给严重负效率修正（凭空蒸发资金！）。</li>
      <li><strong>个人实得分红与分红税</strong>：扣完再投资后剩下的钱（如资本家留下的 70%）正式写入 Pop 账本的「分红收入」，最后再按税法缴纳<strong>分红税 (Dividend Tax)</strong>——因此<strong>提高分红税不会直接削减投资池再投资基数</strong>！</li>
      <li><strong>🔎 游戏内在哪里查看再投资数值（1.15.3 实机 UI 路径）</strong>：
        <ol>
          <li><strong>单个建筑层面（最精确）</strong>：点开具体建筑 → 鼠标悬停 <strong>「每周结余」</strong> 金额 → 在「来自正值结余和提取储备金的 £X 的去向」里直接显示 <strong><code>再投资：£X</code></strong>（同框并列显示现金储备、劳动力分红、给其他建筑的分红、政府分红、分红税与自给建筑浪费）。<em>注意：被金融区/庄园/公司持股的普通工厂本身不扣再投资（利润先记入「给其他建筑的分红」），必须点开对应的<strong>金融区 / 庄园 / 公司总部</strong>（或自营/合作社/国营建筑）悬停「每周结余」才能看到扣出的再投资！</em></li>
          <li><strong>国家全局汇总（按建筑类型）</strong>：左侧栏 <strong>「预算」</strong> 面板（或「建造队列」面板）→ 悬停 <strong>「投资池」</strong> 金额 → 再悬停二级弹窗里的 <strong><code>+£X 再投资</code></strong>，即可展开全国各建筑类型（金融区/庄园/公司总部等）的每周再投资汇总明细。</li>
          <li><strong>单个 Pop（人群）层面注意</strong>：<strong>Pop 面板的「经济」标签页不单独显示再投资行</strong>（因为再投资已在建筑结算环节先扣除，Pop 经济页显示的「劳动力收入/分红」是扣完再投资后到手的部分）。若想查某持股 Pop 贡献的再投资，需点进其所在所有者建筑，悬停「每周结余」看该建筑的 <code>再投资</code> 总额与 <code>劳动力分红</code> 内该 Pop 的占比。</li>
        </ol>
      </li>
    </ul>
  </li>
  <li><strong>第五级（国有部分）：政府分红效率与利润蒸发（为什么不能盲目全盘国有？）</strong>
    <ul>
      <li>国有等级的利润分成两路：一部分按 <code>country_government_dividends_reinvestment_add</code> 强制注入投资池；剩余进入国库前必须乘以<strong>政府分红效率 (Government Dividends Efficiency)</strong>！</li>
      <li>1.15.3 基础政府分红效率仅为 <strong><code>25%</code></strong>（即默认白白蒸发 75% 利润！），各经济法叠加：<strong>干预主义 +25% → 50%</strong>、<strong>重农主义 +30% → 55%</strong>、<strong>计划经济 +40% → 65%</strong>（其余 35%–50% 依然彻底从经济体中蒸发销毁！）。</li>
      <li><em>1.15.3 源码补充校验</em>：虽然 <code>00_defines.txt</code> 定义了 <code>ECONOMY_OF_SCALE_NATIONALIZED_FRACTION_MULT = 0.5</code>，但开关 <code>USE_NATIONALIZED_ECONOMY_OF_SCALE_PENALTY = no</code> 默认关闭，因此 1.15.3 国营厂的核心软肋是<strong>政府分红蒸发与缺乏资本家 30%×高效再投资</strong>，而非规模经济减半。</li>
    </ul>
  </li>
</ol>
"""
            },
            {
                "id": "ownership-privatization",
                "title": "4.2 私有化/国有化造价、0.2 折公司垄断与建造部门四档成本表",
                "en": "Privatization (0.2x/0.1x), Nationalization & Construction Sector 4-Tier Costs",
                "html": """
<ul>
  <li><strong>私有化单价与折上折（精确算例）</strong>：基准价 <code>PRIVATIZATION_PER_LEVEL_COST = £250 × 建筑建造点数</code>（下限 100 点）。若授予某公司行业垄断权，该公司买厂乘 <code>×0.2</code>（<strong>2 折</strong>）；若开启禁止非公司私有化，再叠乘 <code>×0.1</code>（<strong>1 折</strong>），叠乘后为 <code>0.2 × 0.1 = 0.02 = 2%（即 0.2 折）</code>。
    <ul>
      <li>以 <strong>800 建造点的炼钢厂/重工厂</strong> 为例：原价 <code>£200,000</code> → 公司垄断价 <code>£40,000</code> → 仅限公司价 <code>£20,000</code> → 双重叠乘仅 <strong><code>£4,000</code></strong>！</li>
    </ul>
  </li>
  <li><strong>国有化单价与无偿没收代价</strong>：<code>NATIONALIZATION_PER_LEVEL_COST = £500 × 建造点数</code>（800 点厂 = <code>£400,000</code>，是私有化的 2 倍）。不给补偿金没收（<code>×3.0</code>）会让激进度与外交掉好感全部翻三倍（没收外国政府资产每级 -2→-6 关系，外国 Pop 资产每级 -1→-3）。</li>
</ul>

<h4>建造部门 (Construction Sector) 四档单点材料成本与电价临界点（基准价计算）</h4>
<table class="data-table">
  <thead>
    <tr><th>建造方式 PM</th><th>每级建造点</th><th>每级基准材料投入</th><th>每 1 点建造力基准材料费</th><th>实战切换红线</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>木造建筑</strong></td><td><code>2</code></td><td>25 布 + 75 木 = £2,000</td><td><strong><code>£1,000.00</code></strong></td><td>仅开局极缺铁时过渡，单点最贵！</td></tr>
    <tr><td><strong>铁构建筑</strong></td><td><code>5</code></td><td>40 木 + 20 布 + 50 铁 + 10 工具 = £3,600</td><td><strong><code>£720.00</code></strong></td><td>单点成本暴降 28%，开局第一优先目标！</td></tr>
    <tr><td><strong>钢构建筑</strong></td><td><code>10</code></td><td>50 钢 + 40 玻璃 + 10 炸药 + 20 工具 = £5,400</td><td><strong><code>£540.00</code></strong></td><td>再降 25%，中期工业化主力引擎</td></tr>
    <tr><td><strong>电弧焊建筑</strong></td><td><code>15</code></td><td>50 钢 + 40 玻璃 + 20 炸药 + 40 工具 + 40 电 = £7,900</td><td><strong><code>£526.67</code></strong>（另附州建造效率 +1%）</td><td><strong>电价临界点 £35</strong>！一旦本地电价高于 <code>£35</code>（基准价 £30 的 +16.7%），电弧焊单点材料费就会反超钢构！</td></tr>
  </tbody>
</table>
<p>👉 想查看全部 61 条产业链在「后期满电满化 / 无油替代 / 基准」下的<strong>Leontief 闭环建力产出与万人产值从夯到拉排序</strong>？请直接访问全新专题页：<a href="econ-model.html"><strong>1.15.3 闭环建筑与 41 类名贵商品评级台 →</strong></a></p>
"""
            },
            {
                "id": "building-throughput",
                "title": "4.3 建筑吞吐量总览（规模经济、公司加成与名贵投入 +20% 吞吐）",
                "en": "Building Throughput: Economy of Scale, Company Bonus & Prestige Goods (+20%)",
                "html": """
<p><strong>吞吐量 (Throughput)</strong> 是中后期突破劳动力上限的核心乘数：吞吐量每提升 <code>+1%</code>，建筑的<strong>全部原料投入与商品产出等比例增加 <code>+1%</code>，但雇员人数与工资总额保持不变</strong>，因此会直接拉升人均产值、生产率与毛利润率。</p>
<div class="formula-box">
  M<sub>tp</sub> = 1 + T<sub>scale</sub> + T<sub>comp</sub> + 0.20 × f<sub>prestige</sub> + T<sub>other</sub>
</div>
<ul>
  <li><code>T<sub>scale</sub></code>（<strong>规模经济</strong>）：同州同类建筑超过 1 级后，每多 1 级提供 <code>+1%</code> 吞吐，基础封顶 <code>20</code> 级（<code>+20%</code>），随生产科技逐步提升至最高 <code>+50%</code>；此外规模经济还受国家法律与科技修正。</li>
  <li><code>T<sub>comp</sub></code>（<strong>公司吞吐加成</strong>）：被公司持股的建筑享有公司基础吞吐加成（随国家威望排名放大），详见 <a href="ch11-companies.html#company-basics">第十一章 11.1 公司机制</a>。</li>
  <li><code>0.20 × f<sub>prestige</sub></code>（<strong>名贵投入品吞吐加成</strong>）：当建筑消耗的原料中包含名贵商品时，按名贵商品在建筑全部投入品<strong>基准价成本中的占比 <code>f<sub>prestige</sub></code></strong>，提供独立于规模上限的最高 <strong><code>+20%</code></strong> 吞吐加成。
    <br><em>算例</em>：若某工具厂的投入按基准价计为 <code>60%</code> 钢与 <code>40%</code> 木材，且全部钢均由名贵钢供应、木材为普通木材，则 <code>f<sub>prestige</sub> = 0.60</code>，该厂直接获得 <code>+12%</code> 吞吐加成。
  </li>
  <li><code>T<sub>other</sub></code>（<strong>其他来源</strong>）：包括科技、州特质、法令、电力/铁路周边加成与集团原则；未整合州的工业/政府/军事建筑承受 <code>-10%</code> 吞吐惩罚。全部修正来源见 <a href="metrics.html#throughput"><strong>核心数值反查器 → 建筑吞吐量</strong></a>。</li>
</ul>
<p><em>关于公司设立、五大特许权、区域总部、高管繁荣度、垄断与名贵商品的完整规则，已单设专章：<a href="ch11-companies.html"><strong>第十一章 · 公司、五大特许权、垄断与名贵商品</strong></a>。</em></p>
"""
            },
            {
                "id": "credit-bankruptcy",
                "title": "4.4 信用上限、金库上限、违约 (-5% 起步) 与破产机制",
                "en": "Credit Limit, Gold Reserves, Default & Bankruptcy",
                "html": """
<ul>
  <li><strong>国家信用上限（国债红线）</strong>：<code>信用上限 = £100,000 + 0.5 × 年GDP + 全国所有建筑当前现金储备之和</code>。<em>实用技巧：私有化把国营厂卖给金融区不仅给国库回血，建筑现金储备依然算入信用上限，因此“列强低息赤字→建厂→私有化回笼现金”是滚雪球最快引擎！</em></li>
  <li><strong>金库上限</strong>：<code>max(£1,000, 0.2 × 年GDP)</code>，超额存金遭遇剧烈边际衰减，白白浪费国力。</li>
  <li><strong>违约与破产</strong>：债务触及信用上限进入违约（Default），初始惩罚缩放为 <code>0.1</code>（满额 -50% 吞吐的 10%，即第一天起 <strong>-5 个百分点</strong>吞吐，随后 365 天线性恶化至满额 -50%）。宣告破产后，<strong>所有人群立刻 10% 激进化</strong>（持股人群每股再额外 +5%），负面修正需整整 <strong>10 年</strong>（<code>DECLARE_BANKRUPTCY_PENALTY_DURATION_YEARS = 10</code>）才衰减完毕。</li>
</ul>
"""
            },
        ],
        "redlines": [
            ("30% / 20% / 15%", "阶层再投资基准率", "资本家 30%、贵族/店主/教士 20%、工程/官僚 15%、技工/农 10%，先于个人分红扣除。"),
            ("25% + 法律", "政府分红效率与蒸发", "国营利润默认仅 25% 进国库（干预50%/计划65%），其余凭空蒸发销毁。"),
            ("£250 × 0.02 = 0.2折", "公司私有化折上折", "800点钢厂原价£20万，垄断+仅公司私有化后仅 £4,000（2% = 0.2折）。"),
            ("£526.67 / £35电", "建造部门临界点", "铁构£720→钢构£540→电弧焊£526.67；本地电价超过 £35 时钢构反超电弧焊。"),
        ],
        "discussion": {
            "title": "利润流向、投资与公司实战要点",
            "html": """
<ul>
  <li><strong>Q：为什么自由放任 (Laissez-Faire) 在中后期几乎碾压其他经济法？</strong><br>A：结合 4.1 瀑布流一目了然：① 强制私有化把 100% 工厂转入资本家（30% 最高再投资率）手里，彻底消灭国营 35%–75% 的政府分红蒸发；② 给资本家再投资效率巨额正加成（凭空印钱进投资池）；③ 额外公司槽 + 压低国债利率，完美支撑列强赤字建厂循环。</li>
  <li><strong>Q：比例税/累进税提高分红税，会不会把投资池打残？</strong><br>A：<strong>不会直接削减投资池！</strong>因为投资池再投资是在利润发放给个人<strong>之前</strong>扣除的，分红税只对资本家/贵族扣完再投资后拿到手的那部分个人分红征收。</li>
</ul>
"""
        },
        "quick_links": [
            ("第十一章：公司、特许权、垄断与名贵商品", "ch11-companies.html"),
            ("核心数值反查：建筑吞吐量与再投资来源", "metrics.html#throughput"),
            ("★ 1.15.3 61 建筑闭环模型与 41 名贵商品评级", "econ-model.html"),
            ("122 种建筑与 450 PM 全表", "ledgers.html#buildings"),
        ],
    },
    {
        "id": "ch05",
        "num": "05",
        "slug": "ch05-politics-laws.html",
        "pillar": "politics",
        "title": "利益集团、政治运动全周期、叛乱、立法与合法性",
        "en": "Interest Groups, Political Movement Lifecycle, Civil Wars, Law Enactment & Legitimacy",
        "subtitle": "全面解析 1.8–1.15.3 政治内核：合法性五档惩罚表、利益集团强权(20/18%)/边缘(5/4%)滞回线、政治运动「产生→发展→影响阶层与IG→演变为革命/分离叛乱」完整四阶段与全部常数、以及立法四结果精确区分。",
        "engine": "Pop财富/识字/诉求 → 政治运动产生与 34/33/33 支持度 & IG Clout → 施压 IG(+1000 人物意识形态权重) / 驱动立法四结果 / 激进 ≥75% 蓄力每 8 周检定爆发革命或分离内战。",
        "upstream": [
            ("人口财富与识字率", "ch01-pop-ledger.html", "财富查 buy_packages 给政治力量；识字率与饥饿提升政治参与度"),
            ("人物意识形态", "ch06-character-ideology.html", "IG 领袖个人意识形态直接覆写/叠加该集团对法律的赞成反对立场"),
        ],
        "downstream": [
            ("人物意识形态生成", "ch06-character-ideology.html#movement-pressure", "施压运动按 ×1000 核爆级权重改写下任 IG 领袖意识形态"),
            ("外交游说与条约", "ch07-treaties.html", "亲/反外游说团直接改变条约影响力成本(±50%)与接受度(±30)"),
        ],
        "sections": [
            {
                "id": "ig-thresholds",
                "title": "5.1 人群政治参与、政治力量、IG 滞回线与合法性五档全表",
                "en": "Pop Political Engagement, Political Strength, IG Hysteresis & Legitimacy",
                "html": """
<h4 id="pop-political-power">1) 人群的「政治参与度」与「政治力量」完整计算</h4>
<p>并非所有人口都能影响国家政治：一个 Pop 中只有<strong>「政治活跃 (Politically Active)」</strong>的那部分成员才会把自己的政治力量投给利益集团，其余成员归为<strong>「政治不活跃 (Politically Inactive)」</strong>（不产生任何 IG 影响力）。</p>
<div class="formula-box">
  ① 政治参与率：<code>E<sub>pol</sub> = clamp( ( e<sub>base</sub> + e<sub>lit</sub> × L<sub>lit</sub> ) × m<sub>eng</sub>, 0, 1 )</code><br>
  ② 财富政治力量：<code>PS<sub>wealth</sub> = 活跃人数 × f<sub>PS</sub>(w) × ( 1 + m<sub>state</sub> + m<sub>acc</sub> + m<sub>other</sub> )</code><br>
  ③ 利益集团影响力：<code>Clout<sub>IG</sub> = ( Σ PS<sub>wealth→IG</sub> + PS<sub>votes→IG</sub> ) / 全国总政治力量</code>
</div>
<ul>
  <li><strong>各职业政治参与参数（<code>e<sub>base</sub> + e<sub>lit</sub> × 识字率</code>，1.15.3 源码）</strong>：
    <ul>
      <li><strong>资本家 / 贵族 / 学者 / 军官</strong>：<code>0.70 + 0.30 × L<sub>lit</sub></code>（即便 0% 识字也有 70% 参与政治，天生的政治精英）；</li>
      <li><strong>工程师</strong>：<code>0.50 + 1.00 × L<sub>lit</sub></code>（50% 识字即 100% 全员参政）；<strong>官僚 / 教士</strong>：<code>0.50 + 0.50 × L<sub>lit</sub></code>；</li>
      <li><strong>农民</strong>：<code>0.40 + 0.40 × L<sub>lit</sub></code>；<strong>店主</strong>：<code>0.30 + 0.60 × L<sub>lit</sub></code>；<strong>技工</strong>：<code>0.25 + 0.60 × L<sub>lit</sub></code>；</li>
      <li><strong>职员 / 军人</strong>：<code>0.20 + 0.60 × L<sub>lit</sub></code>；<strong>劳工</strong>：<code>0.10 + 0.70 × L<sub>lit</sub></code>；<strong>自耕农</strong>：<strong><code>0.10 + 0.50 × L<sub>lit</sub></code></strong>（0% 识字仅 10% 参政，90% 政治冷漠！）。</li>
    </ul>
    外部乘数 <code>m<sub>eng</sub></code>：<strong>轻度饥饿 +25% / 重度饥饿 +75%</strong>；研究<strong>「政治鼓动」科技 ×1.5</strong>（瞬间唤醒全国底层参政！）。
  </li>
  <li><strong>财富基数与地域/接纳修正</strong>：<code>f<sub>PS</sub>(w)</code> 按财富等级 <code>w</code> 查 <code>00_buy_packages.txt</code>（如 Wealth 10 仅 <code>1.5</code>、Wealth 20 达 <code>18</code>、Wealth 30 飙升，富豪单人政治力量是穷人的数十倍）；<strong>首都州 <code>+25%</code></strong>，<strong>未整合州 <code>-50%</code></strong>；公民权法对低接纳度文化扣减政治力量（如民族至上 <code>-40% / -30% / -20% / -10% / +20%</code>）；有选举法时再叠加各政党按选票获得的<strong>选票政治力量 <code>PS<sub>votes</sub></code></strong>。</li>
</ul>

<h4>2) 利益集团强权 / 边缘滞回红线与满意度区间</h4>
<ul>
  <li><strong>强权集团 (Powerful)</strong>：影响力 <code>&gt; 20%</code> 晋升强权，跌破 <code>18%</code> 失去强权（2% 滞回）。强权集团特质效果 <strong>翻倍 (+100%)</strong>，但强权在野固定 <code>-1</code> 满意度。</li>
  <li><strong>边缘化集团 (Marginalized)</strong>：不在阁且影响力 <code>&lt; 4%</code> 跌入边缘，升破 <code>5%</code> 解除边缘（特质减半 -50%、无法入阁）。例外：在有选举制的国家，若受 <code>≥ 3%</code> 人口支持可加入政党脱边缘（跌破 <code>2%</code> 失去此豁免）。</li>
  <li><strong>满意度区间 [-20, +20]</strong>：现行法律总评锁在 <code>[-5, +5]</code>；效忠/激进满 100% 分别为 <code>+15 / -15</code>；刚改法记忆持续 <strong>60 个月</strong>（普通 ±5 / 立场差≥2 ±10 / ≥3 ±20）；特质档位 <code>+5 开心 / +10 效忠 / -5 不满 / -10 愤怒</code>（2 点粘性防横跳）。</li>
</ul>

<h4>3) 政府合法性 (Legitimacy) 五档全表（1.15.3 实机档位）</h4>
<table class="data-table">
  <thead><tr><th>合法性区间</th><th>档位名称</th><th>立法与激进/效忠核心效果</th></tr></thead>
  <tbody>
    <tr><td><strong><code>90 – 100</code></strong></td><td>义正辞严 (Righteous)</td><td>立法速度大幅加快 + 持续产出大量效忠分子</td></tr>
    <tr><td><strong><code>75 – 89</code></strong></td><td>合法政府 (Legitimate)</td><td>立法速度加快 + 稳定产出效忠分子</td></tr>
    <tr><td><strong><code>50 – 74</code></strong></td><td>可以接受 (Acceptable)</td><td>中性安全区：正常立法速度，不额外产生激进或效忠</td></tr>
    <tr><td><strong><code>25 – 49</code></strong></td><td>存在争议 (Contested)</td><td>立法速度显著变慢 + 持续产出激进分子</td></tr>
    <tr><td><strong><code>0 – 24</code></strong></td><td>非法政府 (Illegitimate)</td><td><strong>彻底禁止发起新立法！</strong>并疯狂产出激进分子、推高内战风险</td></tr>
  </tbody>
</table>
<p><em>改组代价</em>：超出上限每多塞 1 个 IG/政党扣 <code>-20 合法性</code>；政府内意识形态分歧乘以 <code>2.5</code> 扣合法性。选后 <code>6 个月</code> 内改组免费；平时踢出执政 IG 立刻激进化该 IG 支持者的 <strong><code>25%</code></strong>。</p>
"""
            },
            {
                "id": "movements-civilwar",
                "title": "5.2 核心专题：政治运动全生命周期（产生 → 发展 → 影响阶层与 IG → 演变为叛乱）",
                "en": "Political Movements Complete Lifecycle: Spawn, Growth, IG Impact & Civil War",
                "html": """
<p>在 1.8–1.15.3 中，41 种常驻政治运动（意识形态运动、宗教少数派、文化少数派/民族主义等，详见 <a href="ledgers.html#political_movements">41 政治运动全表</a>）是驱动国家改革、操纵人物词条与引爆内战的核心引擎。下面完整拆解其<strong>四大生命阶段</strong>：</p>

<h4>阶段一：运动是如何产生的？</h4>
<ul>
  <li><strong>触发与支持度门槛</strong>：必须满足该运动的脚本 <code>creation_trigger</code>（如对应科技解锁、或尚未实行它主张的法律），且预计支持度达到 <strong><code>MOVEMENT_DEFAULT_MIN_SUPPORT_TO_CREATE = 2.5%</code></strong>。</li>
  <li><strong>文化/宗教认同类运动额外人口红线</strong>：须满足该群体在本国达到 <strong>绝对人数 ≥ 200,000 人</strong> 或 <strong>占全国总人口 ≥ 20%</strong> 二者之一（<code>200000 / 0.2</code>）。</li>
  <li><strong>保护期、维持线与失败冷却</strong>：运动一旦创建，享有 <strong><code>12 个月</code> 保护期</strong>（期间绝不因低支持度解散）；过保护期后若实际支持度跌破 <strong><code>1.0%</code></strong>（<code>MIN_SUPPORT_TO_MAINTAIN</code>）才解散。若某次尝试创建失败，引擎记录 <strong><code>365 天</code></strong> 冷却不重试。</li>
</ul>

<h4>阶段二：运动如何发展壮大？（吸引力、三元支持度、扶持/镇压真相与激进四红线）</h4>
<ul>
  <li><strong>单 Pop 支持上限</strong>：每个 Pop 对某运动都会计算脚本 <code>pop_support_weight</code>（受职业阶层、识字率、文化/宗教与激进状态影响）。为了防止“冷门运动因无竞争吸走全员”，单 Pop 加入某运动的人数比例硬封顶于 <strong><code>attraction × 0.01</code></strong>（<code>MOVEMENT_POP_SUPPORT_ATTRACTION_CAP = 0.01</code>）。</li>
  <li><strong>总支持度三元公式</strong>：
    <div class="formula-box">总支持度 = 0.34 × 人口支持比 + 0.33 × 军事支持比(军营/海军占比) + 0.33 × 财富支持比</div>
    <em>实战含义</em>：同样 10% 人口支持，如果支持者全是穷自耕农，财富和军事支持极低，总支持度只有 3–4%；如果支持者是高薪资本家或大批现役军人，总支持度会被直接拉爆！
  </li>
  <li><strong>扶持 (Bolster) 与镇压 (Suppress) 的 1.15.3 真相</strong>：源码 <code>MOVEMENT_RADICALISM_FROM_SUPPRESSION = 0.0</code>、<code>BOLSTERING = 0.0</code>——<strong>镇压和扶持本身不直接加减运动的激进度/活跃度！</strong>它们是通过给该运动的 <code>pop_support_weight</code> 乘以 <code>±0.5</code> 修正，直接<strong>增减吸引来的支持者人数</strong>，从而改变运动总支持度与对 IG 的施压占比！</li>
  <li><strong>活跃度 / 激进度 (Activism / Radicalism) 演算与四道红线</strong>：运动激进度每周按 <strong><code>0.01 / 周</code></strong> 向目标值漂移。目标值主要由四项决定：现行法律立场（每条 <code>-0.05 × 立场</code>）、正在/刚立法的对比立场（<code>-0.25 × 立场</code>，开始立法或取消立法瞬间直接跳变目标差的 <code>±50%</code>！）、支持者中激进分子占比（<strong><code>+1.0</code></strong>）与效忠分子占比（<strong><code>-0.75</code></strong>）。
    <table class="data-table">
      <thead><tr><th>激进/活跃度阈值</th><th>状态阶段</th><th>1.15.3 精确触发效果</th></tr></thead>
      <tbody>
        <tr><td><strong><code>≥ 25%</code></strong></td><td>煽动 (Agitating)</td><td>开始直接计入立法通过率或停滞率（×1.0 权重），且立法期间不会掉破 25%</td></tr>
        <tr><td><strong><code>≥ 50%</code></strong></td><td>抗议 (Protesting)</td><td>每月自动把 <strong><code>0.5%–2.5%</code></strong> 支持者转化为激进分子，并开始叠加州顽固度（Obstinance，上限 20%）</td></tr>
        <tr><td><strong><code>≥ 75%</code></strong></td><td>好战 (Militant)</td><td>正式开启<strong>革命 / 分离内战组织进度条</strong>，开始拉拢不满 IG 与军队准备起义！</td></tr>
        <tr><td><strong><code>= 100%</code></strong></td><td>起义爆发 (Insurrection)</td><td>当组织度同步推满时，正式引爆全国革命或分离独立战争！</td></tr>
      </tbody>
    </table>
  </li>
</ul>

<h4>阶段三：运动如何影响各个阶层、利益集团 (IG) 与人物？</h4>
<ol>
  <li><strong>吸纳与重塑 IG 领袖（5% / 10% / 3 席 / 1.25× 粘性）</strong>：当某运动在某个 IG 内部获得了 <strong><code>≥ 5%</code></strong> 影响力支持，该 IG 即显示为运动的支持 IG；一旦达到 <strong><code>≥ 10%</code></strong>，该运动即晋升为该 IG 的<strong>施压运动 (Influencing Movement)</strong>（每个 IG 最多同时受 <code>3</code> 个运动施压，在位施压运动享有 <strong><code>1.25×</code></strong> 粘性优势）。施压运动按 <strong><code>MOVEMENT_PRESSURE_IDEOLOGY_FACTOR = +1,000</code></strong> 直接改写该 IG 下一任领袖的意识形态（见第六章）！</li>
  <li><strong>煽动者跨阶层放大器</strong>：加入该运动的煽动者（Agitator）为所有 Pop 增加 <code>15 + 0.15 × 人气</code> 的基础吸引力，但该增益受 <code>75%</code> 识字率权重与 <code>75%</code> 同 IG 成员占比权重缩放（且煽动者对已效忠运动有 <code>2.0×</code> 粘性不轻易跳槽）。</li>
  <li><strong>反向塑形阶层效忠/激进</strong>：运动处于 50%+ 抗议期会持续把温和阶层洗成激进分子；相反，一旦通过了运动赞成的法律，其支持者中有 <strong><code>25%</code></strong> 会立刻转化为效忠分子（<code>MOVEMENT_LOYALISTS_ON_APPROVED_ENACTMENT = 0.25</code>）！</li>
  <li><strong>拉 IG 下水叛乱的意识形态容忍度</strong>：运动准备起义时，IG 是否整团倒向叛军取决于满意度与理念差——中立 IG 仅在意识形态差 <code>≤ 1</code> 时倒戈，不满 IG 放宽至 <code>≤ 1.5</code>，<strong>愤怒 IG 放宽至 <code>≤ 2</code></strong>（IG 领袖个人理念权重占 <code>×2.0</code>）！</li>
</ol>

<h4>阶段四：运动如何演变为革命 / 分离叛乱？（双条检定、分州分兵与战后 20 年清算）</h4>
<ul>
  <li><strong>组织度检定（每 8 周一次，单次上限 25%）</strong>：运动激进 <code>≥ 75%</code> 后，每 <strong><code>8 周</code></strong>（受修正最慢 52 周）检定一次内战进度，每次推进 <code>0.2 × 激进度</code>（单次硬封顶 <strong><code>+25%</code></strong>，即最快 4 轮 = 32 周引爆）；若激进跌破 75% 或支持不足，则按 <code>-10% / 轮</code> 衰减。</li>
  <li><strong>起义州数量与选州公式（锁定全国 10%–75%）</strong>：
    <div class="formula-box">
      起义州目标占比 = clamp( 1.0 × 起义IG总影响力 + 0.5 × 运动人口支持 + 0.25 × 军事支持 + 0.25 × 财富支持, 10%, 75% )
    </div>
    选州时优先连成一片（与相邻起义州每接壤 +100% 权重，避免飞地孤岛），且极力贴合目标叛军兵力（军队偏差权重 <code>10.0</code>、海军 <code>5.0</code>）。海外未整合殖民地则独立检定叛乱概率 <code>2.0×财富支持 + 1.0×当地IG影响力</code>（低于 <code>25%</code> 必效忠）。</li>
  <li><strong>陆海军叛变比例</strong>：目标叛变陆/海军占比 = <strong><code>0.75 × 运动军事支持 + 0.25 × 起义IG影响力</code></strong>（军事支持才是保住军队的核心！）；起义州还会按人口/IG支持获得额外免费征兵率加成（上限 +10% 征兵修正）并自带武器/弹药/火炮初始军备库（50%/50%/40%）。</li>
  <li><strong>战后清算与冷却红线</strong>：若叛乱因找不到起义州或军队而流产，进入 <code>3 个月</code> 冷却；正式爆发并在内战结束后，全国享有 <strong><code>9 个月</code> 内战冷却</strong>（<code>CIVIL_WAR_COOLDOWN_MONTHS = 9</code>），落败方 IG 与运动吃长达 <strong><code>20 年</code></strong> 的虚弱惩罚，且全国所有人群因“内战疲惫”立刻清除 <strong><code>50%</code></strong> 激进分子（战败 IG 额外再清 25%，胜方效忠 IG 额外清 50%）！</li>
</ul>
"""
            },
            {
                "id": "law-enactment",
                "title": "5.3 立法三阶段检定、四类结果精确区分与条约立法承诺",
                "en": "Law Enactment 3 Phases, 4 Outcomes, Stall Multipliers & Treaty Commitments",
                "html": """
<p>任何法律通过需连续完成 <code>LAW_ENACTMENT_MAX_PHASES = 3</code> 个阶段（引入→审议→表决），每阶段基础周期 <code>100 天</code>（速度系数下限 0.1）。每次检定会掷出以下 <strong>4 种截然不同的结果</strong>（切勿把「推进」和「成功」混为一谈！）：</p>
<ul>
  <li><strong>① 成功 (Success)</strong>：<strong>直接推进到下一立法阶段</strong>（阶段 1→2→3→正式生效！）。概率 = 在朝支持 IG 总影响力 + 支持该法且激进 ≥25% 的政治运动支持度（×1.0） + <strong>外交条约立法承诺加成</strong>（<code>+5% × 对方列强位阶差</code>）。</li>
  <li><strong>② 推进 (Advance)</strong>：<strong>不切换阶段！</strong>而是在当前阶段内触发事件为下一轮叠加额外的成功概率加成（基础概率约为 <code>2 × 通过率</code>）。</li>
  <li><strong>③ 辩论 (Debate)</strong>：触发中立折中事件，可选择牺牲部分短期利益换取下轮成功率，或维持现状。</li>
  <li><strong>④ 停滞 (Stall)</strong>：触发阻力事件——<strong>停滞并不必然立刻扣 1 次挫败 (Setback)</strong>，部分事件允许花代价避免挫败；只有累计满 <strong>3 次挫败</strong> 才会导致立法流产！停滞率 = 反对该法的全朝野 IG 影响力 × 态度倍率（<strong>中立 ×0.5、不满 ×1.0、愤怒 ×1.5</strong>） + 反对激进运动支持度。</li>
  <li><strong>失败冷却</strong>：立法流产或经过至少一次检定后手动取消，该法进入 <code>730 天（2 年）</code> 冷却期。</li>
</ul>
"""
            },
        ],
        "redlines": [
            ("20/18% · 5/4%", "IG 强权与边缘滞回", ">20% 晋升强权(特质翻倍，<18%跌落)；<4% 边缘化(>5%解除，政党豁免 3%/2%)。"),
            ("25 / 50 / 75 / 100%", "政治运动激进四红线", "25% 影响立法，50% 月产激进+州顽固，75% 每8周蓄内战条(单次≤25%)，100% 爆发。"),
            ("10% / +1,000", "施压 IG 改写人物词条", "运动获 IG 内 ≥10% 支持即成施压运动(上限3席，1.25×粘性)，最高 +1000 权重。"),
            ("0.5× / 1.0× / 1.5×", "反对派停滞三倍差", "把反对 IG 哄到中立而非愤怒，立砍三分之二停滞率；流产冷却 730 天。"),
        ],
        "discussion": {
            "title": "政治运动、控政与防内战实战技巧",
            "html": """
<ul>
  <li><strong>Q：为什么我镇压了一个 60% 激进的政治运动，它的激进度却一点也没涨、支持度反而慢慢掉下去了？</strong><br>A：1.15.3 中镇压/扶持的直接激进修正均为 <code>0.0</code>！镇压是通过压低 Pop 吸引力把人从该运动里赶出去；只要运动里没有大批现成激进分子，趁早镇压确实能把它活活压回 1% 以下解散（过了 12 个月保护期后）。</li>
  <li><strong>Q：如何利用外交条约「立法承诺」白嫖高难度变法成功率？</strong><br>A：让比自己高几个位阶的列强在条约里要求你通过某项你本来就想改的法律（如自由放任/自由贸易），每高 1 级位阶直接白送 <code>+5%</code> 初始通过率，还能顺手从列强手里换钱或保护！</li>
</ul>
"""
        },
        "quick_links": [
            ("41 政治运动与对应人物意识形态全表", "ledgers.html#political_movements"),
            ("148 条法律与机构修正全表", "ledgers.html#laws"),
            ("人物意识形态生成概率详解", "ch06-character-ideology.html"),
        ],
    },
]
