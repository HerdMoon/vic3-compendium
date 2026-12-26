# -*- coding: utf-8 -*-
"""
Build data/econ_model.json for 《维多利亚 3 · 建筑闭环与名贵商品评测》 (1.15.3 Ivan-Chai).
Combines 鲲鹏鸭 & 菜鸡仓鼠轮 Leontief closed-loop model + 1.15.3 raw game data.
"""
import json, os

SCRATCH = r"C:\Users\seepath\.gemini\antigravity\brain\c1d1171b-9d88-4166-97d6-35a92173661a\scratch"
PROJ = r"C:\Users\seepath\.gemini\antigravity\scratch\vic3-compendium"

econ_raw = json.load(open(os.path.join(SCRATCH, "vic3_1153_econ_data.json"), encoding="utf-8"))
model_res = json.load(open(os.path.join(SCRATCH, "vic3_1153_model_results.json"), encoding="utf-8"))

# Tier mapping for 61 building chains (1.15.3 re-evaluation)
def building_tier(r):
    lbl = r["label"]
    bid = r["bid"]
    if bid in ("building_oil_rig", "building_sulfur_mine", "building_gold_mine", "building_iron_mine", "building_lead_mine", "building_copper_mine", "building_coal_mine", "building_logging_camp", "building_fishing_wharf", "building_whaling_station", "building_rubber_plantation"):
        return "资源建筑"
    if any(k in lbl for k in ("武器厂", "玻璃厂·骨瓷", "玻璃厂·纯玻璃", "汽车 (大规模", "工艺装备工坊·机械", "动力机械厂·柴油")):
        return "夯 (T0)"
    if any(k in lbl for k in ("食品厂", "烟草种植园", "炸药厂", "火炮铸造厂", "港口", "家具厂·高档", "汽车+飞机", "汽车+坦克", "发电厂·燃油", "铁路·内燃")):
        return "顶级 (T1)"
    if any(k in lbl for k in ("炼钢厂", "肥料厂", "纺织厂·高档", "化学合成厂", "造船厂", "造纸厂", "鸦片种植园", "发电厂·燃煤", "铁路·电力", "动力机械厂·电力", "工艺装备工坊·钢工具")):
        return "人上人 (T2)"
    if any(k in lbl for k in ("弹药厂", "葡萄园", "咖啡种植园", "糖料种植园", "畜牧场", "小麦农场", "黑麦农场", "家具厂·纯家具", "纺织厂·纯衣物")):
        return "NPC (T3)"
    return "拉完了 (T4)"

# Build unified building rows combining late_kpy, base_1x, and oilfree
m_1x = {r["label"]: r for r in model_res["buildings_1x"]}
m_of = {r["label"]: r for r in model_res["buildings_oilfree"]}

building_rows = []
for r in sorted(model_res["buildings_kpy"], key=lambda x: -x["cl_pc_gdp"]):
    r1 = m_1x[r["label"]]
    ro = m_of[r["label"]]
    building_rows.append({
        "label": r["label"],
        "bid": r["bid"],
        "main_good": r["main_good"],
        "tier": building_tier(r),
        "cost_c": int(r["cost_c"]),
        "wf": int(r["wf"]),
        "cl_gdp": r["cl_pc_gdp"],
        "cl_gdp_1x": r1["cl_pc_gdp"],
        "cl_gdp_oilfree": ro["cl_pc_gdp"],
        "direct_gdp": r["direct_pc_gdp"],
        "roi_100c": int(round(r["base_va_per_100c_yr"])),
        "res": r["res_per_10k"],
        "oil_of": ro["res_per_10k"]["oil"],
        "copper_of": ro["res_per_10k"]["copper"],
    })

# Prestige Goods 41 categories tiering & commentary (1.15.3 re-evaluation)
PG_TIERS = {
    "engines": ("夯 (T0)", "全游戏覆盖最广(33建筑)，直给油井+13.3%、橡胶园+13.3%、铁路+13~15%吞吐，解封硬上限第一神格。", "夯 → 夯"),
    "tools": ("夯 (T0)", "覆盖35种建筑（全游戏第一），从铁框一路用到电焊与全六大矿山，全周期万能母机。", "夯 → 夯"),
    "glass": ("夯 (T0)", "唯一投入+消费双料神格：钢框建造+5.9%、电焊+4.0%，家用物品组Δ=+23.8狂牛家具与纸张。", "夯 → 夯"),
    "steel": ("夯 (T0)", "钢框建造+9.3%、电焊+7.2%、工具+12.2%、电发+11.3%；1.15住友兼管铜矿+精炼钢堪称版本之子。", "夯 → 夯"),
    "explosives": ("夯 (T0)", "自身闭环78.0且零铅零胶，直给含1.15新增铜矿在内的全部6大矿山+6.6%~8%吞吐与建造加成。", "夯 → 夯"),
    "small_arms": ("顶级 (T1)", "1.15非资源闭环人均第一(97.5)！休闲组Δ=+42.6狂吸艺术品/服务高富消费，兼顾陆军战力。", "顶级 → 顶级"),
    "automobiles": ("顶级 (T1)", "自由流动(+11.9)与休闲(+31.9)双消费巨兽，自带汽车厂强力吞吐；仅因启动晚且吃橡胶(0.41)与油(0.36)居T1。", "顶级 → 顶级"),
    "groceries": ("顶级 (T1)", "横跨基础食品(+9.6)与高档食品(+12.3)两大全民刚需组，1.15新增万字酱油与合作社黄油更易普及。", "顶级 → 顶级"),
    "oil": ("顶级 (T1)", "闭环人均105.3全游戏第一，覆盖31种后期建筑且供暖Δ=+36.8；仅受巴库地域与公司槽竞争限制。", "顶级 → 顶级"),
    "iron": ("顶级 (T1)", "炼钢厂+12.7%、铁框建造+11.1%、肥料+6.0%；1.15新增俄罗斯铁显著扩大可用范围。", "顶级 → 顶级"),
    "porcelain": ("顶级 (T1)", "闭环人均高达88.8！高档物品组Δ=+31.2屠杀丝绸与无线电；与波希米亚水晶同厂竞争但单品极强。", "NPC/顶级争议 → 顶级"),
    "tobacco": ("人上人 (T2)", "1.15最大农业黑马！电动卷烟机使闭环飙至69.5，麻醉品(+12.4)与兴奋剂(+24.8)双组乱杀茶/糖/酒。", "人上人 → 人上人(强升)"),
    "merchant_marine": ("人上人 (T2)", "闭环人均89.8，贸易中心唯一投入品吃满+20%吞吐！大经济闭环无用，但外贸流/贸易国直接封神。", "NPC → 人上人(外贸T0)"),
    "aeroplanes": ("人上人 (T2)", "1.15.3全新名贵(西科斯基飞机)：休闲组Δ=+17.8碾压艺术品与无线电+空军战力，但略摊薄汽车产能。", "1.15新增 → 人上人"),
    "luxury_furniture": ("人上人 (T2)", "闭环65.6且零铅低胶，高档物品组稳健正牛(+1.4)，林业大国优选。", "人上人 → 人上人"),
    "luxury_clothes": ("人上人 (T2)", "闭环62.5，高档物品中坚（需配合成尼龙而非天然丝绸）。", "人上人 → 人上人"),
    "sulfur": ("人上人 (T2)", "闭环人均101.0矿业第二，化肥+10.0%、合成染料+10.5%、炸药+7.1%，仅受西西里地域约束。", "NPC → 人上人"),
    "paper": ("人上人 (T2)", "大学与行政唯一+20%吞吐神技（1.15新增和纸）；但家用物品组负牛玻璃(-15.2)，属功能特化装。", "NPC → 人上人(科研行政专精)"),
    "hardwood": ("NPC (T3)", "高档家具+6.6%、武器+2.5%，覆盖面较窄。", "NPC → NPC"),
    "fertilizer": ("NPC (T3)", "农田+15~16%吞吐，但主粮农田本身非高产核心。", "NPC → NPC"),
    "dye": ("NPC (T3)", "纺织+5%、造纸+4%，投入占比偏低。", "NPC → NPC"),
    "grain": ("NPC (T3)", "基础食品轻度负牛(-3.8)，仅靠食品厂+5%抵消。", "NPC → NPC"),
    "sugar": ("NPC (T3)", "1.15离心分晶机救活糖园至46.9，食品厂+4.5~6.5%，但兴奋剂(-4.3)偏弱。", "人上人 → NPC"),
    "artillery": ("NPC (T3)", "闭环87.8极高但无民用消费与工业下游，纯陆战军事装。", "NPC → NPC"),
    "steamers": ("NPC (T3)", "港口+9.3%、渔业+5.7%、休闲+12.0，实用但冷门。", "NPC → NPC"),
    "ironclads": ("NPC (T3)", "1.15移除了军用造船厂，阿姆斯特朗船脱离常规民用工厂体系，仅剩海军战力。", "NPC → NPC(已改制)"),
    "fish": ("NPC (T3)", "基础食品Δ=+12.2表现不错，但总供给受渔场上限约束且被加工食品挤压。", "NPC → NPC"),
    "clothes": ("NPC (T3)", "简朴衣物+15.9，但中后期高SoL后迅速退场，标准衣物组无竞品可牛。", "NPC → NPC"),
    "wine": ("NPC (T3)", "高档饮品+10.6但麻醉品-7.5，正负基本抵消。", "NPC → NPC"),
    "coffee": ("NPC (T3)", "1.15新PM提升至47.3，高档饮品+3.1/兴奋剂-3.7基本中性。", "NPC → NPC"),
    "liquor": ("NPC (T3)", "麻醉品组-8.6被烟草压制，纯附带产出。", "NPC → NPC"),
    "opium": ("NPC (T3)", "闭环60.5不差，但消费组几乎中性，主要靠公司附带收益。", "NPC → NPC"),
    "tea": ("NPC (T3)", "高档饮品-9.7、兴奋剂-13.9已逼近负面，仅在历史强力公司白送时接受。", "NPC → NPC(偏弱)"),
    "telephones": ("拉完了 (T4)", "1.15头号毒王！通讯组Δ=-29.0(1电话顶2.33运力)，还狂吞0.54橡胶+0.17铜！", "拉 → 拉完了"),
    "radios": ("拉完了 (T4)", "高档物品-16.4、休闲-7.0，1.15改吃0.43橡胶+0.17铜+50电，全面拖垮上限。", "拉 → 拉完了"),
    "silk": ("拉完了 (T4)", "《丝绸削弱了我们的经济》永恒反派：高档物品组Δ=-23.9，把瓷器/高档家具消费牛给低效丝绸。", "拉 → 拉完了"),
    "fine_art": ("拉完了 (T4)", "休闲组Δ=-35.2吸走轻武器/汽车/飞机消费（注：大战略游戏在1.13研讨会排唯一真神纯属P社玩梗！）。", "玩梗真神 → 实际拉完了"),
    "fruit": ("拉完了 (T4)", "基础食品-18.3、高档食品-17.6，双食品组精准爆破加工食品。", "拉 → 拉完了"),
    "fabric": ("拉完了 (T4)", "供暖-51.8、简朴衣物-15.9，强化棉花种植园吸人黑洞。", "NPC/拉 → 拉完了"),
    "furniture": ("拉完了 (T4)", "家用物品组Δ=-13.6，把83.2的玻璃消费倒牛回60.8普通家具。", "拉 → 拉完了"),
    "meat": ("拉完了 (T4)", "双食品组(-1.2/-1.0)把加工食品消费倒牛回低效畜牧场。", "拉 → 拉完了"),
}

pg_rows = []
for p in model_res["prestige_summary"]:
    bg = p["base_good"]
    tier, reason, trend = PG_TIERS.get(bg, ("NPC (T3)", "常规名贵", "—"))
    pg_rows.append({
        "base_good": bg,
        "zh": p["zh"],
        "category": p["category"],
        "price": int(p["price"]),
        "tier": tier,
        "cl_gdp": p["cl_pc_gdp"],
        "down_count": p["input_consumers_count"],
        "top_down": [f"{x[0]} (+{x[2]:.1f}%)" for x in p["top_input_consumers"][:4]],
        "hijack": [f"{x[0]} {x[3]:+.1f}" for x in p["consumer_hijack"]],
        "variants": [v["zh"] for v in p["prestige_variants"]],
        "companies": sorted({c for v in p["prestige_variants"] for c in v["companies"]})[:6],
        "reason": reason,
        "trend": trend,
    })

tier_order = {"夯 (T0)": 0, "顶级 (T1)": 1, "人上人 (T2)": 2, "NPC (T3)": 3, "拉完了 (T4)": 4}
pg_rows.sort(key=lambda x: (tier_order.get(x["tier"], 9), -x["cl_gdp"]))

# Pop need substitution summary
goods = econ_raw["goods"]
pop_needs = econ_raw["pop_needs"]
good_gdp_map = {p["base_good"]: p["cl_pc_gdp"] for p in model_res["prestige_summary"]}
# Add non-prestige goods (wood, coal, electricity, transportation, services, rubber, lead, copper, clippers)
extra_gdp = {
    "wood": 61.0, "coal": 70.3, "electricity": 72.3, "transportation": 75.0,
    "services": 21.7, "clippers": 69.1, "rubber": 31.8, "lead": 72.7, "copper": 72.7
}
good_gdp_map.update(extra_gdp)

need_groups = []
for nid, nd in pop_needs.items():
    ents = nd["entries"]
    if len(ents) <= 1:
        continue
    items = []
    for e in sorted(ents, key=lambda x: -good_gdp_map.get(x["goods"], 40.0)):
        g = e["goods"]
        gg = good_gdp_map.get(g, 40.0)
        other_w = sum(x["weight"] for x in ents if x["goods"] != g)
        other_avg = sum(x["weight"] * good_gdp_map.get(x["goods"], 40.0) for x in ents if x["goods"] != g) / other_w if other_w else gg
        items.append({
            "good": g,
            "zh": goods[g]["zh"],
            "price": int(goods[g]["cost"]),
            "weight": e["weight"],
            "max_share": e["max_supply_share"],
            "cl_gdp": round(gg, 1),
            "delta": round(gg - other_avg, 1),
        })
    need_groups.append({
        "id": nid,
        "zh": nd["zh"],
        "best": items[0]["zh"] + f" ({items[0]['delta']:+.1f})",
        "worst": items[-1]["zh"] + f" ({items[-1]['delta']:+.1f})",
        "items": items,
    })

out = {
    "meta": {
        "version": "1.15.3 (Ivan-Chai)",
        "sources": [
            "鲲鹏鸭 BV1JigWzGE5C《大经济模型》 / BV1MH9FB2Eqj《全产业建筑从夯到拉》 / BV1ZpKazEEHC《公司》 / BV1syJZzTEMu《1.98名贵》",
            "菜鸡仓鼠轮 × 鲲鹏鸭《V3研讨会》生产方式详解(资源/农业/工业) & 名贵商品(上/中/下)",
            "Victoria 3 1.15.3 本地脚本直采与列昂惕夫投入产出矩阵全量重算",
        ],
        "defines_1153": {
            "PRESTIGE_GOODS_INPUT_THROUGHPUT_BONUS": 0.2,
            "DEFAULT_PRESTIGE_GOODS_DEMAND_INCREASE": 0.5,
            "OBSESSION_SPAWN_CHANCE_PRESTIGE_GOODS_MULT": 4.0,
            "PRESTIGE_GOOD_SOL_MAX_BONUS": 0.2,
            "TRADE_CENTER_ADVANTAGE_MARKET_PRESTIGE_GOOD_FACTOR": 100,
        },
    },
    "buildings": building_rows,
    "prestige_goods": pg_rows,
    "need_groups": need_groups,
}

dst = os.path.join(PROJ, "data", "econ_model.json")
with open(dst, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print(f"Wrote {dst}: {len(building_rows)} building chains, {len(pg_rows)} prestige categories, {len(need_groups)} need groups")
