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
                "title": "1.1 人口切分：劳动力 (Workforce) 与受抚养人口 (Dependents)",
                "en": "Workforce vs Dependents Ratio & Consumer Units",
                "html": """
<p>在《维多利亚 3》(1.15.3) 中，任意一个独立人群（Pop，由 <strong>州 × 建筑 × 职业 × 文化 × 宗教</strong> 唯一确定）均被切分为两部分：<strong>劳动力 (Workforce, W)</strong> 与 <strong>受抚养人口 (Dependents, D)</strong>，总人数 <code>P = W + D</code>。</p>
<ul>
  <li><strong>基准劳动力比例</strong>：<code>WORKING_ADULT_RATIO_BASE = 0.25</code>（默认 25% 劳动力 + 75% 受抚养人口）。例外：<strong>贵族 (Aristocrats)</strong> 为 <code>0.20</code>（20%），<strong>奴隶 (Slaves)</strong> 为 <code>0.50</code>（50%）。</li>
  <li><strong>妇女权利法精确档位（<code>state_working_adult_ratio_add</code>）</strong>：
    <ul>
      <li><strong>法定监护 (Legal Guardianship)</strong>：<code>+0%</code>（目标 25%）</li>
      <li><strong>妇女财产权 (Propertied Women)</strong>：<code>+5%</code>（目标 <strong>30%</strong>）</li>
      <li><strong>妇女工作权 (Women in the Workplace)</strong>：<code>+10%</code>（目标 <strong>35%</strong>）</li>
      <li><strong>妇女选举权 (Women's Suffrage)</strong>：<code>+15%</code>（目标 <strong>40%</strong>）</li>
    </ul>
    此外，战争伤残（战场重伤员转化为受抚养人口）也会阶段性压低比例；当实际比例偏离目标时，引擎按最高 <code>WORKING_ADULT_RATIO_SKEW_MAXIMUM = 2.0</code> 的纠偏系数逐步回归。
  </li>
  <li><strong>核心消费单位（Consumer Units）</strong>：计算商品需求与支出时，受抚养人口只按 <code>DEPENDENT_CONSUMPTION_RATIO = 0.5</code>（一半）计入消费量！因此一个 Pop 的有效消费基数是：
    <div class="formula-box">有效消费单位 = ( W + 0.5 × D ) / POP_SIZE_PACKAGE（其中 POP_SIZE_PACKAGE = 10,000）</div>
    <p>这意味着：<strong>同样 40,000 总人口</strong>，在默认 25% 劳动力下为 <code>10,000 劳 + 30,000 受抚养 = 25,000 消费单位（2.5 份标准包）</code>；开启妇女选举权（40% 劳动力）后变为 <code>16,000 劳 + 24,000 受抚养 = 28,000 消费单位（2.8 份标准包）</code>——领工资人数暴涨 <strong>+60%</strong>，而消费包份数仅增加 <strong>+12%</strong>，这是<strong>妇女权利法拉高人均生活水平与总 GDP 的底层数学原理</strong>。</p>
  </li>
</ul>
"""
            },
            {
                "id": "pop-income-ledger",
                "title": "1.2 Pop 收入账本逐项计算公式（含受抚养人口收入与童工法）",
                "en": "Line-by-Line Pop Income Ledger Formulas & Child Labor Law",
                "html": """
<p>打开游戏内任意 Pop 面板的「经济/收支账本」，其<strong>每周总收入（Weekly Pop Income）</strong>由以下五大项相加构成。<em>注意：游戏代码内许多参数以「年」定义，而账本以「周」结算，换算分母固定为 <strong>52 周/年</strong>。</em></p>
<table class="data-table">
  <thead>
    <tr><th>账本收入项</th><th>精确计算公式（每周 £）</th><th>关键源码常数与说明</th></tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>① 工资收入 (Wages)</strong></td>
      <td><code>W / 10,000 × 建筑基础工资率 × 职业wage_weight × 文化工资系数</code></td>
      <td><code>POP_SIZE_PACKAGE = 10,000</code>。劳工 <code>1.0</code>，技工/职员/军人 <code>1.5</code>，农民 <code>2.0</code>，教士/工程师/店主 <code>3.0</code>，学者/官僚 <code>4.0</code>，军官 <code>5.0</code>，自耕农 <code>0.2</code>。<strong>贵族与资本家 <code>paid_private_wage = no</code>（在私营建筑不领工资，仅靠分红！）</strong>，奴隶 <code>0</code>。</td>
    </tr>
    <tr>
      <td><strong>② 受抚养人口收入 (Dependent Income)</strong></td>
      <td><code>(D × dependent_wage / 52) × (1 + 受抚养人口收入修正)</code></td>
      <td><strong>最常被误解的数值！</strong><code>dependent_wage</code> 定义在 <code>common/pop_types/*.txt</code>，单位是<strong>每人每年（£/year）</strong>，并非工资百分比！<br>• 绝大多数中下层职业（劳工/技工/职员/农民/工程师/学者/官僚/教士/店主/军人/军官）：<code>dependent_wage = 0.5</code>（每 10,000 受抚养人每周赚 <code>£96.15</code>）<br>• 自耕农 (Peasants)：<code>dependent_wage = 0.25</code>（每万人每周 <code>£48.08</code>）<br>• 贵族 / 资本家 / 奴隶：<code>dependent_wage = 0.0</code><br>• <strong>免税特征</strong>：受抚养人口收入<strong>不计入所得税基</strong>（免征所得税/分红税）。</td>
    </tr>
    <tr>
      <td><strong>③ 分红收入 (Dividends)</strong></td>
      <td><code>建筑周净利润（扣完现金储备存入与再投资池抽成后） × (该Pop持有股数 / 总股数)</code></td>
      <td>私营工厂/农场的利润先存入现金储备，剩余净利汇入所有者建筑（庄园/金融区/公司总部）或自营员工；<strong>再投资池抽成先于分红发放到手</strong>（详解见 <a href="ch04-buildings-finance.html#profit-flow">第四章 4.1</a>）。</td>
    </tr>
    <tr>
      <td><strong>④ 福利金 (Welfare Payments)</strong></td>
      <td><code>W / 10,000 × 国家基准工资(Normal Wage) × 福利倍率 × 机构等级 × 触发条件</code></td>
      <td><strong>济贫法</strong>补贴失业与低于基准线的底层；<strong>养老金</strong>直接把受抚养人口收入与国家基准工资挂钩，工业化后基准工资暴涨会让养老金成为财政黑洞，但也把底层 SoL 托到极高。</td>
    </tr>
    <tr>
      <td><strong>⑤ 自给产出 (Subsistence Output)</strong></td>
      <td><code>自给农建筑 building_subsistence_output_add（非农奴 4 / 劳役 3）折算内部自给抵扣</code></td>
      <td>仅限 <code>subsistence_income = yes</code> 的<strong>自耕农 (Peasants)</strong>，详解见下节 1.3 专题对比。</td>
    </tr>
  </tbody>
</table>

<div class="callout tip">
  <strong>实算示例（童工法三档精确影响，纠正老攻略「-30%」误传）：</strong><br>
  在 1.15.3 源码中，童工法三档给 <code>state_dependent_wage_mult</code> 的真实数值是：<strong>童工 (Child Labor Allowed) = <code>+30%</code></strong>、<strong>限制童工 (Restricted Child Labor) = <code>+15%</code></strong>、<strong>强制初等教育 (Compulsory Primary School) = <code>0%</code></strong>（即取消加成回归基准，而非 <code>-30%</code>！）。<br>
  假设某工厂有 <code>1,000</code> 名劳工（默认 25% 劳动力 → <code>3,000</code> 名受抚养人），基础工资率 <code>£500 / 万人·周</code>（工资收入 <code>£50.00 / 周</code>）：<br>
  • <strong>童工 (+30%)</strong>：受抚养收入 = <code>3,000 × 0.5 / 52 × 1.30 = £37.50 / 周</code>（占家庭总收入 £87.50 的 <strong>42.9%</strong>）<br>
  • <strong>限制童工 (+15%)</strong>：受抚养收入 = <code>£33.17 / 周</code>（占总收入 £83.17 的 <strong>39.9%</strong>）<br>
  • <strong>强制初等教育 (0%)</strong>：受抚养收入 = <code>£28.85 / 周</code>（是 £50 工资的 57.7%，占 £78.85 总收入的 <strong>36.6%</strong>）<br>
  从「童工」直接切「强制初等教育」，该劳工家庭周现金流瞬间蒸发 <code>£8.65 (-9.9%)</code>，且全额免税收入无法靠减所得税对冲——因此早期低薪阶段贸然废童工，底层 SoL 极易立刻跌 1 级！
</div>
"""
            },
            {
                "id": "subsistence-vs-wage",
                "title": "1.3 专题对比：自耕农家庭 (Peasants) vs 普通雇工家庭 (Laborers) 完整账本",
                "en": "Subsistence Peasants vs Wage Laborers Household Ledger Comparison",
                "html": """
<p>玩家最常困惑的问题之一是：<strong>“自耕农看着工资极低、消费也少，他们一家人到底怎么算账？为什么早期工厂建好了自耕农还不一定比工人穷，但中后期又必须把自耕农全拆光？”</strong>下面直接对照 1.15.3 <code>common/pop_types/peasants.txt</code>、<code>12_subsistence.txt</code> 与 <code>00_defines.txt</code> 逐项摊平：</p>

<table class="data-table">
  <thead>
    <tr><th>账本与行为维度</th><th>自耕农家庭 (Peasants · 自给农场)</th><th>普通雇工家庭 (Laborers · 私营工厂)</th><th>战略与经济后果</th></tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>市场消费比例 (<code>consumption_mult</code>)</strong></td>
      <td><strong><code>0.05</code>（仅 5%！）</strong></td>
      <td><strong><code>1.00</code>（100% 全额）</strong></td>
      <td>自耕农 95% 的生活需求不走商品市场，直接由自给产出内部消化！100 万自耕农创造的市场有效需求只相当于 <strong>5 万名工人</strong>。</td>
    </tr>
    <tr>
      <td><strong>工资权重 (<code>wage_weight</code>)</strong></td>
      <td><code>0.2</code>（且新建初始薪倍率 <code>×0.5</code>）</td>
      <td><code>1.0</code>（技工 1.5 / 工程师 3.0）</td>
      <td>自给农场产出的少量余粮/布/木/家庭作坊品在市场变现后，按极低权重发少量现金工资。</td>
    </tr>
    <tr>
      <td><strong>自给产出 (<code>subsistence_output</code>)</strong></td>
      <td><strong>非农奴/宅地/自耕农产权 = <code>4</code></strong>；劳役庄园 = <code>3</code>；农奴制更低（无免农奴 +4，且多产余粮归地主）</td>
      <td><code>0</code>（完全依赖现金工资与市场购买）</td>
      <td>每 <code>1.0</code> 单位自给产出在折算全国基准工资时计 <code>£150</code>（<code>SUBSISTENCE_OUTPUT_AVERAGE_WAGE_RATE_FACTOR = 150</code>），直接撑起自耕农 <strong>SoL 6–9</strong> 的温饱底座，不受粮价暴涨致命冲击！</td>
    </tr>
    <tr>
      <td><strong>受抚养年薪 (<code>dependent_wage</code>)</strong></td>
      <td><code>£0.25 / 人·年</code>（3,000 受抚养人 ≈ <code>£14.42/周</code>）</td>
      <td><code>£0.50 / 人·年</code>（3,000 受抚养人 ≈ <code>£28.85/周</code>）</td>
      <td>受抚养零工收入仅为普通工人的<strong>一半</strong>，但在 5% 市场消费倍率下，这点现金已足够覆盖绝大部分市场买单！</td>
    </tr>
    <tr>
      <td><strong>征税税基</strong></td>
      <td>仅缴<strong>土地税 (<code>pays_land_tax = yes</code>)</strong> + 极少量消费税（不缴人头税）</td>
      <td>缴<strong>人头税 + 所得税 + 全额消费税</strong></td>
      <td>自耕农在人头税/比例税/累进税下几乎是“税务隐身人”，每把 1 万自耕农转成工人，国库税基呈数倍扩张。</td>
    </tr>
    <tr>
      <td><strong>识字率预期 SoL 系数</strong></td>
      <td><code>EXPECTED_SOL_FROM_LITERACY_SUBSISTENCE_MULT = 0.25</code></td>
      <td><code>1.00</code>（全额抬高预期 SoL）</td>
      <td>自耕农即便识字率上升，预期 SoL 增幅也只有普通工人的 1/4，更“安贫乐道”，不易因教育普及激进化。</td>
    </tr>
    <tr>
      <td><strong>对上层投资池的拖累</strong></td>
      <td>庄园持股每包含自给农，再投资率乘以 <code>1 - 0.5 × 自给农占比</code></td>
      <td>全额按阶层再投资率进入投资池</td>
      <td><strong>拆光自给农的核心原因</strong>：只要全国还压着大量自给农，庄园贵族的再投资效率最高直接被腰斩 <code>-50%</code>，且国内缺乏工业品消费市场！</td>
    </tr>
    <tr>
      <td><strong>雇佣与政治参与</strong></td>
      <td><code>can_always_hire = yes</code>、豁免 10% 比例锁；政治参与 <code>10% + 50%×识字</code></td>
      <td>受 10% 比例锁与 +10% 挖人门槛约束</td>
      <td>自给农是完美的“工业蓄水池”，只要工厂利润率 ≥15% 且薪酬不低于自给农等效收入，就能无阻力抽人进厂。</td>
    </tr>
  </tbody>
</table>

<div class="callout warn">
  <strong>同规模实算对比（1,000 劳动力 + 3,000 受抚养 = 4,000 人，消费单位 = 0.25 份标准包，按 Wealth 8 基准包 £280、物价 0% 算）：</strong><br>
  • <strong>普通工厂劳工</strong>：必须买 100% 市场消费包 = <code>0.25 × £280 = £70.00/周</code>；如果刚开厂工资率只有 £400（工资 £40）+ 受抚养 £28.85 = <code>£68.85</code>，交完 15% 所得税 (£6) 只剩 <code>£62.85</code> → <strong>直接跌破 Wealth 8！</strong><br>
  • <strong>自耕农（非农奴制）</strong>：市场只需买 <strong>5%</strong> 消费包 = <code>0.25 × £280 × 0.05 = £3.50/周</code>！光是受抚养人口年薪就有 <code>£14.42/周</code>（加上微薄工资约 £4–£8 与自给产出抵扣 95% 实物），只要土地税不离谱，自耕农就能稳坐 <strong>SoL 7–8</strong>。<br>
  👉 立刻前往 <a href="pop-economy.html">Pop &amp; 自耕农账本实算器</a> 点击「预设：自耕农(非农奴)」与「预设：标准劳工」亲自拉动滑块对比！
</div>
"""
            },
            {
                "id": "pop-needs-prestige",
                "title": "1.4 人口需求包组成、商品替代权重、痴迷/禁忌与名贵商品、五类税收",
                "en": "Buy Packages, Goods Substitution, Obsessions, Taboos, Prestige Goods & Taxes",
                "html": """
<p>Pop 的<strong>每周总支出（Weekly Pop Expenses）</strong> = <strong>商品消费支出</strong> + <strong>直接税（五类税基）</strong> + <strong>消费税（内嵌于对应商品价）</strong>。</p>

<h4>1) 消费包（Buy Packages 1–99）的组成逻辑</h4>
<p>在 <code>common/buy_packages/00_buy_packages.txt</code> 中，财富等级 <code>wealth_1</code> 到 <code>wealth_99</code> 规定了每 <code>10,000</code> 个消费单位在<strong>基准价格</strong>下各需求类别要花多少英镑——例如 <strong><code>wealth_10</code> 合计基准额 <code>£355</code></strong>（政治力量 <code>1.5</code>），<code>wealth_11</code> 为 <code>£392</code>，<strong><code>wealth_20</code> 合计基准额 <code>£921</code></strong>（政治力量 <code>18</code>）。随着财富升高，基础食品占比不断下降，而高档衣物、高档家具、服务、通信、自由流动（交通/汽车）与艺术品权重爆发增长。完整 1–99 级矩阵可在 <a href="pop-economy.html">人口消费包实算器</a> 逐级检索并一键带入计算。</p>
<ul>
  <li><strong>关键误区纠正（定额买件数，而非定额花钱）</strong>：需求包里的英镑数是<strong>按基准价折算出来的购买件数</strong>！若某商品基准价 £20、需求包分配了 £100，则人群固定要买 <code>100 / 20 = 5 件</code>；若当前本地价涨到 £35（+75%），真实支出就暴涨到 <code>£175</code>，直接压垮结余、触发降财富；反之商品压到 -50% 廉价倾销，同等工资能支撑高出 2–3 级的 SoL！</li>
</ul>

<h4>2) 需求包内部「商品替代」的精确机制（<code>00_pop_needs.txt</code>）</h4>
<p>一个需求类别（如「基础食品 <code>popneed_basic_food</code>」「饮品 <code>popneed_luxury_drinks</code>」「取暖 <code>popneed_heating</code>」）通常包含多种可替代商品。引擎按三步把该需求组的英镑预算分摊到具体商品上：</p>
<ol>
  <li><strong>市场有效供给加权</strong>：每种候选商品先计算 <code>竞争分 = 本市场卖单量 × 基准价 × weight × 修正乘数</code>（其中 <code>weight</code> 为该商品在需求组内的天然偏好权重，如电灯在取暖中权重远高于木材）。</li>
  <li><strong>截断于 <code>min_supply_share</code> 与 <code>max_supply_share</code></strong>：单个商品在该需求组内所占份额不能超过 <code>max_supply_share</code>（例如杂货在基础食品中有上限，肉/鱼有各自上限；而部分保底基础品上限为 100%）。若市场完全缺货，全部缺口由该需求组的 <code>default</code> 默认保底商品承接（即便市场 0 供给也会按 +75% 极值价硬买）。</li>
  <li><strong>文化痴迷、禁忌与名贵商品四大乘数（1.15.3 源码实锤）</strong>：
    <table class="data-table">
      <thead><tr><th>触发条件</th><th>对需求组总预算的影响</th><th>对组内替代权重的影响</th><th>额外机制与 1.15.3 常数</th></tr></thead>
      <tbody>
        <tr><td><strong>文化痴迷 (Obsession)</strong></td><td>对应需求组预算 <strong><code>+25%</code></strong>（<code>OBSESSION_POP_NEED_EXPENSE_MULT = 0.25</code>，从其他需求组匀出）</td><td>该商品权重 <strong><code>×1.5</code></strong>，且保底份额下限拉至 <code>50%</code></td><td>基础年生成率 <code>0.5%</code> × 供给倍率（上限 3.0×）；若供给含名贵商品，生成率再乘最高 <strong><code>×5.0</code></strong>（<code>1 + 4.0</code>）！</td></tr>
        <tr><td><strong>文化禁忌 (Taboo)</strong></td><td>对应需求组预算 <strong><code>-25%</code></strong>（<code>TABOO_POP_NEED_EXPENSE_MULT = -0.25</code>）</td><td>该商品权重 <strong><code>×0.5</code></strong>（<code>TABOO_DEMAND_MULT = 0.5</code>）</td><td>即使被禁忌，若无足够替代品仍会少量购买；极度压低该商品在本国需求。</td></tr>
        <tr><td><strong>名贵商品 (Prestige Good)</strong></td><td>不改变总预算</td><td>该名贵变体权重 <strong><code>×1.5 (+50%)</code></strong></td><td>凭 +50% 权重疯狂抢占普通同类与其他替代品份额！按消费包名贵占比线性提供最高 <strong><code>+0.2 SoL</code></strong>（<code>PRESTIGE_GOOD_SOL_BONUS_SCALING = 0.4</code>，即 50% 占比吃满）；工业端投入更给最高 <strong><code>+20% 吞吐</code></strong>（详见 <a href="econ-model.html">1.15.3 名贵商品评级页</a>）。</td></tr>
      </tbody>
    </table>
  </li>
</ol>

<h4>3) 五类税基与「未征收税款 (Unrealized Taxes)」误区</h4>
<table class="data-table">
  <thead>
    <tr><th>税种</th><th>扣税对象</th><th>计税基数</th><th>常见陷阱</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>土地税 (Land Tax)</strong></td><td>仅限 <code>pays_land_tax = yes</code>（自耕农、农民）</td><td>按劳动力人头定额征收</td><td>去农化后税基迅速枯竭，需及时切人头/比例税</td></tr>
    <tr><td><strong>人头税 (Poll Tax)</strong></td><td>所有非自耕农、非奴隶的劳动力</td><td>按劳动力人头定额征收</td><td>极度累退：低薪劳工与资本家交一样多，严重压低底层 SoL</td></tr>
    <tr><td><strong>所得税 (Income Tax)</strong></td><td>所有领工资的劳动力</td><td>仅对<strong>工资收入</strong>按税率征收</td><td><strong>不对分红征税，不对受抚养人口收入征税！</strong></td></tr>
    <tr><td><strong>分红税 (Dividend Tax)</strong></td><td>领取建筑分红的持股人群</td><td>对<strong>到手分红</strong>按税率征收</td><td>先扣投资池再投资，再对个人分红征税；不直接打击再投资本身</td></tr>
    <tr><td><strong>消费税 (Consumption Tax)</strong></td><td>购买被征税商品的所有人群</td><td>商品实际成交额 × 消费税率</td><td>直接加在 Pop 商品支出账本上；消耗 100（部分商品可覆写）权威力</td></tr>
  </tbody>
</table>
<p><strong>概念区分：未征收税款 (Unrealized Taxes) vs 税收浪费 (Tax Waste)</strong>：游戏里由两部分共同造成国库漏税——① <strong>州征税能力不足</strong>（每 <code>1 点征税能力</code> 覆盖 <code>INDIVIDUALS_TAXED_PER_TAX_CAPACITY = 10,000</code> 人口）与 ② <strong>动乱导致的税收浪费 (Tax Waste)</strong>。两者合称未征收税款。<strong>最关键的底层事实是：无论哪种漏税，Pop 账本上依然被全额扣税（百姓一分钱也没省下来！）</strong>，漏掉的税款直接从世界蒸发！</p>
"""
            },
            {
                "id": "wealth-sol-growth",
                "title": "1.5 财富升降红线 (102%/98%)、粮食安全饥荒与人口增长曲线",
                "en": "Wealth Progression, Food Security, Famine & Demographic Curve",
                "html": """
<p>每周结算完 <code>周总收入</code> 与 <code>周总支出</code> 后，引擎依据 <code>00_defines.txt</code> 决定 Pop 财富（Wealth）是否变动：</p>
<ul>
  <li><strong>升财富条件</strong>：当 <code>周总收入 ≥ 1.02 × 下一级（Wealth + 1）消费包总支出（含税）</code>（<code>WEALTH_PROGRESS_WANTED_BUFFER = 1.02</code>）时，财富进度以基础速度 <code>WEALTH_PROGRESS_INCREASE = 0.2</code>（随盈余加速）增长，满 100% 后财富等级 +1。</li>
  <li><strong>降财富条件</strong>：当 <code>周总收入 &lt; 0.98 × 当前级（Wealth）消费包总支出（含税）</code>（<code>WEALTH_PROGRESS_ACCEPTABLE_DEFICIT = 0.98</code>）时，财富进度以 <code>WEALTH_PROGRESS_DECREASE = 0.1</code> 乘以 <code>5×</code> 赤字倍率下降，归零后财富等级 -1。两者之间即为「维持当前财富」缓冲带（注意：当收入已覆盖当前级 ≥98% 但尚未达到下一级 102% 时，财富稳定不变）。</li>
  <li><strong>最终生活水平 (SoL)</strong>：<code>SoL = 财富等级 + 修正（医疗机构、名贵商品消费加成最高 +0.2、污染惩罚、饥荒惩罚）</code>。</li>
  <li><strong>粮食安全 (Food Security) 与州饥荒红线（1.8–1.15.3）</strong>：
    <ul>
      <li>每个 Pop 依据自身买食品的负担能力获得 <code>0–1</code> 的粮食安全分：低于 <strong><code>0.6</code></strong> 触发警告，低于 <strong><code>0.4</code></strong> 进入<strong>轻度饥饿（Mild Starvation，提升政治参与度 +25%）</strong>，低于 <strong><code>0.2</code></strong> 进入<strong>重度饥饿（Severe Starvation，死亡率暴涨、政治参与度 +75%）</strong>。</li>
      <li>当单个州内<strong>轻度+重度饥饿人口占比 ≥ 35%</strong> 或 <strong>重度饥饿人口占比 ≥ 15%</strong> 时，该州正式爆发<strong>州级饥荒（Famine）</strong>并触发饥荒日志与巨量激进！</li>
    </ul>
  </li>
  <li><strong>1.15.3 人口自然增长分段曲线（月率）</strong>：
    <ul>
      <li><code>SoL &lt; 5</code>（<code>SOL_STARVING_THRESHOLD = 5</code>）：死亡率高于出生率（SoL=0 时月死亡 <code>0.55%</code> &gt; 月出生 <code>0.45%</code>），人口萎缩。</li>
      <li><code>SoL = 5 → 10</code>：死亡率骤降而出生率停留在 <code>0.45%/月</code> 平台期，人口增速飙升。</li>
      <li><code>SoL = 15</code>（<code>POP_GROWTH_MAX_SOL = 15</code>）：净人口增速达<strong>理论峰值</strong>（此时死亡率降至出生率的 <code>35%</code>）。</li>
      <li><code>SoL = 15 → 25</code>：出生率随富裕线性下滑至 <code>0.06%/月</code>，死亡率降至 <code>0.045%/月</code>；超过 25 进入低生育低死亡稳态。</li>
    </ul>
  </li>
</ul>
"""
            },
        ],
        "redlines": [
            ("10,000 / 0.5×", "消费单位换算基准", "消费单位 = (W + 0.5D)/10,000；受抚养人消费仅为劳动力一半，且免缴所得税。"),
            ("+30%/+15%/0%", "童工法三档精确值", "童工+30%、限制+15%、强制初等教育 0%（非-30%）；早期废童工立砍家庭现金流 10%。"),
            ("5% vs 100%", "自耕农市场消费倍率", "自耕农仅按 5% 买市场商品，靠自给产出稳住温饱，但拖垮庄园再投资 -50% 与税基。"),
            ("×1.5 / +0.2 / ×5", "名贵商品消费红利", "需求包权重×1.5抢份额、痴迷生成最高×5、SoL最高+0.2；工业端更给最高+20%吞吐。"),
        ],
        "discussion": {
            "title": "社区高频误区与实战排障",
            "html": """
<ul>
  <li><strong>Q：为什么我取消了童工、开了强制初等教育，劳工反而变穷、激进分子激增？</strong><br>A：受抚养人口收入按 <code>D × dependent_wage / 52</code> 独立发给家庭免税现金。童工给 +30% 修正，切强制初等教育归 0% 后，低薪劳工家庭周总收入立刻掉近 10%。在工厂利润把基础工资顶上去之前，先降基本生活品价、谨慎过早切强制初等教育。</li>
  <li><strong>Q：州征税能力不足（未征收税款）会让当地 Pop 更富裕吗？</strong><br>A：<strong>不会！</strong>无论缺征税能力还是动乱税收浪费，Pop 账本依然全额扣税，少收的钱直接蒸发。只有调低全国税级或取消消费税才能把钱留给百姓。</li>
  <li><strong>Q：自耕农为什么早期比刚建好的低薪工厂稳，却一定要尽快消灭？</strong><br>A：自耕农市场消费倍率仅 <code>5%</code> 且有非农奴 <code>+4</code> 自给产出，极抗粮价波动；但他们几乎不交税、几乎不买工业品，还会让持有他们的庄园再投资率最多被砍 <code>-50%</code>。一旦工业化启动，每拆掉 1 万自耕农都会释放巨额消费需求、税收与再投资池。</li>
</ul>
"""
        },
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
  <li><strong>职业比例锁（Employment Proportionality = 10% / 30%）</strong>：<code>EMPLOYMENT_PROPORTIONALITY_LIMIT = 0.1</code>！若工程师雇佣率是 <code>20%</code>，而劳工已达 <code>30%</code>，二者之差达到 10%，<strong>工厂立刻停招劳工直到工程师补齐</strong>；若比例差扩大到 <code>30%</code>，多出的职业甚至会被强制解雇！只有自耕农豁免。</li>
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
        "en": "Market Pricing, MAPI, World Market Hubs, Strait Tolls & Piracy",
        "subtitle": "完整覆盖 1.9–1.15.3 世界市场与贸易中心体系：±75% 定价公式、MAPI × 市场接入度精确算例、严格 <0.5 短缺与爬坡恢复速度、法律上限比例关税、贸易优势、名贵商品 +20% 吞吐、以及 1.15 海峡通行费与海盗拦截。",
        "engine": "本地买卖单 & 市场买卖单 → 有效权重 (MAPI × 市场接入度) 生成本地价(±75%) → 贸易中心按相对优势接入世界市场自动进出口 → 受海峡通行费、封锁与海盗损耗影响。",
        "upstream": [
            ("建筑生产与消费包", "ch01-pop-ledger.html", "生产方式产生工业买卖单，人口消费包产生终端买单"),
            ("外交条约(贸易特权/免税)", "ch07-treaties.html", "贸易特权 +100 优势、条约港 +200 优势、禁运 -100 优势"),
        ],
        "downstream": [
            ("人口生活水平", "ch01-pop-ledger.html", "本地物价直接缩放 Pop 支出账本"),
            ("工业利润与 GDP", "ch04-buildings-finance.html", "投入品短缺最高 -50%~-75% 产出，名贵投入品最高 +20% 吞吐"),
        ],
        "sections": [
            {
                "id": "price-shortage",
                "title": "3.1 商品定价公式 (±75%)、MAPI × 接入度算例与短缺惩罚",
                "en": "Price Formula, Effective MAPI & Input Shortage Penalties",
                "html": """
<p>《维多利亚 3》中所有商品围绕基准价（<code>cost</code>，见 <a href="ledgers.html#goods">54 种商品全表</a>）在 <code>[-75%, +75%]</code> 区间波动（<code>PRICE_RANGE = 0.75</code>，满幅比 <code>2</code>）：</p>
<div class="formula-box">
  市场价 = 基准价 × (1 + 0.75 × (买单 - 卖单) / min(买单, 卖单))，截断于 [0.25×基准价, 1.75×基准价]
</div>
<ul>
  <li><strong>有效 MAPI 权重公式（含市场接入度！）</strong>：州内最终本地价并非只乘 MAPI，而是乘以<strong>有效权重 = <code>MAPI × 州市场接入度 (Market Access)</code></strong>：
    <div class="formula-box">
      州最终成交价 = 本地纯价 + (市场价 - 本地纯价) × (MAPI × 市场接入度)
    </div>
    <p><strong>数字算例</strong>：假设某州本地铁价 <code>£25</code>，全国市场铁价 <code>£55</code>，该州 MAPI = <code>80%</code>、但因缺铁路导致市场接入度仅 <code>50%</code>。则有效权重 = <code>0.8 × 0.5 = 0.40</code>，最终成交价 = <code>£25 + (£55 - £25) × 0.40 = £37</code>！<em>缺基建会让富矿州本地价被压死在低位、而缺矿工厂州被拉死在高位，双重杀伤全国利润。</em></p>
  </li>
  <li><strong>垄断溢价（1.9+ / 1.15.3）</strong>：若某商品供给由公司/国家垄断控制，价格额外上浮最多 <code>MONOPOLY_PRICE_IMPACT = +20%</code>（按垄断供给占比线性缩放）。</li>
  <li><strong>短缺惩罚红线（严格 &lt; 0.5 与爬坡/恢复速率）</strong>：
    <ul>
      <li>当 <code>卖单 / 买单 = 0.5</code> 时，价格刚好顶到 <code>+75%</code>，但<strong>尚未触发短缺</strong>；必须<strong>严格 <code>&lt; 0.5</code></strong>（买单超过卖单 2 倍以上）才触发短缺惩罚！</li>
      <li>有少量供给时目标惩罚最高 <strong>-50% 产出</strong>（<code>GOODS_SHORTAGE_PENALTY_MAX = 0.5</code>），完全断供时直冲 <strong>-75% 产出</strong>。</li>
      <li><strong>爬坡与恢复速度</strong>：恶化时每日增加目标惩罚的 <strong><code>1%</code></strong>（军工建筑加速 <code>5×</code>）；补足供给后，每日恢复<strong>最大上限的 <code>1%</code></strong>（即满 -50% 惩罚需约 50 天完全消退）。</li>
    </ul>
  </li>
  <li><strong>名贵商品吞吐加成</strong>：建筑投入品中名贵商品按基准价占比越高，建筑获得最高 <code>PRESTIGE_GOODS_INPUT_THROUGHPUT_BONUS = +20%</code> 吞吐加成！</li>
</ul>
"""
            },
            {
                "id": "world-market-trade",
                "title": "3.2 世界市场枢纽、贸易中心、贸易优势与关税档位 (1.9–1.15.3)",
                "en": "World Market Hubs, Trade Centers, Advantage & Tariff Tiers",
                "html": """
<p>自 1.9 重做至 1.15.3，旧版手动拉贸易路线已彻底取消，改为<strong>贸易中心 (Trade Center) 自主对接世界市场 (World Market)</strong>：</p>
<ul>
  <li><strong>世界市场枢纽选址</strong>：每个市场区域最多允许 <code>4</code> 个世界市场枢纽（需海距 ≥700），枢纽评分 = <code>港口等级×10 + 州GDP/100,000 + 贸易容量×0.1 + 市场首都100</code>，并受冬季海冰系数削减（中度结冰 <code>×0.75</code>，重度结冰 <code>×0.5</code>）。旧枢纽有 <code>2.0×</code> 粘性。</li>
  <li><strong>贸易优势 (Trade Advantage)</strong>：决定本国贸易中心相对于世界均价的买卖溢价（<code>价格乘数 = 1 + (相对优势 - 1) × 0.25</code>）：
    <ul>
      <li>基础值 <code>100</code>；本国市场区域产量占比最高 <code>+200</code>（×市场接入度）</li>
      <li>公司特许权 <code>+50</code>；本国名贵商品占比最高 <code>+100</code>（仅出口）</li>
      <li>贸易特权/协定最高 <code>+100</code>；条约港最高 <code>+200</code>；名贵商船投入使总优势直接 <strong><code>×1.25</code></strong></li>
      <li>负面惩罚（取最重一项）：禁运 <code>-100</code>，交战 <code>-75</code></li>
    </ul>
  </li>
  <li><strong>关税与补贴档位（按「当前贸易法法定上限」的百分比计！）</strong>：低档 = 法定上限的 <code>25%</code>、高档 = 法定上限的 <code>50%</code>、最高档 = 法定上限的 <code>100%</code>（例如重商主义的法定上限是进口 50% / 出口 20%，因此其“高档关税”实际是 <strong>进口 25% / 出口 10%</strong>，而非一刀切 50%！）。切换后有 7 天反悔期与 3 个月冷却。对世界市场新商品设进口补贴会触发 <code>×20</code> 贸易中心抢购意愿。</li>
</ul>
"""
            },
            {
                "id": "straits-piracy",
                "title": "3.3 1.15.3 新增：海峡通行费、封锁不满与海盗劫掠",
                "en": "Strait Tolls, Strait Grievances & Piracy Mechanics (1.15.3)",
                "html": """
<p>1.15.3（Ivan-Chai）大幅强化了海运咽喉与海盗经济机制：</p>
<ul>
  <li><strong>海峡通行费档位</strong>：无费 <code>0%</code>、低费 <code>5%</code>、中费 <code>10%</code>、高费 <code>20%</code>；<strong>单国控制海峡两岸时税率直接翻倍 (<code>×2.0</code>，高费高达 40%!)</strong>，切换冷却 6 个月。通行费还会把贸易偏好除以 <code>1 + 费率% × 0.05</code>（收 20% 费时偏好 <strong>÷2</strong>，两岸收 40% 时偏好 <strong>÷3</strong>！）。</li>
  <li><strong>海峡不满（Strait Grievance）</strong>：某国经该海峡贸易额占年 GDP 达 <code>25%</code> 即视为 100% 依赖；依赖度 <code>≥ 5</code> 时，收税或关闭海峡每日扣关系（高费下限 -20，关闭海峡下限 -50），并触发 AI 的 <code>catalyst_strait_closed</code> 与<strong>海军威胁条约谈判</strong>！</li>
  <li><strong>海盗劫掠公式</strong>：单条枢纽航线最多被劫走 <code>MAX_PIRATED_GOODS_PER_HUB = 25%</code> 货量；每点舰船航速劫掠 <code>0.3%</code> 贸易量；海盗把赃物按 <code>50%</code> 折价变现入国库。当被劫货值达受害国年 GDP 的 <code>0.5%</code> 时触发重度海盗不满（每日持续降关系，<strong>下限压至 -50</strong>，而非瞬间一次扣 50）。</li>
</ul>
"""
            },
        ],
        "redlines": [
            ("严格 < 0.5×", "短缺触发与爬坡线", "卖/买 = 0.5 仅顶到 +75% 价；严格 <0.5 才触发最高 -50%/-75% 产出惩罚。"),
            ("MAPI × 接入", "本地价有效权重", "缺铁路时 MAPI 80% × 接入 50% 仅剩 40% 联动，严重撕裂产地与厂区价格。"),
            ("×2.0 两岸税", "1.15 海峡通行费", "控制海峡两岸高通行费达 40%，贸易偏好 ÷3，并持续拉低邻国关系。"),
            ("25% / 50%", "1.15 海盗上限与变现", "单航线最多被劫 25% 货量，赃物按 50% 折现入国库；重度不满压关系至 -50。"),
        ],
        "discussion": {
            "title": "1.15.3 市场贸易避坑指南",
            "html": """
<ul>
  <li><strong>Q：为什么老攻略说“手动建贸易路线倒卖”，但在 1.15.3 里找不到按钮了？</strong><br>A：自 1.9 起，所有对外贸易均由<strong>贸易中心 (Trade Center)</strong> 依据关税/补贴和贸易优势自动对接世界市场。玩家只需造贸易中心、签贸易特权条约、控好关税/补贴与名贵商船即可。</li>
  <li><strong>Q：重度结冰港口会影响世界市场吗？</strong><br>A：会的！重度寒冬海域的枢纽评分 <code>×0.5</code>、有效距离 <code>×1.5</code>，俄国/北欧玩家务必在暖港布局高阶港口与贸易中心。</li>
</ul>
"""
        },
        "quick_links": [
            ("54 种商品基准价与威望系数表", "ledgers.html#goods"),
            ("76 种名贵商品速查表", "ledgers.html#prestige_goods"),
            ("外交条约贸易特权/免税条款表", "ledgers.html#treaty_articles"),
        ],
    },
    {
        "id": "ch04",
        "num": "04",
        "slug": "ch04-buildings-finance.html",
        "pillar": "economy",
        "title": "建筑利润去向、所有权、公司、建造与财政",
        "en": "Building Profit Flow, Ownership, Reinvestment, Companies & National Finance",
        "subtitle": "完整拆解建筑赚到的每一镑钱的去向（毛利→现金储备→所有权股权分红→投资池再投资→政府分红效率与蒸发→分红税），修正私有化 0.2 折与公司 60 月锁定期，并给出建造部门四档成本表与 1.15.3 闭环产业选型入口。",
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
  <li><strong>第三级：按每级所有权（Ownership Shares）切分总分红</strong>
    <p>同一座建筑的不同等级可能归不同所有者持有，剩余利润严格按持股等级比例打给各方：</p>
    <table class="data-table">
      <thead><tr><th>所有者类型</th><th>股权分配结构（1.15.3 源码）</th><th>后续流向</th></tr></thead>
      <tbody>
        <tr><td><strong>金融区 (Financial District)</strong></td><td>私营：<code>10 股资本家 + 1 股店主</code>（公开募股后 <code>10 股资本家</code>，另雇 25 官僚+25 职员；神圣经济原则加 2 股教士）</td><td>打入金融区盈利 → 扣除金融区自身工资与储备后，按股分给资本家/店主</td></tr>
        <tr><td><strong>庄园 (Manor House)</strong></td><td>私营：<code>10 股贵族</code>（神圣经济原则加 1 股教士；国家无神论转官僚持有）</td><td>打入庄园盈利 → 分给贵族（受自耕农占比压低再投资！）</td></tr>
        <tr><td><strong>公司总部 / 区域总部</strong></td><td>公司总部资本家/高管持股（合作社法律下 <code>building_company_worker_dividends_add</code> 划给工人；计划经济划给政府）</td><td>海外区域总部会把巨额利润汇回母国总部的资本家与投资池！</td></tr>
        <tr><td><strong>工人合作社 / 自营农场</strong></td><td>直接归本厂雇员（技工/工程师/劳工/农民）按岗位股权持有</td><td>大幅拉高底层 SoL 与内需消费，但低阶层再投资率低于资本家</td></tr>
        <tr><td><strong>政府国有 (Government-Owned)</strong></td><td>无私有股权，直接进入第五级「政府分红」结算</td><td>受<strong>政府分红效率</strong>折损（大头会被直接蒸发！）</td></tr>
      </tbody>
    </table>
  </li>
  <li><strong>第四级（私有部分）：先扣「投资池再投资」，剩余才发个人分红并征分红税！</strong>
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
                "id": "companies-prosperity",
                "title": "4.3 公司系统、区域总部与繁荣度 (100 激活 / 75 失活)",
                "en": "Companies, Regional HQs, Monopolies & Prosperity Math",
                "html": """
<ul>
  <li><strong>建司、不可解散锁定期与重建冷却</strong>：每座总部至少需 <code>COMPANY_MINIMUM_LEVELS_PER_HQ = 5</code> 级对应建筑；获投资特许权后基础给 <code>1</code> 个区域总部，此后每多持 <code>50</code> 级建筑多给 1 个。建司后有 <strong><code>60 个月</code> 不可解散锁定期</strong>（并非全国不能建其他公司的冷却！）；主动解散某公司后需等待 <strong><code>48 个月</code></strong> 才能重新设立同一公司。</li>
  <li><strong>公司繁荣度目标值</strong>：
    <div class="formula-box">目标繁荣度 = min(50 × 公司相对全球平均生产率, 100) + min(1 × 满编建筑级数, 50) + clamp(0.1 × 高管受欢迎度 Popularity, 0, 10)</div>
    繁荣度达到 <strong>100</strong> 激活全国繁荣奖励与<strong>名贵商品产出</strong>，跌破 <strong>75</strong> 才会失活（25 点滞回缓冲）。每周增长速度 <code>0.2 + min(0.04 × 级数, 0.8)</code>（大公司最快每周 +1.0 点）。</li>
  <li><strong>公司垄断权与特许权</strong>：全国最多 <code>5</code> 个国家垄断，每个垄断/特许权消耗 <code>100</code> 权威力；创建垄断会立刻与所有在本国拥有投资权的国家掉 <code>-10</code> 关系！</li>
</ul>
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
            ("★ 1.15.3 61 建筑闭环模型与 41 名贵商品评级", "econ-model.html"),
            ("231 家公司与繁荣奖励全表", "ledgers.html#company_types"),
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
                "title": "5.1 利益集团滞回红线、满意度模型与合法性五档全表",
                "en": "IG Clout Hysteresis, Approval Math & 5-Tier Legitimacy Table",
                "html": """
<ul>
  <li><strong>强权集团 (Powerful)</strong>：影响力 <code>&gt; 20%</code> 晋升强权，跌破 <code>18%</code> 失去强权（2% 滞回）。强权集团特质效果 <strong>翻倍 (+100%)</strong>，但强权在野固定 <code>-1</code> 满意度。</li>
  <li><strong>边缘化集团 (Marginalized)</strong>：不在阁且影响力 <code>&lt; 4%</code> 跌入边缘，升破 <code>5%</code> 解除边缘（特质减半 -50%、无法入阁）。例外：在有选举制的国家，若受 <code>≥ 3%</code> 人口支持可加入政党脱边缘（跌破 <code>2%</code> 失去此豁免）。</li>
  <li><strong>满意度区间 [-20, +20]</strong>：现行法律总评锁在 <code>[-5, +5]</code>；效忠/激进满 100% 分别为 <code>+15 / -15</code>；刚改法记忆持续 <strong>60 个月</strong>（普通 ±5 / 立场差≥2 ±10 / ≥3 ±20）；特质档位 <code>+5 开心 / +10 效忠 / -5 不满 / -10 愤怒</code>（2 点粘性防横跳）。</li>
</ul>

<h4>政府合法性 (Legitimacy) 五档全表（1.15.3 实机档位）</h4>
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
