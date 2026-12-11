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
        "title": "人口结构、消费包与收支账本全拆解",
        "en": "Pop Demography, Buy Packages & Complete Pop Income/Expense Ledger",
        "subtitle": "逐项推导游戏内 Pop 收支账本的每一行数字：工资、分红、受抚养人口年薪（dependent_wage/52）、自给产出、福利金、商品消费包（10,000基准×0.5受抚养系数）、五类税基与财富 102%/98% 升降红线。",
        "engine": "人口(Workforce + Dependents) → 收入汇总(工资/分红/受抚养收入/福利/自给) vs 支出汇总(消费包×市场价 + 五类税) → 结余率 >102% 升财富 / <98% 降财富 → 生活水平(SoL)驱动出生/死亡、激进度与政治力量。",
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
  <li><strong>法律与修正改变目标比例</strong>：妇女权利法律（如妇女工作权 +5%、妇女选举权 +15%）、童工法、养老金与战争伤残（战场伤兵转化为受抚养人口，见 <code>SURVIVAL_RATE = 0.66</code>）会持续拉偏比例；当比例偏离目标时，引擎会按最高 <code>WORKING_ADULT_RATIO_SKEW_MAXIMUM = 2.0</code> 的纠偏系数逐步回归。</li>
  <li><strong>核心消费单位（Consumer Units）</strong>：计算商品需求与支出时，受抚养人口只按 <code>DEPENDENT_CONSUMPTION_RATIO = 0.5</code>（一半）计入消费量！因此一个 Pop 的有效消费基数是：
    <div class="formula-box">有效消费单位 = ( W + 0.5 × D ) / POP_SIZE_PACKAGE（其中 POP_SIZE_PACKAGE = 10,000）</div>
    <p>这意味着：<strong>同样 40,000 总人口</strong>，在默认 25% 劳动力下为 <code>10,000 劳 + 30,000 受抚养 = 25,000 消费单位（2.5 份标准包）</code>；而在开启妇女选举权（40% 劳动力）后变为 <code>16,000 劳 + 24,000 受抚养 = 28,000 消费单位（2.8 份标准包）</code>——劳动力占比越高，人均领工资人数暴涨，但人均消费包支出仅增加 +12%，这是<strong>妇女权利法律大幅拉高生活水平与 GDP 的底层数学原理</strong>。</p>
  </li>
</ul>
"""
            },
            {
                "id": "pop-income-ledger",
                "title": "1.2 Pop 收入账本逐项计算公式（含受抚养人口收入）",
                "en": "Line-by-Line Pop Income Ledger Formulas",
                "html": """
<p>打开游戏内任意 Pop 面板的「经济/收支账本」，其<strong>每周总收入（Weekly Pop Income）</strong>由以下五大项相加构成。<em>注意：游戏代码内许多参数以「年」定义，而账本以「周」结算，换算分母固定为 <strong>52 周/年</strong>。</em></p>
<table class="data-table">
  <thead>
    <tr><th>账本收入项</th><th>精确计算公式（每周 £）</th><th>关键源码常数与说明</th></tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>① 工资收入 (Wages)</strong></td>
      <td><code>W / 10,000 × 建筑基础工资率 × 职业wage_weight × 文化工资歧视系数</code></td>
      <td><code>POP_SIZE_PACKAGE = 10,000</code>。劳工权重 <code>1.0</code>，技工/职员/军人 <code>1.5</code>，农民 <code>2.0</code>，教士/工程师/店主 <code>3.0</code>，学者/官僚 <code>4.0</code>，军官 <code>5.0</code>，自给农 <code>0.2</code>。<strong>贵族与资本家 <code>paid_private_wage = no</code>（在私营建筑不领工资，仅靠分红！）</strong>，奴隶 <code>0</code>。</td>
    </tr>
    <tr>
      <td><strong>② 受抚养人口收入 (Dependent Income)</strong></td>
      <td><code>(D × dependent_wage / 52) × (1 + 受抚养人口收入修正)</code></td>
      <td><strong>最常被误解的数值！</strong><code>dependent_wage</code> 定义在 <code>common/pop_types/*.txt</code>，单位是<strong>每人每年（£/year）</strong>，并非工资百分比！<br>• 绝大多数中下层职业（劳工/技工/职员/农民/工程师/学者/官僚/教士/店主/军人/军官）：<code>dependent_wage = 0.5</code>（每人每年 £0.5，即每 10,000 受抚养人口每周赚 <code>£96.15</code>）<br>• 自给农 (Peasants)：<code>dependent_wage = 0.25</code>（每万人每周 <code>£48.08</code>）<br>• 贵族 / 资本家 / 奴隶：<code>dependent_wage = 0.0</code>（受抚养人不打零工）<br>• <strong>重要特征</strong>：受抚养人口收入<strong>不计入所得税基</strong>（免征所得税/分红税），但受童工法（如允许童工 +20%~+30% 受抚养收入）、妇女法律及州修正 <code>state_dependent_wage_mult</code> 直接缩放。</td>
    </tr>
    <tr>
      <td><strong>③ 分红收入 (Dividends)</strong></td>
      <td><code>建筑周净利润（扣完现金储备存入与再投资池抽成后） × (该Pop持有股数 / 总股数)</code></td>
      <td>在 1.7–1.15 的所有权体系中，私营工厂/农场的利润汇入其所有者建筑（庄园 Manor House、金融区 Financial District、公司总部 Company HQ）或自营员工（合作社/自耕农）。再投资抽成（Reinvestment）<strong>先于</strong>分红发放到手，资本家/贵族在金融区/庄园中按股份平分剩余利润。若建筑亏损且无储备，则分红为 0。</td>
    </tr>
    <tr>
      <td><strong>④ 福利金 (Welfare Payments)</strong></td>
      <td><code>W / 10,000 × 国家基准工资(Normal Wage) × 福利倍率 × 机构等级 × 触发条件</code></td>
      <td><strong>济贫法 (Poor Laws)</strong> 仅对<strong>失业人口</strong>或收入低于基准线的低层发放；<strong>养老金 (Old Age Pension)</strong> 额外直接补贴受抚养人口（本质上把受抚养人口收入与国家基准工资挂钩，因此工业化后正常工资暴涨会让养老金成为财政黑洞，同时把底层 SoL 托举到极高）。</td>
    </tr>
    <tr>
      <td><strong>⑤ 自给产出 (Subsistence Output)</strong></td>
      <td><code>W / 10,000 × 自给农建筑自给产出价值 × (1 - 农奴制等扣减)</code></td>
      <td>仅限 <code>subsistence_income = yes</code> 的<strong>自给农 (Peasants)</strong>。自给农在市场上只按 <code>consumption_mult = 0.05</code>（5%！）购买商品，其余 95% 的基本消费直接由自给产出抵扣，这是自给农即便工资权重只有 <code>0.2</code> 也能维持 SoL 6–8 的根本原因。</td>
    </tr>
  </tbody>
</table>

<div class="callout tip">
  <strong>实算示例（验证受抚养人口收入为何在前期极重要）：</strong><br>
  假设某工厂有 <code>1,000</code> 名劳工（Workforce），默认 25% 劳动力比例意味着同时带着 <code>3,000</code> 名受抚养人口（Dependents）。假设建筑基础工资率为每周每万人 <code>£500</code>（即每千名劳工周薪 <code>£50.00</code>）：<br>
  • 劳工工资收入 = <code>1,000 / 10,000 × 500 × 1.0 = £50.00 / 周</code><br>
  • 受抚养人口收入 = <code>3,000 × 0.5 / 52 = £28.85 / 周</code>（未计童工修正时，竟然高达工资收入的 <strong>57.7%</strong>！）<br>
  • 因此，在工业化早期低工资阶段，<strong>贸然通过“强制初等教育”削减受抚养人口收入，往往会立刻导致低薪劳工 SoL 暴跌 1–2 级</strong>，直到工厂高利润拉起工资才恢复！
</div>
"""
            },
            {
                "id": "pop-expense-ledger",
                "title": "1.3 Pop 支出账本：商品消费包、替代权重与五类税收",
                "en": "Pop Expenses, Buy Packages, Goods Substitution & Taxes",
                "html": """
<p>Pop 的<strong>每周总支出（Weekly Pop Expenses）</strong> = <strong>商品消费支出</strong> + <strong>直接税（五类税基）</strong> + <strong>商品消费税（内嵌于对应商品价）</strong>。</p>
<h4>1) 商品消费包（Buy Packages 1–99）</h4>
<p>在 <code>common/buy_packages/00_buy_packages.txt</code> 中，财富等级 <code>wealth_1</code> 到 <code>wealth_99</code> 规定了每 <code>10,000</code> 个消费单位在<strong>基准价格</strong>下需要花费的基准英镑额（例如 <code>wealth_10</code> 合计基准额 <code>£355</code>，<code>wealth_20</code> 合计基准额 <code>£1,200+</code>）。完整 1–99 级矩阵可在 <a href="pop-economy.html">人口消费包与收支实算器</a> 直接检索。</p>
<ul>
  <li><strong>真实商品数量</strong>：对需求类别 <code>k</code>（如基础食品 <code>popneed_basic_food</code>），人群先按市场供给份额与 <code>00_pop_needs.txt</code> 中的权重（<code>weight</code>、<code>min_supply_share</code>、<code>max_supply_share</code>）以及文化痴迷（<code>×1.5</code>、下限 <code>50%</code>）/禁忌（<code>×0.5</code>）/威望商品加成（<code>+50%</code>）分配该需求的购买比例。</li>
  <li><strong>关键误区纠正</strong>：需求包里的数字是<strong>按基准价计算的消费额</strong>，不是固定件数！若某种商品基准价 £20，需求额 £100，则无论当前市场价涨到 £35 还是跌到 £5，人群都要买 <code>100 / 20 = 5 件</code>，真实花费则变成 <code>5 × 当前本地价</code>（即价格越低，同等收入能支撑越高的财富等级）。</li>
  <li><strong>本地价 (Local Price)</strong>：受州市场接入度 (Market Access) 与 MAPI（市场价格影响）共同决定；自给农仅需按 <code>consumption_mult = 0.05</code> 支付 5% 的市场消费包，奴隶则由雇主建筑按 <code>SLAVE_BASKET_MIN=1</code> 至 <code>SLAVE_BASKET_MAX=12</code>（默认 8，缩放至建筑内最低非奴隶财富的 <code>0.5x–1.0x</code>）代购。</li>
</ul>

<h4>2) 五类税基的精确扣税对象</h4>
<table class="data-table">
  <thead>
    <tr><th>税种</th><th>扣税对象</th><th>计税基数</th><th>不受税法影响/注意陷阱</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>土地税 (Land Tax)</strong></td><td>仅限 <code>pays_land_tax = yes</code>（自给农、农民）</td><td>按劳动力人头定额征收</td><td>农业转工业化后土地税迅速枯竭</td></tr>
    <tr><td><strong>人头税 (Poll Tax)</strong></td><td>所有非自给农、非奴隶的劳动力</td><td>按劳动力人头定额征收</td><td>极度累退：低薪劳工与资本家交一样多，严重压低底层 SoL</td></tr>
    <tr><td><strong>所得税 (Income Tax)</strong></td><td>所有领工资的劳动力</td><td>仅对<strong>工资收入</strong>按税率征收</td><td><strong>不对分红征税，不对受抚养人口收入征税！</strong></td></tr>
    <tr><td><strong>分红税 (Dividend Tax)</strong></td><td>领取建筑分红的持股人群</td><td>对到手分红按税率征收</td><td>累进税/比例税下财政主力；不会打击投资池再投资本身（再投资先扣）</td></tr>
    <tr><td><strong>消费税 (Consumption Tax)</strong></td><td>购买被征税商品的所有人群</td><td>商品实际成交额 × 消费税率</td><td>直接加在 Pop 的商品支出账本上，降低对应人群结余；消耗 <code>100</code>（奢侈品/基础品可覆写）权威力</td></tr>
  </tbody>
</table>
<p><strong>税收浪费（Unrealized Taxes）</strong>：当州征税能力（每 <code>1 点征税能力</code> 覆盖 <code>INDIVIDUALS_TAXED_PER_TAX_CAPACITY = 10,000</code> 人口）不足或存在动乱（Turmoil）时，<strong>Pop 账本上依然会全额扣税（不会因为缺政府行政机构而省钱！）</strong>，只是国库少收了那部分差额——这是社区最经典的新手误区之一。</p>
"""
            },
            {
                "id": "wealth-sol-growth",
                "title": "1.4 财富升降红线 (102%/98%)、SoL 与人口增长曲线",
                "en": "Wealth Progression Thresholds & Demographic Curve",
                "html": """
<p>每周结算完 <code>周总收入</code> 与 <code>周总支出</code> 后，引擎依据 <code>00_defines.txt</code> 决定 Pop 财富（Wealth）是否变动：</p>
<ul>
  <li><strong>升财富条件</strong>：当 <code>周总收入 ≥ 1.02 × 下一级消费包总支出（含税）</code>（<code>WEALTH_PROGRESS_WANTED_BUFFER = 1.02</code>）时，财富进度以基础速度 <code>WEALTH_PROGRESS_INCREASE = 0.2</code>（并随盈余幅度加速）增长，满 100% 后财富等级 +1。</li>
  <li><strong>降财富条件</strong>：当 <code>周总收入 &lt; 0.98 × 当前消费包总支出（含税）</code>（<code>WEALTH_PROGRESS_ACCEPTABLE_DEFICIT = 0.98</code>）时，财富进度以 <code>WEALTH_PROGRESS_DECREASE = 0.1</code>（赤字惩罚倍率 <code>WEALTH_PROGRESS_DECREASE_DEFICIT_MULT = 5</code>）下降，归零后财富等级 -1。</li>
  <li><strong>最终生活水平 (SoL)</strong>：<code>SoL = 财富等级 + 修正（医疗机构、污染惩罚、饥荒惩罚、威望商品加成最高 +20%）</code>（<code>PRESTIGE_GOOD_SOL_MAX_BONUS = 0.2</code>）。</li>
  <li><strong>1.15.3 人口自然增长分段曲线（月率）</strong>：
    <ul>
      <li><code>SoL &lt; 5</code>（饥荒线 <code>SOL_STARVING_THRESHOLD = 5</code>）：死亡率高于出生率（SoL=0 时月死亡率 <code>0.55%</code> &gt; 月出生率 <code>0.45%</code>），人口萎缩。</li>
      <li><code>SoL = 5 → 10</code>：死亡率快速下降，出生率维持高位 <code>0.45%/月</code>（滞后平台期），净增长率飙升。</li>
      <li><code>SoL = 15</code>（<code>POP_GROWTH_MAX_SOL = 15</code>）：净人口增速达到<strong>理论峰值</strong>（此时死亡率跌至出生率的 <code>35%</code>）。</li>
      <li><code>SoL = 15 → 25</code>：出生率随富裕线性下滑至最低 <code>0.06%/月</code>，死亡率降至 <code>0.045%/月</code>；超过 25 后进入低生育低死亡稳态。</li>
    </ul>
  </li>
</ul>
"""
            },
        ],
        "redlines": [
            ("10,000", "POP_SIZE_PACKAGE", "消费包、工资率、征税能力统一按 10,000 人为标准单位换算。"),
            ("0.5×", "DEPENDENT_CONSUMPTION_RATIO", "受抚养人口消费量仅为劳动力一半，但多数职业每人每年仍赚 £0.5。"),
            ("102% / 98%", "财富升降缓冲区", "周收入需达下级支出 102% 才升财富；低于当级 98% 则按 5 倍赤字倍率掉级。"),
            ("SoL 15", "POP_GROWTH_MAX_SOL", "自然人口净增长峰值点；SoL<5 萎缩，SoL>25 进入低生育稳态。"),
        ],
        "discussion": {
            "title": "社区高频误区与实战排障",
            "html": """
<ul>
  <li><strong>Q：为什么我取消了童工、开了学校，劳工反而变穷、激进分子激增？</strong><br>A：受抚养人口收入是按 <code>D × dependent_wage / 52</code> 独立发给家庭的免税现金。早期工厂工资极低时，这部分占家庭总收入 30%–60%。在工厂还没把工资顶上去之前强推“强制初等教育”，会直接砍掉家庭现金流。</li>
  <li><strong>Q：州征税能力不足（-50% 税收浪费）会让当地 Pop 更富裕吗？</strong><br>A：<strong>不会！</strong>Pop 依然被全额扣税，浪费掉的税款直接从世界蒸发。只有调低税级或免征消费税才能真正把钱留给 Pop。</li>
  <li><strong>Q：自给农为什么有时比低薪工厂劳工生活水平还高？</strong><br>A：自给农虽然工资权重仅 <code>0.2</code>、受抚养年薪仅 <code>0.25</code>，但他们只在市场消费 <code>5%</code>（<code>consumption_mult = 0.05</code>），其余靠自给产出抵消。当工厂刚建成、基础工资极低且粮价飞涨时，劳工全额买市场商品反而可能跌破自给农 SoL。</li>
</ul>
"""
        },
        "quick_links": [
            ("人口消费包 1–99 矩阵与账本实算器", "pop-economy.html"),
            ("15 大职业收支参数全表", "ledgers.html#pop_types"),
            ("红线墙与实算台", "lab.html"),
        ],
    },
    {
        "id": "ch02",
        "num": "02",
        "slug": "ch02-wages-hiring.html",
        "pillar": "economy",
        "title": "工资定价、工作满意度与雇佣机制",
        "en": "Wage Determination, Job Satisfaction & Hiring Engine",
        "subtitle": "彻底拆解 Vic3 1.15.3 劳动力市场黑盒：基准工资(Normal Wage)、建筑每周 ±10% 调薪闭环、利润率与 0.67×预期SoL 目标函数、分红/福利/外资修正、10%/30% 职业比例锁、+10% 挖人门槛与 Job Satisfaction 完整算式。",
        "engine": "建筑利润率 & 现金储备 → 触发涨薪(+10%/周) / 降薪(-10%/周) / 裁员(-5%) → 计算目标岗位薪酬 vs 原岗位薪酬(+10%挖人红线) & 工作满意度(Job Satisfaction) → 在 1%–10% 周雇佣速率与 10% 职业比例锁内完成转职。",
        "upstream": [
            ("人口资格与收支", "ch01-pop-ledger.html", "识字率/财富/接受度生成职业资格池；消费价决定员工实际 SoL"),
            ("建筑盈亏与商品价", "ch04-buildings-finance.html", "毛利润率、生产率与现金储备决定建筑是否肯加薪/扩招"),
        ],
        "downstream": [
            ("去农化与工业化速度", "ch04-buildings-finance.html", "决定自给农能否迅速流入工厂、高阶工厂是否卡缺工程师"),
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
  <li><strong>自给农的折算权重</strong>：自给农建筑也会参与基准工资计算，每 <code>1.0</code> 单位自给产出折算为 <code>SUBSISTENCE_OUTPUT_AVERAGE_WAGE_RATE_FACTOR = 150</code> 的等效工资率。</li>
  <li><strong>全局硬上下限</strong>：任何建筑的基础工资率不得低于 <code>MINIMUM_WAGE_RATE = £10</code>，不得高于 <code>MAXIMUM_WAGE_RATE = £100,000</code>（每 10,000 劳工每周）。</li>
  <li><strong>三大传导链路</strong>：
    <ol>
      <li><strong>政府与军队工资</strong>：行政机构、大学、兵营、海军基地直接按 <code>国家基准工资 × 预算档位倍率（极低/低/中/高/极高）</code> 发薪。</li>
      <li><strong>最低工资法 (Minimum Wage)</strong>：按 <code>国家基准工资 × 机构倍率</code> 强制锁死全国私营建筑工资下限。<em>陷阱：一旦高利润工业（如汽车/石油/金融区）把全国基准工资拉高，高档最低工资会直接把低利润基础产业（粮农/电厂/铁路）压到永久亏损！</em></li>
      <li><strong>福利金（济贫法/养老金）</strong>：同样锚定国家基准工资。</li>
    </ol>
  </li>
</ul>
"""
            },
            {
                "id": "wage-adjustment",
                "title": "2.2 私营建筑每周调薪闭环（涨薪、降薪与裁员红线）",
                "en": "Weekly Building Wage Adjustment Loop (1.15.3 Exact Constants)",
                "html": """
<p>新建建筑在前 <code>BUILDING_INITIAL_WAGE_WEEKS = 2</code> 周内锁定初始工资（<code>STARTING_WAGE_RATE_MULTIPLIER = 1.0</code>，自给农 <code>0.5</code>）。此后每周最多调整 <code>MAX_WAGE_STEP_CHANGE = ±10%</code>。调薪决策同时检查<strong>建筑利润率</strong>与<strong>员工目标生活水平</strong>两套条件：</p>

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
      <td>满足以下任一即涨薪：<br>1) <strong>安抚底层防激进</strong>：建筑内任意有效人数 Pop（建筑总雇员 ≥200 且该 Pop 劳动力 ≥50）的调整后财富 <code>≤ 0.9 × 目标财富</code>；<br>2) <strong>高薪抢人</strong>：建筑招不到人且当前雇佣率 <code>≤ 50%</code>（<code>BUILDING_MAX_EMPLOYMENT_FRACTION_TO_RAISE_WAGES = 0.5</code>，雇佣率过半后不再为了从别家挖人而盲目提薪！）。</td>
    </tr>
    <tr>
      <td><strong>② 允许扩招雇佣</strong></td>
      <td>利润率 <code>≥ 15%</code></td>
      <td>利润率 <code>≥ 50%</code></td>
      <td>—</td>
      <td>同时要求非补贴建筑预计年人均产值（Earnings/Employee）不低于 <code>£3</code>；若现金储备 <code>&gt; 75%</code> 且雇佣率 <code>&lt; 50%</code>，即使低利润也允许继续招人。</td>
    </tr>
    <tr>
      <td><strong>③ 降薪 (-10%/周)</strong></td>
      <td>利润率 <code>≤ 10%</code></td>
      <td>利润率 <code>≤ 30%</code></td>
      <td>利润率 <code>≤ 50%</code></td>
      <td>当利润率跌破阈值（或亏损且现金储备 <code>≤ 50%</code>），或<strong>全部显著 Pop</strong> 的调整后财富均 <code>≥ 1.2 × 目标财富</code> 时，建筑尝试压低工资。</td>
    </tr>
    <tr>
      <td><strong>④ 宁愿裁员 (-5%) 不降薪</strong></td>
      <td>持续亏损且储备不足</td>
      <td>同左</td>
      <td>—</td>
      <td>若任意显著 Pop 财富已跌破 <code>0.66 × 目标财富</code>（<code>BUILDING_PREFER_LAYOFFS_TARGET_WEALTH_MULT = 0.66</code>），建筑将优先直接裁员 <code>BUILDING_LAYOFFS_DECREASE_BY = 5%</code>，且裁员后锁定 <code>4 周</code> 禁止重新招人（<code>BUILDING_LAYOFF_HIRING_COOLDOWN_WEEKS = 4</code>）；被裁人口中有 <code>10%</code> 立刻激进化。</td>
    </tr>
  </tbody>
</table>

<h4>目标财富（Target Wealth）与四大修正因子（1.15.3 源码实锤）</h4>
<div class="formula-box">
  基准目标财富 = 0.67 × 员工预期生活水平(Expected SoL) × 生产率慷慨系数 × (1 + 外资折减 + 所有权折减)
</div>
<ul>
  <li><strong>基准折扣 <code>0.67</code></strong>（<code>BUILDING_WAGES_EXPECTED_SOL_TARGET_FACTOR = 0.67</code>）：资本家并不会把工资发到员工预期 SoL 的 100%，只以 67% 作为基准线，再乘以 <code>0.9</code>（涨薪线）/ <code>1.2</code>（降薪线）/ <code>0.66</code>（裁员线）。</li>
  <li><strong>高生产率慷慨加成</strong>：当该建筑生产率超过同类建筑全国平均的 <code>75%</code> 时（<code>BUILDING_WAGES_AVERAGE_PRODUCTIVITY_THRESHOLD = 0.75</code>），超出部分按 <code>0.5</code> 系数提高发薪慷慨度（最高在 <code>2.5×</code> 平均生产率处封顶）。</li>
  <li><strong>分红与福利防压薪保护</strong>：员工若同时领分红，评估其财富时会乘以 <code>1 - 0.5 × 分红占收入比</code>；领福利时乘以 <code>1 - 0.8 × 福利占收入比</code>，防止雇主看到员工有分红/福利就恶意压低基本工资。</li>
  <li><strong>外资持股克扣（<code>BUILDING_FOREIGN_OWNERSHIP_WAGE_FACTOR = -0.25</code>）</strong>：建筑被外国资本持股的比例越高，目标工资越低（100% 外资持股直接 <strong>-25%</strong>！因为外国资本家不在乎你国内的激进分子！）。</li>
  <li><strong>所有权建筑自身扣减</strong>：庄园/金融区/公司总部自身发薪目标乘以 <code>0.75</code>（保障分红留存）。</li>
</ul>
"""
            },
            {
                "id": "hiring-engine",
                "title": "2.3 雇佣队列、职业比例锁 (10%/30%) 与挖人门槛 (+10%)",
                "en": "Hiring Rate, Employment Proportionality & Poaching Rules",
                "html": """
<p>很多玩家会遇到「工厂利润爆表、本地有十万失业/自给农，却就是招不到人」的怪象。这 100% 由以下四条源码硬规则控制：</p>
<ol>
  <li><strong>动态周雇佣速率（1% → 10%）</strong>：建筑每种职业每周最少招满编的 <code>1%</code>（<code>DEFAULT_MIN_HIRING_RATE = 0.01</code>），最多招 <code>10%</code>（<code>DEFAULT_MAX_HIRING_RATE = 0.1</code>）。招人成功则下周上限 +1%，招人失败则下周上限 -1% 并触发 <code>4 周冷却</code>（<code>BUILDING_FAILED_HIRE_COOLDOWN_WEEKS_WITHOUT_WAGE_RAISE = 4</code>，除非期间主动加薪或调率）。</li>
  <li><strong>职业比例锁（Employment Proportionality = 10%）</strong>：<code>EMPLOYMENT_PROPORTIONALITY_LIMIT = 0.1</code>！如果某工厂的工程师雇佣率是 <code>20%</code>，而劳工雇佣率已经达到 <code>30%</code>，二者之差达到 10%，<strong>工厂会彻底停止招募劳工，直到工程师补齐</strong>！（而若比例差扩大到 <code>10% + 20% = 30%</code> 时，多出来的职业甚至会被强制解雇！）<em>注意：只有自给农 <code>ignores_employment_proportionality = yes</code> 豁免此规则。</em></li>
  <li><strong>在职挖人门槛（+10% 涨薪）</strong>：建筑从失业池或自给农招人几乎无阻力；但如果要从<strong>其他在职建筑挖人</strong>，新岗位给出的预计综合收入（工资 + <code>2.0×</code> 预估分红，见 <code>EMPLOYMENT_DIVIDEND_ESTIMATE_MULT = 2.0</code>）必须比原岗位高出至少 <code>MIN_RAISE_TO_HIRE = +10%</code>！且政府/补贴建筑内的高满意度员工极难被挖动。</li>
  <li><strong>职业资格（Qualifications）与文化歧视</strong>：劳工/自给农/军人/奴隶无门槛；技工/职员需基础识字率；工程师/学者/官僚/军官不仅要求高识字率与财富，<strong>被歧视文化（接受度低于 4 级）的资格增速直接 ×0.1（慢 10 倍）</strong>！这就是殖民地工业化永远卡在“缺工程师/资本家导致比例锁死整个工厂”的根因。</li>
</ol>
"""
            },
            {
                "id": "job-satisfaction",
                "title": "2.4 工作满意度 (Job Satisfaction) 完整公式与求职者机制",
                "en": "Job Satisfaction Exact Formula & Jobseekers",
                "html": """
<p>工作满意度决定了在职人群是否会成为<strong>求职者 (Jobseekers)</strong>（主动跳槽、晋升或跨州移民）。<strong>定义</strong>：工作满意度 <code>&lt; 0</code> 且不在政府/补贴建筑工作的在职成年人即为求职者。</p>
<div class="formula-box">
  Job Satisfaction = -130 (基础值)<br>
  + 1000（若刚被新雇佣，持续到下次财富结算；或能负担当前消费包与税收时 +1000，负担不起时 -100）<br>
  + 100 × 岗位吸引力(Job Attractiveness，下限 0.10)<br>
  + 3 × (当前SoL - 预期SoL) + 2 × (当前SoL - 本州同阶层均值) + 1 × (当前SoL - 全国同阶层均值)<br>
  + 1 × (建筑基础工资率高于国家基准工资的英镑差值)<br>
  + 50 × min(分红/工资比, 5) + 50 × max(-亏损/工资比, -5)<br>
  + 50（若为政府岗位）<br>
  - 1 × (具备更高基础 SoL 职业资格的劳动力百分比，如 80% 劳工有技工资质 → -80)
</div>
<p><strong>核心推论</strong>：只要一个 Pop <strong>能买得起当前消费包（+1000）</strong>，常规波动很难让其工作满意度跌破 0；真正制造大量求职者（以及驱动省际人口迁移：<code>MIGRATION_DESIRE_FROM_JOB_SATISFACTION_FACTOR = -1.0</code>）的三大引擎是：<strong>① 买不起生活包（失去 +1000 反而 -100）</strong>、<strong>② 高识字率低级工“大材小用”被扣资格分</strong>、<strong>③ 所在工厂亏损导致分红转负或工资远低于国家基准工资</strong>。</p>
"""
            },
        ],
        "redlines": [
            ("±10% / 周", "MAX_WAGE_STEP_CHANGE", "私营建筑每周最多涨薪或降薪 10%，新建建筑前 2 周锁薪。"),
            ("20% / 15% / 10%", "利润率三道红线", "工业建筑：≥20% 才涨薪，≥15% 才扩招，≤10% 开始降薪或抽储备。"),
            ("10% / 30%", "职业比例锁红线", "不同职业雇佣率差 ≥10% 停招领先职业；≥30% 直接解雇多余职业。"),
            ("+10% / -25%", "挖人门槛与外资克扣", "跨厂挖人需至少 +10% 薪酬涨幅；100% 外资持股建筑目标工资低 25%。"),
        ],
        "discussion": {
            "title": "雇佣卡死与工资螺旋实战排障",
            "html": """
<ul>
  <li><strong>Q：为什么我的高利润钢铁厂/汽车厂只雇了 20% 就彻底卡住不动了？</strong><br>A：90% 是触发了 <code>10% 职业比例锁</code>：查看工厂雇员面板，往往是<strong>工程师或资本家</strong>缺口严重（本地识字率低或文化受歧视导致资格增速 ×0.1），锁死了劳工与技工的招募。解法：降级生产方式减少工程师需求、在当地颁布「促进社会流动」法令、或把高识字率本土人口移民过去。</li>
  <li><strong>Q：为什么开补贴 (Subsidies) 后，补贴建筑瞬间吸干全州劳动力并拖垮全国财政？</strong><br>A：补贴建筑会无视利润率红线强制加薪直到招满人，把全州其他工厂的员工按 +10% 门槛强行挖走，同时把<strong>国家基准工资</strong>推上天，连带让政府、军队、福利金和最低工资全面通胀。因此铁路/电厂补贴前务必先检查当地是否有足够闲置劳动力或切换省人 PM。</li>
</ul>
"""
        },
        "quick_links": [
            ("建筑工资与满意度实算器", "lab.html"),
            ("15 大职业工资权重与资格表", "ledgers.html#pop_types"),
            ("122 建筑与 450 生产方式表", "ledgers.html#buildings"),
        ],
    },
    {
        "id": "ch03",
        "num": "03",
        "slug": "ch03-market-trade.html",
        "pillar": "economy",
        "title": "商品市场、MAPI、世界市场与海峡贸易",
        "en": "Market Pricing, MAPI, World Market Hubs, Strait Tolls & Piracy",
        "subtitle": "完整覆盖 1.9–1.15.3 彻底重做的世界市场与贸易中心体系：±75% 定价公式、50% 短缺惩罚、世界市场枢纽距离与结冰系数、贸易优势算法、威望商品 +20% 吞吐、垄断 +20% 溢价、以及 1.15 新增海峡通行费与海盗拦截公式。",
        "engine": "本地买卖单 & 市场买卖单 → MAPI 加权生成本地价(±75%) → 贸易中心按相对优势(Trade Advantage)接入世界市场自动进出口 → 受海峡通行费、封锁与海盗损耗影响。",
        "upstream": [
            ("建筑生产与消费包", "ch01-pop-ledger.html", "生产方式产生工业买卖单，人口消费包产生终端买单"),
            ("外交条约(贸易特权/免税)", "ch07-treaties.html", "贸易协定 +100 优势、条约港 +200 优势、禁运 -100 优势"),
        ],
        "downstream": [
            ("人口生活水平", "ch01-pop-ledger.html", "本地物价直接缩放 Pop 支出账本"),
            ("工业利润与 GDP", "ch04-buildings-finance.html", "投入品短缺最高 -50%~-75% 产出，威望投入品最高 +20% 吞吐"),
        ],
        "sections": [
            {
                "id": "price-shortage",
                "title": "3.1 商品定价公式 (±75%)、MAPI 与短缺惩罚",
                "en": "Price Formula, MAPI & Input Shortage Penalties",
                "html": """
<p>《维多利亚 3》中所有商品均围绕基准价（<code>cost</code>，见 <a href="ledgers.html#goods">54 种商品全表</a>）在 <code>[-75%, +75%]</code> 区间波动（<code>PRICE_RANGE = 0.75</code>，满幅比 <code>BUY_SELL_DIFF_AT_MAX_FACTOR = 2</code>）：</p>
<div class="formula-box">
  市场价 = 基准价 × (1 + 0.75 × (买单 - 卖单) / min(买单, 卖单))，截断于 [0.25×基准价, 1.75×基准价]
</div>
<ul>
  <li><strong>垄断溢价（1.9+ / 1.15.3）</strong>：若某商品供给由公司/国家垄断控制，价格额外上浮最多 <code>MONOPOLY_PRICE_IMPACT = +20%</code>（按垄断供给占比线性缩放）。</li>
  <li><strong>短缺惩罚红线</strong>：当 <code>卖单 / 买单 &lt; 0.5</code>（即买单超过卖单 2 倍，价格已顶到 +75%）时触发短缺惩罚，每日按 <code>1%</code>（军工 <code>5%</code>）向目标爬坡：有少量供给时最高 <strong>-50% 产出</strong>（<code>GOODS_SHORTAGE_PENALTY_MAX = 0.5</code>），完全断供时直冲 <strong>-75% 产出</strong>（<code>GOODS_SHORTAGE_PENALTY_MISSING_INPUTS = 0.75</code>）。</li>
  <li><strong>威望商品吞吐加成</strong>：建筑投入品中威望商品按基准价占比越高，建筑获得最高 <code>PRESTIGE_GOODS_INPUT_THROUGHPUT_BONUS = +20%</code> 吞吐加成！</li>
  <li><strong>MAPI（市场接入价格影响）</strong>：州内最终成交价为 <code>MAPI × 市场价 + (1 - MAPI) × 本地价</code>。科技（证券交易所 +10%、宏观经济学 +5%）、传统主义（-15%）与河流特质直接改变 MAPI——把上游矿山建在下游工厂同州，能吃到巨额低本地价红利。</li>
</ul>
"""
            },
            {
                "id": "world-market-trade",
                "title": "3.2 世界市场枢纽、贸易中心与贸易优势 (1.9–1.15.3 新制)",
                "en": "World Market Hubs, Trade Centers & Trade Advantage",
                "html": """
<p>自 1.9 重做至 1.15.3，旧版手动拉贸易路线已彻底取消，改为<strong>贸易中心 (Trade Center) 自主对接世界市场 (World Market)</strong>：</p>
<ul>
  <li><strong>世界市场枢纽选址</strong>：每个市场区域最多允许 <code>WORLD_MARKET_MAX_HUBS_PER_MARKET_AREA = 4</code> 个世界市场枢纽（需海距 ≥700），枢纽评分 = <code>港口等级×10 + 州GDP/100,000 + 贸易容量×0.1 + 市场首都100</code>，并受冬季海冰系数削减（中度结冰 <code>×0.75</code>，重度结冰 <code>×0.5</code>）。旧枢纽有 <code>2.0×</code> 粘性。</li>
  <li><strong>贸易优势 (Trade Advantage)</strong>：决定了本国贸易中心相对于世界均价的买卖溢价（<code>价格乘数 = 1 + (相对优势 - 1) × 0.25</code>）：
    <ul>
      <li>基础值：<code>100</code></li>
      <li>本国市场区域产量占比：最高 <code>+200</code>（×市场接入度）</li>
      <li>公司特许权：<code>+50</code>；本国威望商品占比：最高 <code>+100</code>（仅出口）</li>
      <li>贸易特权/协定：最高 <code>+100</code>；条约港：最高 <code>+200</code>；威望商船投入：整体 <code>×1.25</code></li>
      <li>负面惩罚（取最重一项）：禁运 <code>-100</code>，交战 <code>-75</code></li>
    </ul>
  </li>
  <li><strong>关税与补贴档位</strong>：低档 <code>25%</code>、高档 <code>50%</code>、最高档 <code>100%</code>，切换后有 7 天反悔期与 3 个月冷却。对世界市场新商品设置进口补贴会触发 <code>×20</code> 贸易中心抢购意愿，可用于快速种出本国稀缺商品供应。</li>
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
  <li><strong>海峡通行费档位</strong>：无费 <code>0%</code>、低费 <code>5%</code>、中费 <code>10%</code>、高费 <code>20%</code>；<strong>若单国控制海峡两岸，税率直接翻倍 (<code>×2.0</code>，高费高达 40%!)</strong>，切换冷却 6 个月。通行费还会按 <code>1 + 费率% × 0.05</code> 降低贸易偏好。</li>
  <li><strong>海峡不满（Strait Grievance）</strong>：某国经该海峡贸易额占年 GDP 比例达到 <code>25%</code> 即视为 100% 依赖；依赖度 <code>≥ 5</code> 时，收税或关闭海峡每天扣除关系（高费最低压到 -20，关闭海峡最低压到 -50），并触发 AI 的 <code>catalyst_strait_closed</code> 与<strong>海军威胁条约谈判</strong>！</li>
  <li><strong>海盗劫掠公式</strong>：单条枢纽航线最多被劫走 <code>MAX_PIRATED_GOODS_PER_HUB = 25%</code> 货量；每点舰船航速劫掠 <code>0.3%</code> 贸易量；海盗把赃物按 <code>50%</code> 折价变现入国库（<code>PIRATED_GOODS_SALE_DISCOUNT = 0.5</code>）。当被劫货值达受害国年 GDP 的 <code>0.5%</code> 时触发重度海盗不满（关系直跌 -50）。</li>
</ul>
"""
            },
        ],
        "redlines": [
            ("±75% / 0.5×", "价格极值与短缺线", "买单超卖单 2 倍即达 +75% 极值并触发最高 -50%（断供 -75%）产出惩罚。"),
            ("+20% 吞吐", "威望商品投入红利", "投入品全为威望商品时建筑获 +20% 吞吐，且出口贸易优势 +100。"),
            ("×2.0 两岸税", "1.15 海峡通行费", "控制海峡两岸时高通行费高达 40%，直接拉满邻国不满与海军威胁。"),
            ("25% / 50%", "1.15 海盗上限与变现", "单航线最多被劫 25% 商品，赃物按 50% 价格折现为国库收入。"),
        ],
        "discussion": {
            "title": "1.15.3 市场贸易避坑指南",
            "html": """
<ul>
  <li><strong>Q：为什么老攻略说“手动建贸易路线倒卖”，但在 1.15.3 里找不到按钮了？</strong><br>A：自 1.9 起，所有对外贸易均由<strong>贸易中心 (Trade Center)</strong> 依据关税/补贴和贸易优势自动对接世界市场。玩家只需造贸易中心、签贸易特权条约、控好关税/补贴与威望商船即可。</li>
  <li><strong>Q：重度结冰港口会影响世界市场吗？</strong><br>A：会的！重度寒冬海域的枢纽评分 <code>×0.5</code>、有效距离 <code>×1.5</code>，俄国/北欧玩家务必在无冻港（如黑海、波罗的海南部或远东暖港）布局高阶港口与贸易中心。</li>
</ul>
"""
        },
        "quick_links": [
            ("54 种商品基准价与威望系数表", "ledgers.html#goods"),
            ("外交条约贸易特权/免税条款表", "ledgers.html#treaty_articles"),
        ],
    },
    {
        "id": "ch04",
        "num": "04",
        "slug": "ch04-buildings-finance.html",
        "pillar": "economy",
        "title": "建筑投资、所有权、公司与财政金融",
        "en": "Buildings, Ownership, Investment Pool, Companies & National Finance",
        "subtitle": "解析庄园/金融区/公司总部所有权体系、投资池再投资与私有化/国有化成本（250/500 每建造点）、公司繁荣度 100/75 开关、规模经济与信用上限/破产红线。",
        "engine": "建筑净利 → 现金储备(25%–50%存入) + 投资池再投资 + 股东分红 → 自主投资 AI 建新厂或以 £250/点 私有化国营厂 → 拉升 GDP、扩充国债信用上限与金库上限。",
        "upstream": [
            ("商品价与工资", "ch02-wages-hiring.html", "决定建筑利润率、现金储备充盈速度与公司生产率"),
            ("经济体制法律", "ch05-politics-laws.html", "自由放任/干预/计划经济决定私建份额、国有化权限与投资效率"),
        ],
        "downstream": [
            ("人群分红与政治力量", "ch01-pop-ledger.html", "所有权决定利润流向地主(庄园)、实业家(金融区)还是工人(合作社)"),
            ("国家威望与列强排名", "ch08-blocs-plays.html", "每 100 万 GDP 提供 3 点威望（属国 GDP 提供 1.5 点）"),
        ],
        "sections": [
            {
                "id": "ownership-privatization",
                "title": "4.1 所有权体系、私有化/国有化造价与激进度惩罚",
                "en": "Ownership Buildings, Privatization & Nationalization Math",
                "html": """
<p>1.7–1.15.3 中，每级建筑都有明确的所有者：国营、自营、庄园（贵族）、金融区（资本家）、公司总部（资本家/公司）、或外国庄园/金融区/公司。</p>
<ul>
  <li><strong>私有化单价</strong>：<code>PRIVATIZATION_PER_LEVEL_COST = £250 × 建筑建造点数</code>（下限 100 建造点）。若授予某公司行业垄断权，该公司买厂享受 <code>×0.2</code>（二折！）；若禁止非公司私有化，再叠乘 <code>×0.1</code>（最低 0.02 折，几乎白送公司吃下全国产业）。</li>
  <li><strong>国有化单价</strong>：<code>NATIONALIZATION_PER_LEVEL_COST = £500 × 建筑建造点数</code>（私有化价格的 2 倍）。</li>
  <li><strong>无偿国有化的巨大代价</strong>：不给补偿金直接没收（<code>NATIONALIZE_BUILDING_NO_COMPENSATION_IMPACT_MULT = 3.0</code>）会让激进度与外交关系惩罚<strong>全部翻三倍</strong>！国有化外国政府资产每级扣 <code>-2</code> 关系（无偿 -6），外国 Pop 资产每级扣 <code>-1</code> 关系（无偿 -3）。</li>
  <li><strong>自给建筑再投资惩罚</strong>：庄园若主要持有自给农，其再投资池贡献乘以 <code>1 - 0.5 × 自给农持股占比</code>（<code>REINVESTMENT_SUBSISTENCE_FRACTION_REDUCTION = 0.5</code>），这就是为什么必须尽快拆掉自给农才能释放私建爆发力。</li>
</ul>
"""
            },
            {
                "id": "companies-prosperity",
                "title": "4.2 公司系统、区域总部与繁荣度 (100 激活 / 75 失活)",
                "en": "Companies, Regional HQs, Monopolies & Prosperity Math",
                "html": """
<ul>
  <li><strong>建司与区域总部门槛</strong>：每座总部至少需 <code>COMPANY_MINIMUM_LEVELS_PER_HQ = 5</code> 级对应建筑；获颁投资特许权后基础给 <code>1</code> 个区域总部，此后每多持 <code>50</code> 级建筑多给 1 个区域总部（<code>LEVELS_PER_REGIONAL_HQ = 50</code>）。建司冷却 60 个月，解散后 48 个月才能重建。</li>
  <li><strong>公司繁荣度目标值</strong>：
    <div class="formula-box">目标繁荣度 = min(50 × 公司相对全球平均生产率, 100) + min(1 × 满编建筑级数, 50) + clamp(0.1 × 高管声望, 0, 10)</div>
    繁荣度达到 <strong>100</strong> 激活强力全国繁荣奖励（与威望商品产出），一旦跌破 <strong>75</strong> 才会失活（25 点滞回缓冲）。每周增长速度 <code>0.2 + min(0.04 × 级数, 0.8)</code>，即大公司最快每周 +1.0 点。</li>
  <li><strong>公司垄断权与特许权</strong>：全国最多 <code>5</code> 个国家垄断，每个垄断/特许权消耗 <code>100</code> 权威力；创建垄断会立刻与所有在本国拥有投资权的国家掉 <code>-10</code> 关系！</li>
</ul>
"""
            },
            {
                "id": "credit-bankruptcy",
                "title": "4.3 信用上限、金库上限与破产机制",
                "en": "Credit Limit, Gold Reserves & Bankruptcy",
                "html": """
<ul>
  <li><strong>国家信用上限（国债红线）</strong>：<code>信用上限 = £100,000 + 0.5 × 年GDP + 全国所有建筑当前现金储备之和</code>。<em>实用技巧：私有化把国营厂卖给金融区不仅给国库回血，由于建筑现金储备依然算入信用上限，因此“赤字印钱→建厂→卖给资本家回笼现金”能滚出极高工业增速！</em></li>
  <li><strong>金库上限</strong>：<code>max(£1,000, 0.2 × 年GDP)</code>，超额存金将遭遇剧烈边际衰减，白白浪费资金，大国应保持略负赤字或接近 0 结余而非爆金库。</li>
  <li><strong>违约与破产</strong>：债务超过信用上限进入违约（Default），第一天立刻 -10% 吞吐，365 天线性恶化至满额惩罚。宣告破产后，<strong>所有人群立刻 10% 激进化</strong>（持股人群每股再额外 +5%），破产负面修正需整整 <strong>10 年</strong>（<code>DECLARE_BANKRUPTCY_PENALTY_DURATION_YEARS = 10</code>）才完全衰减完。</li>
</ul>
"""
            },
        ],
        "redlines": [
            ("£250 / £500", "私有化 / 国有化单价", "每建造点私有化 £250（公司垄断二折），国有化 £500，无偿没收惩罚 ×3。"),
            ("100 / 75", "公司繁荣度滞回线", "满 100 激活全国繁荣奖励与威望商品，跌破 75 失活。"),
            ("0.2× / 0.5× GDP", "金库上限 / 基础信用", "金库上限为 20% 年 GDP；信用上限 = 10万 + 50% 年 GDP + 建筑储备。"),
            ("10 年", "破产惩罚衰减期", "破产立刻激进化全员 10%+，惩罚需 10 年衰减；AI 违约满 30 天自动破产。"),
        ],
        "discussion": {
            "title": "投资与公司机制实战要点",
            "html": """
<ul>
  <li><strong>Q：为什么自由放任(Laissez-Faire)往往是中后期滚雪球最强经济法？</strong><br>A：不仅提供额外免费公司槽位、压低国债利率，更重要的是强制自动私有化让投资池持续把现金转化为国库资金，同时建筑 100% 归金融区/公司持有，避免自给农与低效国营吞噬规模经济与再投资。</li>
  <li><strong>Q：建筑现金储备什么时候会抽走利润？</strong><br>A：高回报（ROI≥25%）建筑力争 26 周存满储备，中回报（15%）52 周，低回报（5%）78 周，期间每周抽走 <code>25%–50%</code> 利润存储备（所有权建筑仅抽 <code>12.5%–25%</code>），存满后利润 100% 流入再投资与分红。</li>
</ul>
"""
        },
        "quick_links": [
            ("231 家公司与繁荣奖励全表", "ledgers.html#company_types"),
            ("122 种建筑建造点与 PM 表", "ledgers.html#buildings"),
        ],
    },
    {
        "id": "ch05",
        "num": "05",
        "slug": "ch05-politics-laws.html",
        "pillar": "politics",
        "title": "利益集团、政治运动、立法与合法性",
        "en": "Interest Groups, Political Movements, Law Enactment & Legitimacy",
        "subtitle": "厘清 1.8–1.15.3 全新政治生态：利益集团强权(20%)/边缘化(5%)滞回线、政治运动三元支持度(34%/33%/33%)与激进内战红线(75%/100%)、立法三阶段检定与条约立法承诺加成。",
        "engine": "Pop财富/投票权 → 利益集团影响力(Clout) & 政治运动支持度 → 政府组合合法性 → 驱动立法三阶段检定(通过/推进/辩论/停滞)与内战进度条。",
        "upstream": [
            ("人口财富与识字率", "ch01-pop-ledger.html", "财富查 buy_packages 给政治力量；识字率提升政治参与度"),
            ("人物意识形态", "ch06-character-ideology.html", "IG 领袖个人意识形态直接覆写/叠加该集团对法律的赞成反对立场"),
        ],
        "downstream": [
            ("人物意识形态生成", "ch06-character-ideology.html#movement-pressure", "政治运动对 IG 施加的压力按 ×1000 核爆级权重改写下任领袖意识形态"),
            ("外交游说与条约", "ch07-treaties.html", "亲/反外游说团直接改变条约影响力成本(±50%)与接受度(±15)"),
        ],
        "sections": [
            {
                "id": "ig-thresholds",
                "title": "5.1 利益集团强权 (20%)、边缘化 (5%) 与满意度模型",
                "en": "IG Clout Thresholds, Traits & Approval Math",
                "html": """
<ul>
  <li><strong>强权集团 (Powerful)</strong>：影响力 <code>&gt; 20%</code> 晋升强权（掉到 <code>&lt; 18%</code> 才失去强权），所有集团特质效果 <strong>翻倍 (+100%)</strong>！但若强权集团在野，固定 <code>-1</code> 满意度。</li>
  <li><strong>边缘化集团 (Marginalized)</strong>：不在政府中且影响力 <code>&lt; 5%</code> 沦为边缘（升到 <code>&gt; 5%</code> 解除；已有地位者掉破 <code>4%</code> 才边缘化）。边缘集团特质效果减半（<code>-50%</code>），无法入阁。例外：若受超过 <code>3%</code> 总人口支持，仍可加入政党脱边缘。</li>
  <li><strong>满意度区间 [-20, +20]</strong>：
    <ul>
      <li>现行法律总评上限被锁在 <code>[-5, +5]</code>（赞成/反对 ±1，强烈 ±2）；</li>
      <li>效忠者占比满 100% 时 <code>+15</code>，激进者占比满 100% 时 <code>-15</code>；</li>
      <li>刚改法的记忆持续 <strong>60 个月（5 年）</strong>：普通改法 ±5，剧烈改法（立场差≥2）±10，极端改法（立场差≥3）±20；</li>
      <li>特质激活线：<code>+5</code> 开心、<code>+10</code> 效忠、<code>-5</code> 不满、<code>-10</code> 愤怒（且有 <code>2 点</code> 粘性缓冲防止反复横跳）。</li>
    </ul>
  </li>
</ul>
"""
            },
            {
                "id": "movements-civilwar",
                "title": "5.2 政治运动三元支持度、激进红线与内战触发",
                "en": "Political Movements Support, Radicalism & Civil War",
                "html": """
<p>1.8+ 至 1.15.3 的政治运动完全取代了旧版“临时立法请愿运动”，成为常驻政治实体：</p>
<ul>
  <li><strong>总支持度三元加权</strong>：<code>总支持度 = 0.34 × 人口支持 + 0.33 × 军事支持 + 0.33 × 财富支持</code>。创建默认最低支持度 <code>2.5%</code>，维持线 <code>1.0%</code>（新建后有 12 个月保护期不会解散）。</li>
  <li><strong>对 IG 的“施压（Influencing）”机制</strong>：当某运动获得了某 IG 内部 <code>≥ 10%</code> 的影响力支持（已有施压时享 <code>1.25×</code> 粘性），该运动即成为该 IG 的施压运动（每个 IG 最多受 <code>3</code> 个运动施压），<strong>这正是操控人物意识形态的核心抓手（详见第六章）</strong>！</li>
  <li><strong>激进红线</strong>：
    <ul>
      <li><code>≥ 25%</code>（煽动）：开始影响立法通过/停滞概率，且立法期间不会掉破 25%；</li>
      <li><code>≥ 50%</code>（抗议）：每月将 <code>0.5%–2.5%</code> 支持者转化为激进分子，并开始叠加州顽固度（Obstinance，上限 20%）；</li>
      <li><code>≥ 75%</code>（好战）：开始蓄积内战进度条（每 8 周检查一次，单次上限 +25%）；</li>
      <li><code>= 100%</code>：内战爆发！</li>
    </ul>
  </li>
</ul>
"""
            },
            {
                "id": "law-enactment",
                "title": "5.3 立法三阶段检定、停滞倍率与条约立法承诺",
                "en": "Law Enactment Checkpoints, Stall Multipliers & Treaty Law Commitments",
                "html": """
<p>任何法律通过需连续完成 <code>LAW_ENACTMENT_MAX_PHASES = 3</code> 个阶段，每阶段基础周期 <code>100 天</code>（最低 1 天，速度系数下限 0.1）。</p>
<ul>
  <li><strong>通过率 (Success)</strong> = 在朝支持该法 IG 总影响力 + 支持该法且激进度 ≥25% 的政治运动支持度（×1.0） + <strong>外交条约立法承诺加成</strong>（<code>+5% × 对方列强等级差</code>，见 <code>LAW_ENACTMENT_LAW_COMMITMENT_EFFECT = 0.05</code>）。</li>
  <li><strong>推进率 (Advance)</strong>：基础推进率 = <code>2 × 通过率</code>（阶段 1→2→3 靠推进和通过共同驱动）。</li>
  <li><strong>停滞率 (Stall)</strong> = 反对该法的<strong>全朝野 IG 影响力</strong> × 态度倍率（<strong>中立 ×0.5、不满 ×1.0、愤怒 ×1.5</strong>） + 反对该法的激进政治运动支持度（×1.0）。<em>关键技巧：把反对派 IG 哄到“开心 (+5)”以上，或至少保持中立而非愤怒，能直接把停滞率砍掉三分之二！</em></li>
  <li><strong>失败冷却</strong>：立法失败或经过至少一次检定后手动取消，该法进入 <code>730 天（2 年）</code> 冷却期。</li>
  <li><strong>合法性与执政惩罚</strong>：政府内每多塞一个超出上限的集团/政党，固定扣 <code>-20 合法性</code>；意识形态分歧度乘以 <code>2.5</code> 扣减合法性。选后 <code>6 个月</code> 内改组政府免费；平时踢出执政 IG 会立刻激进化该 IG 支持者的 <code>25%</code>。</li>
</ul>
"""
            },
        ],
        "redlines": [
            ("20% / 5%", "强权 / 边缘化线", "Clout >20% 特质翻倍(+100%)；<5% 边缘化且特质减半(-50%)。"),
            ("25% / 75% / 100%", "政治运动激进三线", "25% 影响立法，50% 月产激进，75% 蓄内战条，100% 爆发内战。"),
            ("0.5× / 1.0× / 1.5×", "反对派停滞倍率", "反对 IG 在中立/不满/愤怒下的停滞权重翻三倍，安抚反对派极关键。"),
            ("730 天 / 25%", "立法冷却与踢阁代价", "中止/失败冷却 2 年；非选后免费期踢出执政 IG 激进化 25% 支持者。"),
        ],
        "discussion": {
            "title": "立法与控政实战技巧",
            "html": """
<ul>
  <li><strong>Q：如何利用 1.9–1.15.3 的外交条约“强行拉高”高难度变法成功率？</strong><br>A：与比自己高几个阶位的列强签订含 <strong>立法承诺 (Law Commitment)</strong> 条款的条约（比如弱国让列强要求自己推行自由放任/自由贸易），每高 1 级列强位阶直接给该法 <code>+5%</code> 初始通过率！既能拿满外交意愿分换钱/换保护，又能白嫖变法成功率。</li>
  <li><strong>Q：为什么改法中途突然卡死 3 次停滞？</strong><br>A：通常是某在野强权 IG 在改法瞬间因法律立场差 ≥2 掉了 -10 满意度，从“中立 (×0.5)”跌进“愤怒 (×1.5)”，瞬间把停滞率乘以 3 倍。动刀前先减税/给特权/提工资把该 IG 垫高到 +5 以上即可规避。</li>
</ul>
"""
        },
        "quick_links": [
            ("148 条法律与进步度全表", "ledgers.html#laws"),
            ("8 大利益集团与 41 政治运动表", "ledgers.html#interest_groups"),
            ("人物意识形态生成概率详解", "ch06-character-ideology.html"),
        ],
    },
]
