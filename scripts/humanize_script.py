# -*- coding: utf-8 -*-
"""
Recursive AST-based Natural Chinese Humanizer for Victoria 3 1.15.3 Triggers & Effects.
Translates Paradox Clausewitz blocks (custom_tooltip, add_modifier, trigger_event, NOT/OR/AND,
scopes, laws, techs, IGs, relations, loyalists/radicals, random_list, etc.) into readable Chinese bullets.
"""
import re


OP_ZH = {
    "=": "为",
    "?=": "为",
    "!=": "不为",
    ">": "大于",
    ">=": "≥",
    "<": "小于",
    "<=": "≤",
}

SCOPE_PREFIX_ZH = {
    "owner": "所属国家",
    "root": "本国",
    "prev": "上层对象",
    "this": "当前对象",
    "capital": "首都州",
    "overlord": "宗主国",
    "top_overlord": "最高宗主国",
    "ruler": "国家元首",
    "heir": "继承人",
    "market": "本国市场",
    "market_capital": "市场首都",
    "power_bloc": "所属国家集团",
    "interest_group": "所属利益集团",
    "state": "所在州",
    "state_region": "所在州区",
    "religion": "宗教",
    "culture": "文化",
    "controller": "控制国",
    "company": "公司",
    "leader": "集团领袖",
}

ITERATOR_ZH = {
    "any_scope_state": "本国任意州满足",
    "every_scope_state": "本国每个州",
    "random_scope_state": "随机一个本国州",
    "ordered_scope_state": "按序选取本国州",
    "any_state": "全球任意州满足",
    "every_state": "全球每个州",
    "any_scope_building": "本国任意建筑满足",
    "every_scope_building": "本国每个建筑",
    "any_interest_group": "本国任意利益集团满足",
    "every_interest_group": "本国每个利益集团",
    "random_interest_group": "随机利益集团",
    "ordered_interest_group": "按序选取利益集团",
    "any_scope_character": "本国任意人物满足",
    "every_scope_character": "本国每个人物",
    "random_scope_character": "随机人物",
    "any_political_movement": "本国任意政治运动满足",
    "every_political_movement": "本国每个政治运动",
    "random_political_movement": "随机政治运动",
    "any_country": "任意国家满足",
    "every_country": "每个国家",
    "random_country": "随机国家",
    "any_neighbouring_state": "任意邻接州满足",
    "every_neighbouring_state": "每个邻接州",
    "random_neighbouring_state": "随机邻接州",
    "any_subject_or_below": "任意属国满足",
    "every_subject_or_below": "每个属国",
    "any_direct_subject": "任意直属国满足",
    "any_scope_pop": "本国任意人群满足",
    "every_scope_pop": "本国每个人群",
    "any_scope_treaty": "任意生效条约满足",
    "any_diplomatic_play": "任意外交博弈满足",
    "any_rival_country": "任意宿敌满足",
    "any_scope_ally": "任意盟友满足",
    "any_primary_culture": "任意主流文化满足",
    "any_scope_culture": "任意文化满足",
    "any_scope_war": "任意进行中的战争满足",
    "any_strategic_region": "任意战略区满足",
}

STRATA_ZH = {
    "lower": "底层人群",
    "middle": "中层人群",
    "upper": "上层人群",
    "poor": "底层人群",
    "rich": "上层人群",
}

RANK_ZH = {
    "great_power": "列强",
    "major_power": "主要强权",
    "minor_power": "次要强权",
    "insignificant_power": "微弱势力",
    "unrecognized_major_power": "未受认可主要强权",
    "unrecognized_regional_power": "未受认可区域强权",
    "unrecognized_power": "未受认可国家",
    "decentralized_power": "分散政权",
}

REL_THRESH_ZH = {
    "hostile": "敌对(-80)",
    "cold": "冷淡(-50)",
    "poor": "恶劣(-20)",
    "neutral": "中立(0)",
    "cordial": "亲善(+20)",
    "amicable": "友好(+50)",
    "friendly": "亲密(+80)",
}

INFAMY_THRESH_ZH = {
    "infamous": "臭名昭著(25)",
    "notorious": "声名狼藉(50)",
    "pariah": "众矢之的(100)",
}

VAR_LEVEL_ZH = {
    "very_small_radicals": "极少量(约2%)",
    "small_radicals": "少量(约5%)",
    "medium_radicals": "中等(约10%)",
    "large_radicals": "大量(约20%)",
    "very_large_radicals": "极大量(约30%)",
    "very_small_loyalists": "极少量(约2%)",
    "small_loyalists": "少量(约5%)",
    "medium_loyalists": "中等(约10%)",
    "large_loyalists": "大量(约20%)",
    "very_large_loyalists": "极大量(约30%)",
    "very_small_radicals_value": "极少量(约2%)",
    "small_radicals_value": "少量(约5%)",
    "medium_radicals_value": "中等(约10%)",
    "large_radicals_value": "大量(约20%)",
    "very_large_radicals_value": "极大量(约30%)",
    "huge_radicals": "巨量(约40%)",
    "huge_loyalists": "巨量(约40%)",
    "massive_radicals": "海量化(约50%)",
    "massive_loyalists": "海量化(约50%)",
}

MOD_TIME_ZH = {
    "very_short_modifier_time": "1年(12月)",
    "short_modifier_time": "2年(24月)",
    "normal_modifier_time": "5年(60月)",
    "long_modifier_time": "10年(120月)",
    "very_long_modifier_time": "20年(240月)",
    "stupidly_long_modifier_time": "50年(600月)",
    "permanent_modifier_time": "永久",
}


class Vic3Humanizer:
    def __init__(self, loc_zh, clean_fn, parse_items_fn, block_dict_fn, static_mods=None, je_titles=None, ev_titles=None):
        self.loc = loc_zh
        self.clean = clean_fn
        self.parse_items = parse_items_fn
        self.block_dict = block_dict_fn
        self.static_mods = static_mods or {}   # mod_id -> "威望 +25、改善关系速度 +10%"
        self.je_titles = je_titles or {}       # je_id -> zh title
        self.ev_titles = ev_titles or {}       # ev_id -> zh title

    def loc_name(self, key, fallback=None):
        if not key:
            return fallback or ""
        raw = self.loc.get(key)
        if raw:
            txt = self.clean(raw, self.loc)
            if txt:
                return txt
        return fallback if fallback is not None else key

    def fmt_token(self, tok):
        """Translate a typed reference like law_type:law_x, c:GBR, ig:ig_landowners, s:STATE_X, cu:han, etc."""
        if not tok:
            return ""
        t = str(tok).strip().strip('"')
        if t.lower() in SCOPE_PREFIX_ZH:
            return SCOPE_PREFIX_ZH[t.lower()]
        if t.startswith("region_state:"):
            tag = t[13:]
            return f"【{self.loc_name(tag)}({tag})】在该州区的领地"
        if t.startswith("p:"):
            return "指定省份"
        if t == "state.owner":
            return "该州所属国"
        if t == "owner.civil_war_origin_country":
            return "内战母国"
        if t.startswith("law_type:"):
            return f"【{self.loc_name(t[9:])}】"
        if t.startswith("c:"):
            tag = t[2:].split(".")[0]
            rest = t[2 + len(tag):]
            name = f"【{self.loc_name(tag)}({tag})】"
            return name if not rest else f"{name}{rest}"
        if t.startswith("ig:"):
            igid = t[3:].split(".")[0]
            return f"利益集团【{self.loc_name(igid)}】"
        if t.startswith("ig_type:"):
            return f"利益集团【{self.loc_name(t[8:])}】"
        if t.startswith("s:"):
            sid = t[2:].split(".")[0]
            return f"地区【{self.loc_name(sid)}】"
        if t.startswith("sr:"):
            return f"战略区【{self.loc_name(t[3:])}】"
        if t.startswith("cu:"):
            return f"文化【{self.loc_name(t[3:])}】"
        if t.startswith("rel:"):
            return f"宗教【{self.loc_name(t[4:])}】"
        if t.startswith("je:"):
            jid = t[3:].split(".")[0]
            return f"日志【{self.je_titles.get(jid, self.loc_name(jid))}】"
        if t.startswith("g:"):
            return f"商品【{self.loc_name(t[2:])}】"
        if t.startswith("bt:"):
            return f"建筑【{self.loc_name(t[3:])}】"
        if t.startswith("pm:"):
            return f"生产方式【{self.loc_name(t[3:])}】"
        if t.startswith("ideology:"):
            return f"意识形态【{self.loc_name(t[9:])}】"
        if t.startswith("movement_type:"):
            return f"政治运动【{self.loc_name(t[14:])}】"
        if t.startswith("company_type:"):
            return f"公司【{self.loc_name(t[13:])}】"
        if t.startswith("subject_type:"):
            return f"属国类型【{self.loc_name(t[13:])}】"
        if t.startswith("rank_value:"):
            rv = t[11:]
            return f"【{RANK_ZH.get(rv, self.loc_name(rv))}】"
        if t.startswith("relations_threshold:"):
            rt = t[20:]
            return REL_THRESH_ZH.get(rt, rt)
        if t.startswith("infamy_threshold:"):
            it = t[17:]
            return INFAMY_THRESH_ZH.get(it, it)
        if t.startswith("scope:"):
            sn = t[6:]
            if sn == "journal_entry":
                return "本日志"
            return f"目标({sn})"
        if t.startswith("var:"):
            return f"变量({t[4:]})"
        if t in VAR_LEVEL_ZH:
            return VAR_LEVEL_ZH[t]
        if t in STRATA_ZH:
            return STRATA_ZH[t]
        if t in self.loc:
            return f"【{self.loc_name(t)}】"
        return t

    def fmt_pct_or_num(self, val, as_pct=False):
        v = str(val).strip()
        if v in VAR_LEVEL_ZH:
            return VAR_LEVEL_ZH[v]
        try:
            f = float(v)
            if as_pct:
                return f"{f * 100:g}%"
            return f"{f:g}"
        except ValueError:
            return self.fmt_token(v)

    def fmt_duration(self, d):
        parts = []
        if "years" in d:
            y = d["years"]
            parts.append(MOD_TIME_ZH.get(y, f"{self.fmt_pct_or_num(y)}年"))
        if "months" in d:
            m = d["months"]
            parts.append(MOD_TIME_ZH.get(m, f"{self.fmt_pct_or_num(m)}个月"))
        if "days" in d:
            dy = d["days"]
            parts.append(MOD_TIME_ZH.get(dy, f"{self.fmt_pct_or_num(dy)}天"))
        if d.get("is_decaying") == "yes":
            parts.append("逐渐衰减")
        if "multiplier" in d and isinstance(d["multiplier"], str) and "\n" not in d["multiplier"]:
            parts.append(f"倍率×{d['multiplier']}")
        return "，".join(parts)

    def humanize(self, body, mode="trigger", max_lines=28):
        """Return list of readable Chinese lines (with '  ' indentation for nested bullets)."""
        if not body or not body.strip():
            return []
        lines = self._walk(body, mode=mode, depth=0, negated=False)
        # Deduplicate consecutive identical lines & strip empties
        cleaned = []
        for ln in lines:
            if not ln or not ln.strip():
                continue
            if cleaned and cleaned[-1] == ln:
                continue
            cleaned.append(ln)
        if len(cleaned) > max_lines:
            cleaned = cleaned[:max_lines] + [f"…（其余 {len(cleaned) - max_lines} 项可展开下方原始脚本查看）"]
        return cleaned

    def _walk(self, body, mode="trigger", depth=0, negated=False):
        indent = "  " * depth
        bullet = "• " if depth == 0 else "◦ "
        out = []
        items = self.parse_items(body)

        for k, v, is_blk, op in items:
            if k is None:
                continue
            kl = k.strip()

            # Skip pure UI/bookkeeping keys (and skip option trigger when parsing option_effect)
            if kl in ("icon", "color", "soundeffect", "default_option", "highlighted_option", "ai_chance", "name", "order_by", "position", "min", "max", "check_range_bounds"):
                continue
            if mode == "option_effect" and kl == "trigger":
                continue

            # 1. custom_tooltip / custom_description — ALWAYS prioritize official Chinese tooltip!
            if is_blk and kl in ("custom_tooltip", "custom_description"):
                d, _, _ = self.block_dict(v)
                tkey = d.get("text", "")
                tt_zh = self.loc_name(tkey, fallback="") if tkey else ""
                # Collect concrete linked events/JEs/modifiers inside just in case
                inner_concrete = []
                for ik, iv, iisb, iop in self.parse_items(v):
                    if ik in ("text", "subject", "object", "value"):
                        continue
                    if ik in ("trigger_event", "add_journal_entry", "add_modifier", "remove_modifier", "activate_law", "add_technology_researched"):
                        inner_concrete.extend(self._walk(f"{ik} {iop} {{{iv}}}" if iisb else f"{ik} {iop} {iv}", mode, depth + 1))
                if tt_zh and tt_zh != tkey:
                    prefix = "不满足：" if negated else ""
                    out.append(f"{indent}{bullet}{prefix}{tt_zh}")
                    out.extend(inner_concrete)
                else:
                    # Fallback to walking children
                    sub_lines = []
                    for ik, iv, iisb, iop in self.parse_items(v):
                        if ik in ("text", "subject", "object", "value"):
                            continue
                        sub_lines.extend(self._walk(f"{ik} {iop} {{{iv}}}" if iisb else f"{ik} {iop} {iv}", mode, depth, negated))
                    out.extend(sub_lines)
                continue

            # 2. Logic blocks
            if is_blk and kl in ("AND", "hidden_trigger", "hidden_effect", "show_as_tooltip"):
                out.extend(self._walk(v, mode, depth, negated))
                continue

            if is_blk and kl == "NOT":
                sub_items = [x for x in self.parse_items(v) if x[0] is not None]
                if len(sub_items) == 1:
                    out.extend(self._walk(v, mode, depth, not negated))
                else:
                    out.append(f"{indent}{bullet}不满足以下条件：")
                    out.extend(self._walk(v, mode, depth + 1, False))
                continue

            if is_blk and kl == "NOR":
                out.append(f"{indent}{bullet}以下条件均不满足：")
                out.extend(self._walk(v, mode, depth + 1, False))
                continue

            if is_blk and kl == "NAND":
                out.append(f"{indent}{bullet}不同时满足以下全部条件：")
                out.extend(self._walk(v, mode, depth + 1, False))
                continue

            if is_blk and kl == "OR":
                out.append(f"{indent}{bullet}{'以下条件均不满足：' if negated else '满足以下任一条件：'}")
                out.extend(self._walk(v, mode, depth + 1, False))
                continue

            # 3. if / else_if / else / trigger_if
            if is_blk and kl in ("if", "else_if", "else", "trigger_if", "trigger_else_if", "trigger_else"):
                d, _, _ = self.block_dict(v)
                lim = d.get("limit", "")
                lim_lines = [s.strip().lstrip("•◦ ") for s in self._walk(lim, "trigger", 0)] if lim else []
                lim_str = " 且 ".join(lim_lines[:3]) + ("…" if len(lim_lines) > 3 else "")
                # Build body without limit
                rest_lines = []
                for ik, iv, iisb, iop in self.parse_items(v):
                    if ik == "limit":
                        continue
                    rest_lines.extend(self._walk(f"{ik} {iop} {{{iv}}}" if iisb else f"{ik} {iop} {iv}", mode, depth + 1))
                if not rest_lines:
                    continue
                if kl in ("if", "trigger_if"):
                    out.append(f"{indent}{bullet}若满足〔{lim_str or '特定条件'}〕，则：")
                elif kl in ("else_if", "trigger_else_if"):
                    out.append(f"{indent}{bullet}否则若满足〔{lim_str or '特定条件'}〕，则：")
                else:
                    out.append(f"{indent}{bullet}否则：")
                out.extend(rest_lines)
                continue

            # 4. random_list (probability branches)
            if is_blk and kl == "random_list":
                out.append(f"{indent}{bullet}随机概率分支：")
                for rk, rv, risb, _ in self.parse_items(v):
                    if risb and rk:
                        sub = self._walk(rv, mode, depth + 2)
                        if sub:
                            out.append(f"{indent}  ◦ 权重 {rk}：")
                            out.extend(sub)
                continue

            # 5. Concrete high-value Effects (blocks)
            if is_blk and kl == "add_modifier":
                d, _, _ = self.block_dict(v)
                mname = d.get("name", "")
                m_zh = self.loc_name(mname)
                dur = self.fmt_duration(d)
                eff_s = self.static_mods.get(mname, "")
                extra = []
                if dur:
                    extra.append(dur)
                if eff_s:
                    extra.append(eff_s)
                suffix = f"（{'｜'.join(extra)}）" if extra else ""
                out.append(f"{indent}{bullet}获得修正【{m_zh}】{suffix}")
                continue

            if is_blk and kl == "trigger_event":
                d, _, _ = self.block_dict(v)
                eid = d.get("id", "")
                oa = d.get("on_action", "")
                dur = self.fmt_duration(d)
                suffix = f"（{dur}后）" if dur and dur != "0天" else ""
                if eid:
                    ezh = self.ev_titles.get(eid, eid)
                    out.append(f"{indent}{bullet}触发事件【{ezh}】（{eid}）{suffix}")
                elif oa:
                    out.append(f"{indent}{bullet}触发随机事件池 `{oa}`{suffix}")
                continue

            if is_blk and kl == "add_journal_entry":
                d, _, _ = self.block_dict(v)
                jid = d.get("type", "")
                jzh = self.je_titles.get(jid, self.loc_name(jid))
                out.append(f"{indent}{bullet}激活日志【{jzh}】（{jid}）")
                continue

            if is_blk and kl in ("add_loyalists", "add_radicals", "add_loyalists_in_state", "add_radicals_in_state"):
                d, _, _ = self.block_dict(v)
                who = "效忠派" if "loyalists" in kl else "激进派"
                in_st = "在本州" if "in_state" in kl else ""
                val_raw = d.get("value", "0")
                val_s = self.fmt_pct_or_num(val_raw, as_pct=True)
                quals = []
                if "strata" in d:
                    quals.append(self.fmt_token(d["strata"]))
                if "pop_type" in d:
                    quals.append(self.loc_name(d["pop_type"]))
                if "culture" in d:
                    quals.append(self.fmt_token(d["culture"]))
                if "religion" in d:
                    quals.append(self.fmt_token(d["religion"]))
                q_str = f"（{'·'.join(quals)}）" if quals else ""
                verb = "减少" if str(val_raw).startswith("-") else "增加"
                out.append(f"{indent}{bullet}{in_st}{verb} {val_s.lstrip('-')} {who}{q_str}")
                continue

            if is_blk and kl == "set_owner_of_provinces":
                d, _, _ = self.block_dict(v)
                out.append(f"{indent}{bullet}将指定省份归属划转给 {self.fmt_token(d.get('country', '本国'))}")
                continue

            if is_blk and kl == "change_relations":
                d, _, _ = self.block_dict(v)
                ct = self.fmt_token(d.get("country", ""))
                val = d.get("value", "0")
                out.append(f"{indent}{bullet}与 {ct} 外交关系 {val if str(val).startswith('-') else '+' + str(val)}")
                continue

            if is_blk and kl == "add_technology_progress":
                d, _, _ = self.block_dict(v)
                out.append(f"{indent}{bullet}科技【{self.loc_name(d.get('technology', ''))}】研发进度 +{d.get('progress', '')}")
                continue

            if is_blk and kl == "create_diplomatic_pact":
                d, _, _ = self.block_dict(v)
                out.append(f"{indent}{bullet}与 {self.fmt_token(d.get('country', ''))} 签订外交协议【{self.loc_name(d.get('type', ''))}】")
                continue

            if is_blk and kl in ("create_bidirectional_truce", "create_truce"):
                d, _, _ = self.block_dict(v)
                out.append(f"{indent}{bullet}与 {self.fmt_token(d.get('country', ''))} 建立 {d.get('months', '60')} 个月停战")
                continue

            if is_blk and kl == "create_building":
                d, _, _ = self.block_dict(v)
                out.append(f"{indent}{bullet}新建建筑【{self.loc_name(d.get('building', ''))}】（等级 {d.get('level', '1')}）")
                continue

            if is_blk and kl == "has_diplomatic_pact":
                d, _, _ = self.block_dict(v)
                verb = "未与" if negated else "已与"
                out.append(f"{indent}{bullet}{verb} {self.fmt_token(d.get('who', ''))} 拥有外交协议【{self.loc_name(d.get('type', ''))}】")
                continue

            if is_blk and kl == "has_attitude":
                d, _, _ = self.block_dict(v)
                verb = "对" if not negated else "并非对"
                out.append(f"{indent}{bullet}{verb} {self.fmt_token(d.get('who', ''))} 态度为【{self.loc_name(d.get('attitude', ''))}】")
                continue

            if is_blk and kl in ("set_variable", "change_variable"):
                d, _, _ = self.block_dict(v)
                vn = d.get("name", "")
                if kl == "change_variable":
                    if "add" in d:
                        out.append(f"{indent}{bullet}进度变量 `{vn}` 增加 {d['add']}")
                    elif "subtract" in d:
                        out.append(f"{indent}{bullet}进度变量 `{vn}` 减少 {d['subtract']}")
                # Skip noisy internal flag set_variable unless it has a numeric value
                elif "value" in d and re.match(r"^-?\d+(\.\d+)?$", str(d["value"])):
                    out.append(f"{indent}{bullet}设定变量 `{vn}` = {d['value']}")
                continue

            if is_blk and kl == "create_character":
                d, _, _ = self.block_dict(v)
                tmpl = d.get("template", "")
                ig = self.fmt_token(d.get("interest_group", ""))
                ideo = self.fmt_token(d.get("ideology", ""))
                parts = [x for x in [tmpl, ig, ideo] if x]
                out.append(f"{indent}{bullet}生成人物（{' / '.join(parts) if parts else '动态人物'}）")
                continue

            # 6. Iterators & Scope Changers (blocks)
            if is_blk and (kl in ITERATOR_ZH or kl in SCOPE_PREFIX_ZH or ":" in kl):
                if kl in ITERATOR_ZH:
                    header = ITERATOR_ZH[kl]
                    if negated and kl.startswith("any_"):
                        header = "不存在" + header.replace("满足", "")
                else:
                    header = self.fmt_token(kl)
                # Extract limit if present inside every_/random_/ordered_
                d, _, _ = self.block_dict(v)
                lim = d.get("limit", "")
                sub_lines = []
                if lim:
                    lim_s = " 且 ".join(s.strip().lstrip("•◦ ") for s in self._walk(lim, "trigger", 0)[:2])
                    header = f"{header}〔{lim_s}〕"
                for ik, iv, iisb, iop in self.parse_items(v):
                    if ik in ("limit", "percent", "count"):
                        continue
                    sub_lines.extend(self._walk(f"{ik} {iop} {{{iv}}}" if iisb else f"{ik} {iop} {iv}", mode, depth + 1, False))
                if sub_lines:
                    if len(sub_lines) == 1 and not sub_lines[0].strip().endswith("："):
                        out.append(f"{indent}{bullet}{header}：{sub_lines[0].strip().lstrip('•◦ ')}")
                    else:
                        out.append(f"{indent}{bullet}{header}：")
                        out.extend(sub_lines)
                continue

            # 7. Scalar triggers & effects
            if not is_blk:
                line = self._scalar_to_zh(kl, v, op, mode, negated)
                if line:
                    out.append(f"{indent}{bullet}{line}")
                continue

            # Generic fallback for unhandled small blocks
            sub = self._walk(v, mode, depth + 1, False)
            if sub:
                lbl = self.loc_name(kl, kl)
                out.append(f"{indent}{bullet}{lbl}：")
                out.extend(sub)

        return out

    def _scalar_to_zh(self, k, v, op, mode, neg):
        op_s = OP_ZH.get(op, op)
        is_no = (v == "no") ^ neg
        is_yes = (v == "yes") and not neg

        if k in ("has_law", "has_law_or_variant"):
            return f"{'未实行' if neg else '已实行'}法律{self.fmt_token(v)}"
        if k == "is_enacting_law":
            return f"{'未在立法' if neg else '正在立法'}{self.fmt_token(v)}"
        if k == "activate_law":
            return f"直接颁布法律{self.fmt_token(v)}"
        if k == "has_technology_researched":
            return f"{'未研发' if neg else '已研发'}科技【{self.loc_name(v)}】"
        if k == "add_technology_researched":
            return f"立刻获得科技【{self.loc_name(v)}】"
        if k == "has_journal_entry":
            return f"{'未激活' if neg else '正在进行'}日志【{self.je_titles.get(v, self.loc_name(v))}】"
        if k == "has_modifier":
            return f"{'未拥有' if neg else '拥有'}修正【{self.loc_name(v)}】"
        if k == "remove_modifier":
            return f"移除修正【{self.loc_name(v)}】"
        if k == "trigger_event":
            return f"触发事件【{self.ev_titles.get(v, v)}】（{v}）"
        if k == "is_goal_complete":
            return "日志目标进度未满" if is_no else "日志目标进度已达 100%"
        if k == "is_player":
            return "由 AI 控制" if is_no else "由玩家控制"
        if k == "is_ai":
            return "由玩家控制" if is_no else "由 AI 控制"
        if k == "is_at_war":
            return "处于和平状态" if is_no else "处于战争状态"
        if k in ("is_at_war_with", "has_war_with"):
            return f"{'未与' if neg else '正与'} {self.fmt_token(v)} 交战"
        if k == "is_country_alive":
            return "该国已灭亡" if is_no else "该国依然存续"
        if k == "initiator_is":
            return f"发起国{'不是' if neg else '是'} {self.fmt_token(v)}"
        if k == "target_is":
            return f"目标国{'不是' if neg else '是'} {self.fmt_token(v)}"
        if k.startswith("relations:") or k.startswith("relations("):
            who = k.split(":", 1)[1] if ":" in k else k[10:].rstrip(")")
            return f"与 {self.fmt_token(who)} 的关系 {op_s} {self.fmt_token(v)}"
        if k in ("legitimacy", "government_legitimacy"):
            return f"政府合法性 {op_s} {v}"
        if k == "post_notification":
            return f"弹出通知【{self.loc_name(v + '_title', self.loc_name(v))}】"
        if k.endswith("_cleanup") and v == "yes":
            return ""  # Pure internal cleanup scripted effect, hide noise
        if k == "is_subject":
            return "为独立国家（非属国）" if is_no else "为属国"
        if k == "is_subject_of":
            return f"{'并非' if neg else '是'} {self.fmt_token(v)} 的属国"
        if k == "is_subject_type":
            return f"属国类型{'不为' if neg else '为'}【{self.loc_name(v)}】"
        if k == "is_in_government":
            return "在野（未执政）" if is_no else "在朝执政"
        if k == "is_powerful":
            return "非强权集团" if is_no else "为强权集团（Clout > 20%）"
        if k == "is_marginal":
            return "非边缘化集团" if is_no else "已边缘化（Clout < 5%）"
        if k == "is_incorporated":
            return "为未整合州" if is_no else "为已整合州"
        if k == "in_default":
            return "未处于债务违约" if is_no else "处于债务违约"
        if k == "is_being_bolstered":
            return "未被扶持" if is_no else "正在被扶持"
        if k == "is_being_suppressed":
            return "未被压制" if is_no else "正在被压制"
        if k == "has_dlc_feature":
            return f"{'未启用' if neg else '已启用'}扩展内容 `{v}`"
        if k == "exists":
            return f"{'不存在' if neg else '存在'} {self.fmt_token(v)}"
        if k == "this" or k.startswith("c:"):
            if k == "this":
                return f"当前国家{'不是' if (neg or op == '!=') else '是'} {self.fmt_token(v)}"
            if v == "this" or v == "root":
                return f"当前国家{'不是' if (neg or op == '!=') else '是'} {self.fmt_token(k)}"
        if k == "was_formed_from":
            return f"{'并非' if neg else '由'}【{self.loc_name(v)}({v})】成立"
        if k == "country_has_primary_culture":
            return f"{'不以' if neg else '以'}{self.fmt_token(v)}为主流文化"
        if k == "country_has_state_religion":
            return f"国教{'不为' if neg else '为'}{self.fmt_token(v)}"
        if k == "has_civil_war_from_movement_type":
            return f"{'未爆发' if neg else '爆发'}{self.fmt_token(v)}引发的内战"
        if k == "has_ideology":
            return f"{'不具有' if neg else '具有'}{self.fmt_token(v)}"
        if k == "add_ideology":
            return f"增添意识形态【{self.loc_name(v)}】"
        if k == "remove_ideology":
            return f"移除意识形态【{self.loc_name(v)}】"
        if k == "set_ideology":
            return f"人物意识形态变更为{self.fmt_token(v)}"
        if k == "has_trait":
            return f"{'没有' if neg else '拥有'}特质【{self.loc_name(v)}】"
        if k == "add_trait":
            return f"获得特质【{self.loc_name(v)}】"
        if k == "remove_trait":
            return f"移除特质【{self.loc_name(v)}】"
        if k == "add_primary_culture":
            return f"新增主流文化{self.fmt_token(v)}"
        if k == "remove_primary_culture":
            return f"移除主流文化{self.fmt_token(v)}"
        if k == "add_claim":
            return f"{self.fmt_token(v)} 获得本州宣称"
        if k == "remove_claim":
            return f"移除 {self.fmt_token(v)} 对本州的宣称"
        if k == "set_state_owner":
            return f"该州归属移交至 {self.fmt_token(v)}"
        if k in ("annex", "annex_with_incorporation"):
            return f"吞并 {self.fmt_token(v)}"
        if k == "make_independent":
            return "获得完全独立" if v == "yes" else ""
        if k == "add_treasury":
            return f"国库资金 {v if str(v).startswith('-') else '+' + str(v)} £"
        if k == "change_infamy":
            return f"恶名 {v if str(v).startswith('-') else '+' + str(v)}"
        if k == "add_liberty_desire":
            return f"属国自由渴望 {v if str(v).startswith('-') else '+' + str(v)}"
        if k == "has_building":
            return f"{'未建有' if neg else '建有'}建筑【{self.loc_name(v)}】"
        if k == "country_rank":
            return f"国家位阶 {op_s} {self.fmt_token(v)}"
        if k == "game_date":
            return f"游戏日期 {op_s} {v}"
        if k == "year":
            return f"年份 {op_s} {v}"
        if k == "literacy_rate":
            return f"识字率 {op_s} {self.fmt_pct_or_num(v, as_pct=True)}"
        if k == "turmoil":
            return f"动乱度 {op_s} {self.fmt_pct_or_num(v, as_pct=True)}"
        if k == "devastation":
            return f"荒废度 {op_s} {self.fmt_pct_or_num(v, as_pct=True)}"
        if k == "ig_clout":
            return f"集团影响力 {op_s} {self.fmt_pct_or_num(v, as_pct=True)}"
        if k == "ig_approval":
            return f"集团满意度 {op_s} {v}"
        if k == "legitimacy":
            return f"政府合法性 {op_s} {v}"
        if k == "prestige":
            return f"威望 {op_s} {v}"
        if k == "infamy":
            return f"恶名 {op_s} {self.fmt_token(v)}"
        if k == "gdp":
            return f"GDP {op_s} {v}"
        if k == "average_sol":
            return f"平均生活水平(SoL) {op_s} {v}"
        if k == "level":
            return f"等级 {op_s} {v}"
        if k == "army_size":
            return f"陆军营数 {op_s} {v}"
        if k == "navy_size":
            return f"海军规模 {op_s} {v}"
        if k == "owns_entire_state_region":
            return f"{'未完全控制' if neg else '完全控制'}州区【{self.loc_name(v)}】"
        if k == "has_truce_with":
            return f"{'未与' if neg else '正与'} {self.fmt_token(v)} 处于停战"
        if k == "kill_character":
            return "该人物死亡" if v == "yes" else ""
        if k == "exile_character":
            return "流放该人物" if v == "yes" else ""
        if k == "set_as_interest_group_leader":
            return "成为所属利益集团领袖" if v == "yes" else ""
        if k == "always":
            return "" if v == "yes" else "永不触发（脚本占位）"
        if k in ("has_variable", "has_global_variable", "set_variable", "remove_variable", "save_scope_as", "save_temporary_scope_as"):
            if k in ("save_scope_as", "save_temporary_scope_as", "remove_variable"):
                return ""
            if k == "set_variable":
                return ""  # pure internal flag
            return f"{'未达成' if neg else '已达成'}前置标记 `{v}`"
        if k.startswith("var:"):
            return f"变量 `{k[4:]}` {op_s} {v}"
        # Fallback: readable key op value
        k_zh = self.loc_name(k, k)
        v_zh = self.fmt_token(v)
        return f"{'非 ' if neg else ''}{k_zh} {op_s} {v_zh}"
