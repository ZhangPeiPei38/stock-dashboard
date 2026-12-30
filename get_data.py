import requests
import json
import datetime
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

# 配置区 - 自选股列表（原有股票 + 2026-12-16 新增股票，已按代码去重）
STOCKS = [
    # ===== 原有自选股（已删除：高乐股份 sz002348）=====
    {"code": "sh600722", "name": "金牛化工"},
    {"code": "sh600378", "name": "昊华科技"},
    {"code": "sh600096", "name": "云天化"},
    {"code": "sh600343", "name": "航天动力"},
    {"code": "sh600900", "name": "长江电力"},
    {"code": "sh601330", "name": "绿色动力"},
    {"code": "sz002428", "name": "云南锗业"},
    {"code": "sh688160", "name": "步科股份"},
    {"code": "sh688392", "name": "骄成超声"},
    {"code": "sh600348", "name": "华阳股份"},
    {"code": "sh600105", "name": "永鼎股份"},
    {"code": "sh603259", "name": "药明康德"},
    {"code": "sh605123", "name": "派克新材"},
    {"code": "sz001337", "name": "四川黄金"},
    {"code": "sz002142", "name": "宁波银行"},
    {"code": "sz002979", "name": "雷赛智能"},
    {"code": "sh603906", "name": "龙蟠科技"},
    {"code": "sh601838", "name": "成都银行"},
    {"code": "sz002938", "name": "鹏鼎控股"},
    {"code": "sz002980", "name": "华盛昌"},
    {"code": "sz002916", "name": "深南电路"},
    {"code": "sh603773", "name": "沃格光电"},
    {"code": "sh603618", "name": "杭电股份"},
    {"code": "sz000938", "name": "紫光股份"},
    {"code": "sz002430", "name": "杭氧股份"},
    {"code": "sz002463", "name": "沪电股份"},
    {"code": "sz002008", "name": "大族激光"},
    {"code": "sh600176", "name": "中国巨石"},
    {"code": "sh600703", "name": "三安光电"},
    {"code": "sz002384", "name": "东山精密"},
    {"code": "sh600498", "name": "烽火通信"},
    {"code": "sh600487", "name": "亨通光电"},
    {"code": "sz000547", "name": "航天发展"},
    {"code": "sz002371", "name": "北方华创"},
    {"code": "sz002792", "name": "通宇通讯"},
    {"code": "sz002413", "name": "雷科防务"},
    {"code": "sz002049", "name": "紫光国微"},
    {"code": "sz000988", "name": "华工科技"},
    {"code": "sh600276", "name": "恒瑞医药"},
    {"code": "sh605099", "name": "共创草坪"},
    {"code": "sh601899", "name": "紫金矿业"},
    {"code": "sz000831", "name": "中国稀土"},
    {"code": "sh603459", "name": "红板科技"},
    {"code": "sh601138", "name": "工业富联"},
    {"code": "sh601857", "name": "中国石油"},
    {"code": "sh601869", "name": "长飞光纤"},
    {"code": "sh600938", "name": "中国海油"},
    {"code": "sh600584", "name": "长电科技"},
    {"code": "sh600118", "name": "中国卫星"},
    {"code": "sh600406", "name": "国电南瑞"},
    {"code": "sh600268", "name": "国电南自"},
    {"code": "sh600879", "name": "航天电子"},
    {"code": "sz002738", "name": "中矿资源"},
    {"code": "sh600362", "name": "江西铜业"},

    # ===== 2026-12-16 新增 =====
    {"code": "sz000651", "name": "格力电器"},
    {"code": "sz002708", "name": "光洋股份"},
    {"code": "sz000592", "name": "平潭发展"},
    {"code": "sz003029", "name": "吉大正元"},
    {"code": "sh600726", "name": "华电能源"},
    {"code": "sz000678", "name": "襄阳轴承"},
    {"code": "sz002579", "name": "中京电子"},
    {"code": "sh605376", "name": "博迁新材"},
    {"code": "sh600719", "name": "大连热电"},
    {"code": "sh600797", "name": "浙大网新"},
    {"code": "sz003033", "name": "征和工业"},
    {"code": "sh603667", "name": "五洲新春"},
    {"code": "sz002017", "name": "东信和平"},
    {"code": "sz000559", "name": "万向钱潮"},
    {"code": "sh601991", "name": "大唐发电"},
    {"code": "sz002913", "name": "奥士康"},
    {"code": "sh603370", "name": "华新精科"},
    {"code": "sz002432", "name": "九安医疗"},
    {"code": "sz002685", "name": "华东重机"},
    {"code": "sz000555", "name": "神州信息"},
    {"code": "sz002642", "name": "荣联科技"},
    {"code": "sz002467", "name": "二六三"},
    {"code": "sz002268", "name": "电科网安"},
    {"code": "sh600467", "name": "好当家"},
    {"code": "sz000521", "name": "长虹美菱"},
    {"code": "sh601579", "name": "会稽山"},
    {"code": "sz000888", "name": "峨眉山A"},
    {"code": "sz002086", "name": "东方海洋"},
    {"code": "sz000530", "name": "冰山冷热"},
    {"code": "sh600410", "name": "华胜天成"},
    {"code": "sz000525", "name": "红太阳"},
    {"code": "sz002165", "name": "红宝丽"},
    {"code": "sz002947", "name": "恒铭达"},
    # 用户原文“先导机电”，A股无完全同名标的，按同音的“先导基电”处理，如不对可改 code
    {"code": "sh600641", "name": "先导基电"},
    {"code": "sh600619", "name": "海立股份"},
    # 用户原文“沪天化”，对应A股“泸天化”
    {"code": "sz000912", "name": "泸天化"},
    {"code": "sh600227", "name": "赤天化"},
]

# 按代码去重（原有股票不重复添加）
_seen = set()
UNIQUE_STOCKS = []
for _s in STOCKS:
    if _s["code"] not in _seen:
        _seen.add(_s["code"])
        UNIQUE_STOCKS.append(_s)
STOCKS = UNIQUE_STOCKS

INDEXES = [
    {"code": "sh000001", "name": "上证指数"},
    {"code": "sz399001", "name": "深证成指"}
]
DATA_LEN = 60          # 个股保留的日K条数
INDEX_DATA_LEN = 180   # 指数需要覆盖更长的日历区间
SECTOR_LEN = 60        # 板块资金流保留的交易日条数

# 东方财富多域名，避免单域名限流
EM_HOSTS = [
    "https://push2.eastmoney.com",
    "https://82.push2.eastmoney.com",
    "https://1.push2.eastmoney.com",
    "https://7.push2.eastmoney.com",
]
# 历史资金流K线使用 push2his 域名
EM_HIS_HOSTS = [
    "https://push2his.eastmoney.com",
    "https://push2.eastmoney.com",
]
EM_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Referer": "https://data.eastmoney.com/",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9",
}
EM_UT = "b2884a393a59ad64002292a3e90d46a5"


def is_trade_day():
    """判断是否为交易日（简易判断：排除周末，法定节假日由数据源返回最近交易日）"""
    today = datetime.date.today()
    return today.weekday() < 5


def to_float(v):
    try:
        if v is None or v == "-" or v == "":
            return None
        return float(v)
    except (TypeError, ValueError):
        return None


def get_kline(code, data_len=DATA_LEN):
    """获取单只股票/指数的日线数据（新浪），并计算涨跌额、涨跌幅"""
    url = "https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData"
    params = {"symbol": code, "scale": 240, "ma": "no", "datalen": data_len}
    for attempt in range(2):
        try:
            res = requests.get(url, params=params, timeout=8)
            data = json.loads(res.text)
            if not isinstance(data, list):
                raise ValueError("返回格式异常")
            for i in range(len(data)):
                pre_close = float(data[i]["open"]) if i == 0 else float(data[i - 1]["close"])
                close = float(data[i]["close"])
                change = round(close - pre_close, 4)
                change_pct = round((change / pre_close) * 100, 2) if pre_close else 0.0
                data[i]["change"] = change
                data[i]["change_pct"] = change_pct
            return data
        except Exception as e:
            print(f"获取 {code} K线失败(第{attempt + 1}次): {e}", flush=True)
            time.sleep(0.8)
    return []


_GOOD_EM_HOST = {}


def em_get(path, params, hosts=None):
    """东方财富 GET JSON，多域名 + 重试；按接口组记住上次成功域名"""
    hosts = hosts or EM_HOSTS
    key = hosts[0]
    params = dict(params)
    params.setdefault("ut", EM_UT)
    good = _GOOD_EM_HOST.get(key)
    ordered = ([good] if good else []) + [h for h in hosts if h != good]
    for host in ordered:
        try:
            res = requests.get(host + path, params=params, headers=EM_HEADERS, timeout=6)
            j = res.json()
            if j is not None:
                _GOOD_EM_HOST[key] = host
                return j
        except Exception as e:
            print(f"东财请求失败 {host}{path}: {e}", flush=True)
            time.sleep(0.3)
    return None


def get_sector_list(scope="industry"):
    """获取全部行业/概念板块当日资金流（按主力净流入降序，自动翻页）"""
    raw = []
    total = None
    fs = "m:90 t:3" if scope == "concept" else "m:90 t:2"
    for pn in range(1, 11):  # 最多10页，每页100
        params = {
            "pn": pn, "pz": 100, "po": 1, "np": 1,
            "fltt": 2, "invt": 2, "fid": "f62",
            "fs": fs,
            "fields": "f12,f14,f3,f62,f184,f66,f72,f78,f84,f124",
        }
        j = em_get("/api/qt/clist/get", params, EM_HOSTS)
        data = (j or {}).get("data") or {}
        if total is None:
            total = data.get("total")
        diff = data.get("diff")
        if not diff:
            break
        if isinstance(diff, dict):
            diff = list(diff.values())
        raw.extend(diff)
        if total and len(raw) >= total:
            break
        time.sleep(0.3)

    boards = []
    for x in raw:
        boards.append({
            "code": x.get("f12"),
            "name": x.get("f14"),
            "pct": to_float(x.get("f3")),          # 板块涨跌幅 %
            "main": to_float(x.get("f62")),        # 主力净流入（元）
            "main_pct": to_float(x.get("f184")),   # 主力净占比 %
            "xl": to_float(x.get("f66")),          # 超大单净流入
            "l": to_float(x.get("f72")),           # 大单净流入
            "m": to_float(x.get("f78")),           # 中单净流入
            "s": to_float(x.get("f84")),           # 小单净流入
            "ts": to_float(x.get("f124")),         # 东财行情时间戳
        })
    boards = [b for b in boards if b["code"] and b["name"]]
    # 翻页/去重（同一板块代码只保留一条）
    uniq = {}
    for b in boards:
        uniq[b["code"]] = b
    boards = list(uniq.values())
    boards.sort(key=lambda b: b["main"] if b["main"] is not None else float("-inf"), reverse=True)
    return boards


def _parse_sector_rows(diff):
    if isinstance(diff, dict):
        diff = list(diff.values())
    boards = []
    for x in diff or []:
        main = to_float(x.get("f62"))
        code = x.get("f12")
        name = x.get("f14")
        if not code or not name or main is None:
            continue
        boards.append({
            "code": code,
            "name": name,
            "pct": to_float(x.get("f3")),
            "main": main,
            "main_pct": to_float(x.get("f184")),
            "xl": to_float(x.get("f66")),
            "l": to_float(x.get("f72")),
            "m": to_float(x.get("f78")),
            "s": to_float(x.get("f84")),
            "ts": to_float(x.get("f124")),
            "source": "eastmoney",
        })
    return boards


def get_sector_fund_rank(top_n=12, scope="concept"):
    """直接按主力净额请求东财概念/行业流入榜和流出榜，避免全量翻页漏尾部。"""
    fields = "f12,f14,f3,f62,f184,f66,f72,f78,f84,f124"
    fs = "m:90 t:3" if scope == "concept" else "m:90 t:2"

    def fetch(desc):
        params = {
            "pn": 1,
            "pz": 100 if scope == "concept" else max(int(top_n), 30),
            "po": 1 if desc else 0,
            "np": 1,
            "fltt": 2,
            "invt": 2,
            "fid": "f62",
            "fs": fs,
            "fields": fields,
        }
        j = em_get("/api/qt/clist/get", params, EM_HOSTS)
        data = (j or {}).get("data") or {}
        rows = _parse_sector_rows(data.get("diff"))
        if scope == "concept":
            rows = [
                row for row in rows
                if not CONCEPT_NOISE_RE.search(row.get("name") or "")
                and not CONCEPT_GENERIC_RE.search(row.get("name") or "")
            ]
        for row in rows:
            row["scope"] = scope
        return rows

    inflow = fetch(True)[:top_n]
    outflow = fetch(False)[:top_n]
    return inflow, outflow


def get_sina_sector_flow(scope="concept"):
    """东财限流时的新浪概念/行业资金净额备用源（仅 A 股板块）。"""
    url = "https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/MoneyFlow.ssl_bkzj_bk"
    params = {
        "page": 1,
        "num": 200,
        "sort": "netamount",
        "asc": 0,
        "fenlei": 1 if scope == "concept" else 0,
    }
    headers = {
        "User-Agent": EM_HEADERS["User-Agent"],
        "Referer": "https://finance.sina.com.cn/",
        "Accept": "application/json,text/plain,*/*",
    }
    res = requests.get(url, params=params, headers=headers, timeout=12)
    rows = res.json()
    if not isinstance(rows, list):
        return []
    boards = []
    for x in rows:
        net = to_float(x.get("netamount"))
        name = x.get("name") or ""
        if net is None:
            continue
        if scope == "concept" and (
            CONCEPT_NOISE_RE.search(name) or CONCEPT_GENERIC_RE.search(name)
        ):
            continue
        boards.append({
            "code": x.get("category") or name,
            "name": name,
            "pct": round((to_float(x.get("avg_changeratio")) or 0) * 100, 2),
            "main": net,
            "main_pct": round((to_float(x.get("ratioamount")) or 0) * 100, 2),
            "lead_stock": x.get("ts_name") or "",
            "source": "sina",
            "scope": scope,
        })
    return boards


def get_sector_history(code):
    """获取单个板块历史每日资金流（失败自动退避重试）。
    东财字段顺序: 日期, 主力, 小单, 中单, 大单, 超大单, 主力占比...
    输出精简数组: [日期, 主力, 超大单, 大单, 中单, 小单]（单位: 元）
    """
    params = {
        "secid": f"90.{code}",
        "lmt": SECTOR_LEN,
        "klt": 101,
        "fields1": "f1,f2,f3,f7",
        "fields2": "f51,f52,f53,f54,f55,f56,f57",
    }
    klines = None
    for attempt in range(3):
        j = em_get("/api/qt/stock/fflow/daykline/get", params, EM_HIS_HOSTS)
        klines = ((j or {}).get("data") or {}).get("klines")
        if klines:
            break
        time.sleep(0.6 * (attempt + 1))
    if not klines:
        return []

    rows = []
    for line in klines:
        p = str(line).split(",")
        if len(p) < 6:
            continue
        rows.append([
            p[0],
            to_float(p[1]),  # 主力
            to_float(p[5]),  # 超大单
            to_float(p[4]),  # 大单
            to_float(p[3]),  # 中单
            to_float(p[2]),  # 小单
        ])
    return rows


def get_sectors(old_sectors=None):
    """采集板块资金流；整体失败时沿用上一次 data.json 中的板块数据"""
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    old_hist = ((old_sectors or {}).get("history") or {})
    try:
        boards = get_sector_list()
        if not boards:
            raise RuntimeError("板块列表为空")

        # 并发拉取各板块历史资金流，避免逐个请求在限流时累积超长等待
        history = {}

        def _fetch_one(code):
            try:
                return code, get_sector_history(code)
            except Exception:
                return code, []

        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = [pool.submit(_fetch_one, b["code"]) for b in boards]
            done = 0
            for fut in as_completed(futures):
                code, rows = fut.result()
                if rows:
                    history[code] = rows
                elif code in old_hist:
                    # 本次限流失败时沿用上一次历史序列，避免走势图变空
                    history[code] = old_hist[code]
                done += 1
                if done % 25 == 0:
                    print(f"板块历史进度 {done}/{len(boards)}", flush=True)

        print(f"板块资金流采集完成: {len(boards)} 个板块, {len(history)} 个板块有历史序列", flush=True)
        return {"update_time": now, "list": boards, "history": history}
    except Exception as e:
        print(f"板块资金流采集失败: {e}")
        if old_sectors and old_sectors.get("list"):
            old_sectors["stale"] = True
            return old_sectors
        return {"update_time": now, "list": [], "history": {}}


# ============ 连板天梯 + 板块资金流 ============
ZT_POOL_URL = "https://push2ex.eastmoney.com/getTopicZTPool"
ZT_UT = "7eea3edcaed734bea9cbfc24409ed989"


def _sina_code(code):
    code = str(code or "")[-6:]
    if code.startswith("6"):
        return "sh" + code
    if code.startswith(("0", "3")):
        return "sz" + code
    return None


def get_recent_trade_dates(count=7, end_date=None):
    """以上证指数日K为准返回最近交易日（YYYY-MM-DD）。"""
    end_date = end_date or datetime.date.today().isoformat()
    kline = get_kline(INDEXES[0]["code"], max(20, count * 3 + 8))
    dates = [str(x.get("day"))[:10] for x in kline if str(x.get("day"))[:10] <= end_date]
    dates = sorted(set(d for d in dates if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d)))
    return dates[-count:]


def get_limit_up_pool(target_date):
    """获取指定交易日东财涨停池；历史日期由 date=YYYYMMDD 指定。"""
    compact = target_date.replace("-", "")
    params = {
        "ut": ZT_UT,
        "dpt": "wz.ztzt",
        "Pageindex": 0,
        "pagesize": 1000,
        "sort": "fbt:asc",
        "date": compact,
    }
    headers = dict(EM_HEADERS)
    headers.update({"Referer": "https://quote.eastmoney.com/ztb/"})
    last_error = None
    for attempt in range(3):
        try:
            res = requests.get(ZT_POOL_URL, params=params, headers=headers, timeout=12)
            j = res.json()
            data = j.get("data") or {}
            pool = data.get("pool") or []
            items = []
            for x in pool:
                code = str(x.get("c") or "").zfill(6)
                # 看板只维护沪深 A 股口径，排除指数/港股/美股等非 A 股代码。
                if not _sina_code(code):
                    continue
                zttj = x.get("zttj") or {}
                items.append({
                    "code": code,
                    "name": x.get("n") or "",
                    "price": round(to_float(x.get("p")) / 1000, 3) if to_float(x.get("p")) else None,
                    "change_pct": round(to_float(x.get("zdp")) or 0.0, 2),
                    "amount": to_float(x.get("amount")),
                    "turnover_rate": round(to_float(x.get("hs")) or 0.0, 2),
                    "consecutive_boards": int(to_float(x.get("lbc")) or 1),
                    "span_days": int(to_float(zttj.get("days")) or 1),
                    "span_boards": int(to_float(zttj.get("ct")) or to_float(x.get("lbc")) or 1),
                    "first_seal_time": str(x.get("fbt") or "").zfill(6),
                    "last_seal_time": str(x.get("lbt") or "").zfill(6),
                    "open_count": int(to_float(x.get("zbc")) or 0),
                    "industry": x.get("hybk") or "",
                })
            items.sort(key=lambda x: (-x["consecutive_boards"], x["first_seal_time"], x["code"]))
            return items
        except Exception as e:
            last_error = e
            time.sleep(0.5 * (attempt + 1))
    print(f"涨停池获取失败 {target_date}: {last_error}", flush=True)
    return []


def _get_stock_day_change(code, target_date):
    sina_code = _sina_code(code)
    if not sina_code:
        return None
    kline = get_kline(sina_code, 20)
    for row in reversed(kline):
        if str(row.get("day"))[:10] == target_date:
            return {
                "close": to_float(row.get("close")),
                "change_pct": round(to_float(row.get("change_pct")) or 0.0, 2),
            }
    return None


CONCEPT_NOISE_RE = re.compile(
    r"昨日|涨停|连板|龙虎榜|融资融券|沪股通|深股通|标准普尔|富时|MSCI|HS300|"
    r"AH股|H股|AB股|新高|股东户数|股权分散|题材股|趋势股|热股|高换手|打板|多板|含一字|"
    r"预盈|预增|预减|预亏|中报|年报|季报|机构重仓|证金|汇金|社保重仓|QFII|"
    r"风险提示|退市整理|ST板块"
)
CONCEPT_PRIORITY = (
    "人形机器人", "机器人", "网络安全", "数据安全", "软件开发", "量子科技",
    "AI应用", "人工智能", "算力", "信创", "芯片", "半导体", "消费电子",
    "通信设备", "数据要素", "低空经济", "新能源", "锂电池", "光伏", "储能",
    "汽车零部件", "无人驾驶", "智能驾驶", "医疗器械", "创新药", "数字货币",
    "区块链", "华为概念", "华为鲲鹏", "华为昇腾", "物联网", "工业互联网",
)
CONCEPT_GENERIC_RE = re.compile(
    r"贬值受益|升值受益|IPO受益|参股|创投|新三板|央国企改革|国企改革|国资改革|"
    r"长江三角|珠江三角|京津冀|海西|振兴|上证|深证|深成|中证|沪深300|上证380|"
    r"创业板综|创业板指|科创50|北证50|小盘|中盘|大盘|微盘|成长股|价值股|"
    r"预增|预盈|预减|预亏|高送转|股权激励|回购|基金减仓|基金加仓|基金重仓|"
    r"新进|增持|减持|解禁|受限|疑似|市净率|市盈率|低价股|高价股|百元股|千元股|破净|QFII|社保|养老金|"
    r"权重股|权重|蓝筹股|白马股|茅指数|宁组合|核心资产|大盘股|中盘股|小盘股|"
    r"风格|金股|券商重仓|基金重仓股"
)


def _stock_secucode(code):
    if code.startswith("6"):
        return f"{code}.SH"
    if code.startswith(("0", "3")):
        return f"{code}.SZ"
    if code.startswith(("4", "8")):
        return f"{code}.BJ"
    return ""


def get_stock_concepts(code):
    """从东财 F10 核心题材提取可展示概念，过滤指数/交易状态/股东类标签。"""
    secucode = _stock_secucode(code)
    if not secucode:
        return []
    result = dc_get(
        "RPT_F10_CORETHEME_BOARDTYPE",
        f'(SECUCODE="{secucode}")',
        page_size=100,
    )
    rows = (result or {}).get("data") or []
    candidates = []
    seen = set()
    for index, row in enumerate(rows):
        name = str(row.get("BOARD_NAME") or "").strip()
        if not name or name in seen or CONCEPT_NOISE_RE.search(name):
            continue
        board_type = str(row.get("BOARD_TYPE") or "").strip()
        if board_type == "板块" and (name.endswith("板块") or len(name) <= 3):
            continue
        seen.add(name)
        priority_hit = next((i for i, key in enumerate(CONCEPT_PRIORITY) if key in name), 999)
        precise = 0 if str(row.get("IS_PRECISE") or "") == "1" else 1
        generic = 1 if priority_hit == 999 and CONCEPT_GENERIC_RE.search(name) else 0
        candidates.append({
            "name": name,
            "type": board_type,
            "priority": priority_hit,
            "precise": precise,
            "generic": generic,
            "index": index,
        })

    def sort_key(x):
        return (x["priority"], x["generic"], x["precise"], x["index"])

    industries = sorted([x for x in candidates if x["type"] == "行业"], key=sort_key)
    themes = sorted(
        [x for x in candidates if x["type"] != "行业" and not x["generic"]],
        key=sort_key,
    )
    others = sorted([x for x in candidates if x not in industries and x not in themes], key=sort_key)

    primary_pool = themes or industries or others
    primary = primary_pool[0] if primary_pool else None
    secondary = None
    if primary:
        if primary["type"] != "行业" and industries:
            secondary = next((x for x in industries if x["name"] != primary["name"]), None)
        elif primary["type"] == "行业":
            secondary = next((x for x in themes if x["name"] != primary["name"]), None)
        if secondary is None:
            for pool in (themes, industries, others):
                secondary = next((x for x in pool if x["name"] != primary["name"]), None)
                if secondary:
                    break

    ordered = []
    for item in (primary, secondary, *themes, *industries, *others):
        if item and item["name"] not in ordered:
            ordered.append(item["name"])
    return ordered[:8]


def enrich_stock_concepts(rows):
    """并发为天梯/断板股票补充概念标签；失败时保留行业字段。"""
    valid = [x for x in rows if x.get("code")]
    codes = list(dict.fromkeys(x["code"] for x in valid))
    if not codes:
        return
    concept_map = {}

    def fetch(code):
        try:
            return code, get_stock_concepts(code)
        except Exception as e:
            print(f"概念题材获取失败 {code}: {e}", flush=True)
            return code, []

    with ThreadPoolExecutor(max_workers=6) as pool:
        for code, concepts in pool.map(fetch, codes):
            concept_map[code] = concepts
    for row in valid:
        concepts = concept_map.get(row["code"]) or []
        if concepts:
            row["concepts"] = concepts
            row["concept_text"] = " / ".join(concepts[:2])


def build_limit_ladder(target_date, prev_date=None):
    """构造连板天梯；前一交易日两连板以上、当日未再涨停的股票进入断板观察。"""
    items = get_limit_up_pool(target_date)
    current_codes = {x["code"] for x in items}
    groups = {}
    for item in items:
        groups.setdefault(str(item["consecutive_boards"]), []).append(item)

    broken = []
    if prev_date:
        prev_items = get_limit_up_pool(prev_date)
        candidates = [
            x for x in prev_items
            if x["consecutive_boards"] >= 2 and x["code"] not in current_codes
        ]

        def fill_broken(prev):
            quote = _get_stock_day_change(prev["code"], target_date) or {}
            return {
                "code": prev["code"],
                "name": prev["name"],
                "industry": prev.get("industry") or "",
                "prev_boards": prev["consecutive_boards"],
                "span_days": prev.get("span_days"),
                "span_boards": prev.get("span_boards"),
                "change_pct": quote.get("change_pct"),
                "close": quote.get("close"),
                "broken": True,
            }

        with ThreadPoolExecutor(max_workers=5) as pool:
            broken = [x for x in pool.map(fill_broken, candidates) if x]
        broken.sort(key=lambda x: (-(x.get("prev_boards") or 0), x.get("change_pct") or 0))

    enrich_stock_concepts(items + broken)

    first_board_count = sum(1 for x in items if x["consecutive_boards"] <= 1)
    consecutive_count = sum(1 for x in items if x["consecutive_boards"] >= 2)
    max_boards = max((x["consecutive_boards"] for x in items), default=0)
    return {
        "trade_date": target_date,
        "prev_trade_date": prev_date,
        "summary": {
            "limit_up_count": len(items),
            "first_board_count": first_board_count,
            "consecutive_count": consecutive_count,
            "max_boards": max_boards,
            "broken_count": len(broken),
        },
        "groups": groups,
        "broken": broken,
        "items": items,
    }


def build_fund_flow(top_n=12, target_date=None):
    """概念板块资金流入/流出榜；概念不可用时降级行业，东财限流时使用新浪备用。"""
    source = "eastmoney"
    scope = "concept"
    inflow = []
    outflow = []
    all_rows = []

    try:
        inflow, outflow = get_sector_fund_rank(top_n, scope="concept")
        all_rows = inflow + outflow
        if not inflow or not outflow:
            raise RuntimeError("东财概念流入/流出榜单不完整")
    except Exception as e:
        print(f"东财概念资金榜失败，尝试行业板块: {e}", flush=True)
        scope = "industry"
        try:
            inflow, outflow = get_sector_fund_rank(top_n, scope="industry")
            all_rows = inflow + outflow
            if not inflow or not outflow:
                raise RuntimeError("东财行业流入/流出榜单不完整")
        except Exception as e2:
            print(f"东财直接行业资金榜失败，尝试全量行业列表: {e2}", flush=True)
            try:
                boards = get_sector_list()
                valid = [b for b in boards if b.get("main") is not None]
                if valid:
                    inflow = sorted(valid, key=lambda x: x["main"], reverse=True)[:top_n]
                    outflow = sorted(valid, key=lambda x: x["main"])[:top_n]
                    all_rows = valid
                    for row in all_rows:
                        row["scope"] = "industry"
            except Exception as e3:
                print(f"东财行业资金流全量列表异常: {e3}", flush=True)

    if not inflow or not outflow:
        for sina_scope in ("concept", "industry"):
            try:
                boards = get_sina_sector_flow(scope=sina_scope)
                valid = [b for b in boards if b.get("main") is not None]
                if valid:
                    source = "sina"
                    scope = sina_scope
                    inflow = sorted(valid, key=lambda x: x["main"], reverse=True)[:top_n]
                    outflow = sorted(valid, key=lambda x: x["main"])[:top_n]
                    all_rows = valid
                    print(f"东财资金流为空，已切换新浪{sina_scope}备用源: {len(valid)} 个板块", flush=True)
                    break
            except Exception as e:
                print(f"新浪{sina_scope}资金流备用源失败: {e}", flush=True)

    max_abs = max([abs(x["main"]) for x in inflow + outflow] + [1])
    for seq in (inflow, outflow):
        for i, x in enumerate(seq, 1):
            x["rank"] = i
            x["bar_width"] = max(6, round(abs(x["main"]) / max_abs * 100, 1))
    latest_ts = max([x.get("ts") or 0 for x in all_rows] + [0])
    latest_date = target_date or ""
    if latest_ts:
        latest_date = datetime.datetime.fromtimestamp(latest_ts).date().isoformat()
    scope_label = "概念板块" if scope == "concept" else "行业板块"
    metric_label = (
        f"{scope_label}主力净额" if source == "eastmoney" else f"{scope_label}资金净额"
    )
    return {
        "trade_date": latest_date,
        "source": source,
        "scope": scope,
        "scope_label": scope_label,
        "metric_label": metric_label,
        "update_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "inflow": inflow,
        "outflow": outflow,
    }


def build_market_snapshot(target_date, prev_date=None, include_flow=True):
    ladder = build_limit_ladder(target_date, prev_date)
    flow = None
    if include_flow:
        try:
            flow = build_fund_flow(target_date=target_date)
            # 板块实时接口日期与目标交易日一致时才标记为当日资金流；否则保留接口自身日期。
            if not flow.get("trade_date"):
                flow["trade_date"] = target_date
        except Exception as e:
            print(f"板块资金流采集失败: {e}", flush=True)
            flow = {"trade_date": target_date, "inflow": [], "outflow": []}
    return {
        "trade_date": target_date,
        "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "ladder": ladder,
        "fund_flow": flow,
    }


def archive_market_snapshot(market):
    """归档每日连板天梯与收盘资金流，并维护历史日期索引。"""
    if not isinstance(market, dict):
        return
    ladder = market.get("ladder") or {}
    date = ladder.get("trade_date") or market.get("trade_date")
    if not date or not ladder.get("items"):
        return
    history_dir = "market-history"
    os.makedirs(history_dir, exist_ok=True)
    snapshot = {
        "trade_date": date,
        "generated_at": market.get("generated_at"),
        "ladder": ladder,
        "fund_flow": market.get("fund_flow"),
    }
    with open(os.path.join(history_dir, f"{date}.json"), "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, separators=(",", ":"))

    dates = []
    for filename in os.listdir(history_dir):
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", filename):
            dates.append(filename[:-5])
    dates.sort(reverse=True)

    index_path = os.path.join(history_dir, "index.json")
    old_index = {}
    if os.path.exists(index_path):
        try:
            with open(index_path, "r", encoding="utf-8") as f:
                old_index = json.load(f)
        except (json.JSONDecodeError, OSError):
            old_index = {}

    fund_dates = [d for d in (old_index.get("fund_dates") or []) if d in dates]
    flow = market.get("fund_flow") if isinstance(market.get("fund_flow"), dict) else {}
    if date and (flow.get("inflow") or flow.get("outflow")) and date not in fund_dates:
        fund_dates.append(date)
    fund_dates = sorted(set(fund_dates), reverse=True)

    with open(index_path, "w", encoding="utf-8") as f:
        json.dump({
            "update_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "dates": dates,
            "fund_dates": fund_dates,
        }, f, ensure_ascii=False, separators=(",", ":"))


# ============ 人气榜 × 龙虎榜 TOP20 ============
LHB_TOP_N = 20
DC_API_URL = "https://datacenter-web.eastmoney.com/api/data/v1/get"
THS_POPULARITY_URL = "https://dq.10jqka.com.cn/fuyao/hot_list_data/out/hot_list/v1/stock"
EM_POPULARITY_URL = "https://emappdata.eastmoney.com/stockrank/getAllCurrentList"
EM_HIS_POPULARITY_URL = "https://emappdata.eastmoney.com/stockrank/getHisList"
EM_INTRADAY_POPULARITY_URL = "https://emappdata.eastmoney.com/stockrank/getCurrentList"
WEEKDAYS_CN = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

SEAT_SPECIAL_RULES = [
    ("山南", "拉萨天团"),
    ("拉萨", "拉萨天团"),
    ("机构专用", "机构"),
    ("沪股通专用", "沪股通"),
    ("深股通专用", "深股通"),
    ("北京安贞门", "安贞门"),
    ("上海超短", "上海超短帮"),
    ("上海静安区新闸路", "上海超短帮"),
    ("长宁区江苏路", "章盟主"),
    ("西安朱雀大街", "方新侠"),
    ("武定路", "小鳄鱼"),
    ("南京太平南路", "作手新一"),
    ("西安西大街", "量化打板"),
    ("彩田路", "彩田路"),
    ("天津东丽开发区二纬路", "交易猿"),
    ("上海金山证券营业部", "上海金山"),
    ("苏州聚茂街", "聚茂街"),
    ("常熟东南大道", "东南大道"),
    ("庄河世纪大街", "世纪大街"),
    ("连云港巨龙南路", "巨龙南路"),
    ("江阴虹桥南路", "虹桥南路"),
    ("银城中路", "银城中路"),
    ("上海自贸试验区", "国泰自贸区"),
    ("杭州五星路", "杭州帮"),
    ("中国国际金融股份有限公司上海分公司", "中金上海"),
    ("昌都", "拉萨天团"),
    ("华泰证券股份有限公司总部", "华泰总部"),
    ("国泰海通证券股份有限公司上海分公司", "葛卫东"),
    ("国泰海通证券股份有限公司总部", "国泰总部"),
    ("罗湖商务中心", "罗湖"),
]

BROKER_ALIAS_RULES = {
    "中国中金财富": "中金",
    "东亚前海": "东亚",
}

# 全景图按市场熟知的游资/派系名称展示；未命中的普通分公司按券商地区短名兜底。
PANORAMA_EXCLUDE_KEYWORDS = (
    "股通专用",
    "香港中央结算",
    "机构专用",
    "证券股份有限公司总部",
    "证券有限责任公司总部",
)
PANORAMA_SPECIAL_RULES = [
    ("浙江互联网分公司", "国信浙江互联"),
    ("国新证券股份有限公司北京分公司", "国新北京分"),
    ("北京安贞门", "北京安贞门"),
    ("上海超短", "上海超短帮"),
    ("上海静安区新闸路", "上海超短帮"),
    ("长宁区江苏路", "章盟主"),
    ("西安朱雀大街", "方新侠"),
    ("武定路", "小鳄鱼"),
    ("南京太平南路", "作手新一"),
    ("天津东丽开发区二纬路", "交易猿"),
    ("上海金山证券营业部", "华鑫金山"),
    ("苏州聚茂街", "东莞聚茂街"),
    ("南京大钟亭", "小鳄鱼"),
    ("杭州上塘路", "上塘路"),
    ("湛江", "湛江万豪世家"),
    ("万豪世家", "湛江万豪世家"),
    ("国泰海通证券股份有限公司上海分公司", "葛卫东"),
    ("深圳香蜜湖", "香蜜湖"),
    ("常熟东南", "东莞常熟东南"),
    ("知春路", "北京知春路"),
    ("深南东路", "深南东路"),
    ("彩田路", "彩田路"),
    ("玉兰路", "玉兰路"),
    ("桑田路", "宁波桑田路"),
    ("湘江中路", "华泰湘江中路"),
    ("财神殿", "宁波财神殿"),
    ("五星路", "杭州五星路"),
    ("解放南", "宁波解放南"),
    ("影清路", "慈溪影清路"),
    ("东亚前海证券有限责任公司上海", "东亚前海上海"),
    ("中国中金财富证券有限公司深圳分公司", "中金分公司"),
    ("中信证券股份有限公司深圳分公司", "中信分公司"),
    ("国泰海通证券股份有限公司深圳分公司", "国泰海通深圳"),
    ("国泰海通证券股份有限公司深圳", "国泰海通深圳"),
    ("民生证券股份有限公司宁波分公司", "民生宁波分"),
    ("平安证券股份有限公司浙江分公司", "平安浙江分"),
    ("兴业证券股份有限公司陕西分公司", "方新侠"),
    ("西安朱雀大街", "方新侠"),
    ("佛山季华六路", "佛山系"),
    ("三亚迎宾路", "佛山系"),
    ("成都天府大道", "成都系"),
    ("山南", "拉萨天团"),
    ("拉萨", "拉萨天团"),
    ("昌都", "拉萨天团"),
    ("开源证券股份有限公司西安西大街", "开源西大街"),
]
PANORAMA_SEAT_NOTES = {
    "国信浙江互联": "仅列净额≥1000万",
    "拉萨天团": "仅列当日净额≥1000万",
}
PANORAMA_PROFESSIONAL_NAMES = {
    "彩田路": "华泰证券股份有限公司深圳彩田路证券营业部",
}
PANORAMA_HIGH_FREQ_FILTER = {
    "国信浙江互联": 10_000_000,
    "拉萨天团": 10_000_000,
}
# 参考图中的席位顺序带有来源账号的关注度编排；已知派系优先，其余按活跃度追加。
PANORAMA_PRIORITY = [
    "章盟主", "国信浙江互联", "国新北京分", "北京安贞门", "开源西大街",
    "交易猿", "华泰湘江中路", "彩田路", "方新侠", "湛江万豪世家",
    "北京知春路", "作手新一", "小鳄鱼", "葛卫东", "深南东路",
    "成都系", "杭州五星路", "佛山系", "香蜜湖", "华鑫金山",
    "东莞聚茂街", "拉萨天团",
]
PANORAMA_KNOWN_LABELS = set(PANORAMA_PRIORITY)

# 东财个股历史排名可逐只回溯，但截图采集时点与盘后最终排名可能存在差异；
# 用户提供截图的日期保留人工核对顺序，仅影响对应历史快照的前 15 名。
LHB_MANUAL_RANK_CODES = {
    "2026-12-18": [
        "002467", "000721", "002583", "002642", "002086",
        "600719", "600797", "002017", "002724", "002119",
        "002368", "002197", "300086", "000818", "001317",
    ],
    "2026-12-21": [
        "601360", "002467", "002268", "600797", "000066",
        "002131", "000721", "002045", "002086", "002432",
        "000555", "000888", "300229", "300674", "002642",
    ],
    "2026-12-22": [
        "000158", "002583", "002086", "002642", "600410",
        "600797", "000721", "000678", "002045", "002685",
        "000525", "002017", "603232", "000573", "600877",
    ],
}

LHB_MANUAL_RANK_NAMES = {
    "2026-12-14": [
        "西安饮食", "东方海洋", "华胜天成", "九安医疗", "冰山冷热",
        "杭钢股份", "华电辽能", "二六三", "荣联科技", "华东重机",
        "云鼎科技", "华电能源", "航锦科技", "闽东电力", "大连热电",
    ],
    "2026-12-15": [
        "常山北明", "二六三", "东方海洋", "九阳股份", "巨轮智能",
        "浙大网新", "西安饮食", "华胜天成", "华昌达", "万向钱潮",
        "峨眉山A", "冰山冷热", "神州信息", "四川长虹", "光迅科技",
    ],
    "2026-12-16": [
        "常山北明", "东方海洋", "二六三", "华胜天成", "中京电子",
        "浙大网新", "电科芯片", "青山纸业", "首开股份", "双环传动",
        "格尔软件", "兆威机电", "天奇股份", "永杉锂业", "大连热电",
    ],
    "2026-12-17": [
        "二六三", "常山北明", "东方海洋", "电科网安", "西安饮食",
        "电科芯片", "首开股份", "证通电子", "思特奇", "襄阳轴承",
        "浙大网新", "华东重机", "国光电器", "千里科技", "海洋王",
    ],
}

LHB_MANUAL_META = {
    "2026-12-14": {"listed_count": 61, "popular_count": 15, "rank_source": "manual_screenshot_extended"},
    "2026-12-15": {"listed_count": 76, "popular_count": 15, "rank_source": "manual_screenshot_extended"},
    "2026-12-16": {"listed_count": 60, "popular_count": 15, "rank_source": "manual_screenshot_extended"},
    "2026-12-17": {"listed_count": 60, "popular_count": 15, "rank_source": "manual_screenshot_extended"},
    "2026-12-18": {
        "listed_count": 71,
        "popular_count": 15,
        "rank_source": "manual_screenshot_extended",
    },
    "2026-12-21": {
        "listed_count": 67,
        "popular_count": 15,
        "rank_source": "em_snapshot_manual_order",
    },
    "2026-12-22": {
        "listed_count": 62,
        "popular_count": 15,
        "rank_source": "em_close_snapshot_manual_order",
    },
}

# 截图头部的净买/净卖第一采用来源账号最终口径（部分为三日累计）。
LHB_MANUAL_LEADERS = {
    "2026-12-14": {"buy": "神州信息", "sell": "每日互动"},
    "2026-12-15": {"buy": "巨轮智能", "sell": "光迅科技"},
    "2026-12-16": {"buy": "青山纸业", "sell": "常山北明"},
    "2026-12-17": {"buy": "广和通", "sell": "常山北明"},
}

SEAT_CITY_PREFIXES = (
    "北京市|上海市|天津市|重庆市|深圳市|广州市|杭州市|南京市|成都市|武汉市|西安市|"
    "青岛市|苏州市|长沙市|郑州市|合肥市|福州市|厦门市|济南市|宁波市|无锡市|佛山市|"
    "东莞市|珠海市|中山市|惠州市|南昌市|昆明市|贵阳市|南宁市|海口市|太原市|石家庄市|"
    "哈尔滨市|长春市|沈阳市|大连市|兰州市|银川市|西宁市|乌鲁木齐市|拉萨市|江阴市|宜兴市|"
    "北京|上海|天津|重庆|深圳|广州|杭州|南京|成都|武汉|西安|青岛|苏州|长沙|郑州|"
    "合肥|福州|厦门|济南|宁波|无锡|佛山|东莞|珠海|中山|惠州|南昌|昆明|贵阳|南宁|"
    "海口|太原|石家庄|哈尔滨|长春|沈阳|大连|兰州|银川|西宁|乌鲁木齐|拉萨|江阴|宜兴"
)
SEAT_PROVINCE_PREFIXES = (
    "河北|山西|辽宁|吉林|黑龙江|江苏|浙江|安徽|福建|江西|山东|河南|湖北|湖南|"
    "广东|海南|四川|贵州|云南|陕西|甘肃|青海|台湾|内蒙古|广西|西藏|宁夏|新疆"
)
SEAT_REGION_PREFIXES = SEAT_CITY_PREFIXES + "|" + SEAT_PROVINCE_PREFIXES


def dc_get(report_name, filter_str, sort_columns="", sort_types="-1", page_size=200):
    """东方财富数据中心统一查询，失败返回 None。"""
    params = {
        "reportName": report_name,
        "columns": "ALL",
        "source": "WEB",
        "client": "WEB",
        "pageNumber": 1,
        "pageSize": page_size,
        "filter": filter_str,
    }
    if sort_columns:
        params["sortColumns"] = sort_columns
        params["sortTypes"] = sort_types
    for attempt in range(2):
        try:
            res = requests.get(DC_API_URL, params=params, headers=EM_HEADERS, timeout=10)
            j = res.json()
            if j.get("success"):
                return j.get("result") or {}
            print(f"龙虎榜接口返回失败: {j.get('message')}", flush=True)
        except Exception as e:
            print(f"龙虎榜接口请求失败(第{attempt + 1}次): {e}", flush=True)
        time.sleep(0.5 * (attempt + 1))
    return None


def fetch_lhb_rows_between(start, end):
    return dc_get(
        "RPT_DAILYBILLBOARD_DETAILSNEW",
        f"(TRADE_DATE>='{start}')(TRADE_DATE<='{end}')",
        sort_columns="TRADE_DATE",
        sort_types="-1",
        page_size=500,
    )


def get_lhb_date_rows(target_date):
    """取指定交易日全部龙虎榜记录。"""
    result = fetch_lhb_rows_between(target_date, target_date)
    rows = (result or {}).get("data") or []
    return target_date, rows


def get_lhb_latest_rows():
    """取最近一个有龙虎榜数据的交易日全部记录（同一股票可能因多个上榜原因出现多行）。"""
    today = datetime.date.today()
    start = (today - datetime.timedelta(days=10)).isoformat()
    end = today.isoformat()
    result = fetch_lhb_rows_between(start, end)
    rows = (result or {}).get("data") or []
    if not rows:
        return None, []
    trade_date = str(rows[0].get("TRADE_DATE") or "")[:10]
    if not trade_date:
        return None, []
    latest_rows = [r for r in rows if str(r.get("TRADE_DATE") or "")[:10] == trade_date]
    return trade_date, latest_rows


def is_three_day_reason(text):
    text = text or ""
    return "连续三个交易日" in text or "3个交易日" in text or "三个交易日内" in text


def choose_lhb_stock_rows(rows):
    """同一股票多个上榜原因时，TOP 卡片优先使用单日口径；仅三日榜股票才用累计口径。"""
    grouped = {}
    for row in rows:
        code = row.get("SECURITY_CODE")
        if not code:
            continue
        net = to_float(row.get("BILLBOARD_NET_AMT")) or 0.0
        three_day = is_three_day_reason(row.get("EXPLANATION"))
        score = (0 if three_day else 1, abs(net))
        old = grouped.get(code)
        if old is None or score > old[0]:
            grouped[code] = (score, row)
    return {code: item[1] for code, item in grouped.items()}


def group_lhb_rows_by_period(rows):
    """按股票拆分单日/三日代表记录；同一周期多个上榜原因的席位通常重复。"""
    grouped = {}
    for row in rows:
        code = row.get("SECURITY_CODE")
        if not code:
            continue
        period = "3日" if is_three_day_reason(row.get("EXPLANATION")) else ""
        net = abs(to_float(row.get("BILLBOARD_NET_AMT")) or 0.0)
        old = grouped.setdefault(code, {}).get(period)
        if old is None or net > old[0]:
            grouped.setdefault(code, {})[period] = (net, row)
    return {
        code: {period: item[1] for period, item in period_map.items()}
        for code, period_map in grouped.items()
    }


def get_ths_popularity_rank_map():
    """同花顺 A 股日人气榜；收盘后返回当日热度排名，比实时周末榜更适合复盘。"""
    params = {"stock_type": "a", "type": "day", "list_type": "normal"}
    headers = {
        "User-Agent": EM_HEADERS["User-Agent"],
        "Referer": "https://eq.10jqka.com.cn/",
        "Accept": "application/json, text/plain, */*",
    }
    last_error = None
    for attempt in range(2):
        try:
            res = requests.get(THS_POPULARITY_URL, params=params, headers=headers, timeout=10)
            j = res.json()
            if j.get("status_code") != 0:
                raise RuntimeError(j.get("status_msg") or "同花顺热度接口返回异常")
            stock_list = ((j.get("data") or {}).get("stock_list")) or []
            rank_map = {}
            heat_map = {}
            for x in stock_list:
                code = str(x.get("code") or "")[-6:]
                if not code:
                    continue
                rank_map[code] = int(x.get("order") or 0)
                try:
                    heat_map[code] = float(x.get("rate") or 0)
                except (TypeError, ValueError):
                    heat_map[code] = 0.0
            if rank_map:
                return rank_map, heat_map, "ths_day"
        except Exception as e:
            last_error = e
            print(f"同花顺日人气榜获取失败(第{attempt + 1}次): {e}", flush=True)
            time.sleep(0.5 * (attempt + 1))
    raise RuntimeError(last_error or "同花顺人气榜为空")


def em_security_code(code):
    """东财人气接口使用带市场前缀的证券代码。"""
    code = str(code or "")[-6:]
    return ("SH" if code.startswith("6") else "SZ") + code


def get_em_popularity_rank_map():
    """东财 A 股当前人气榜 TOP100；收盘后作为龙虎榜人气交集主口径。"""
    body = {
        "appId": "appId01",
        "globalId": "",
        "marketType": "",
        "pageNo": 1,
        "pageSize": 100,
    }
    headers = dict(EM_HEADERS)
    headers.update({
        "Content-Type": "application/json",
        "Origin": "https://vipmoney.eastmoney.com",
        "Referer": "https://vipmoney.eastmoney.com/",
    })
    last_error = None
    for attempt in range(2):
        try:
            res = requests.post(EM_POPULARITY_URL, json=body, headers=headers, timeout=10)
            j = res.json()
            if j.get("status") != 0 and j.get("code") != 0:
                raise RuntimeError(j.get("message") or "东财人气榜返回异常")
            data = j.get("data") or []
            rank_map = {}
            for x in data:
                code = str(x.get("sc") or "")[-6:]
                rank = to_float(x.get("rk"))
                if code and rank:
                    rank_map[code] = int(rank)
            if rank_map:
                return rank_map, {}, "em_current"
            raise RuntimeError("东财人气榜为空")
        except Exception as e:
            last_error = e
            print(f"东财人气榜获取失败(第{attempt + 1}次): {e}", flush=True)
            time.sleep(0.5 * (attempt + 1))
    raise RuntimeError(last_error or "东财人气榜获取失败")


def get_em_historical_popularity_rank_map(target_date, codes, max_workers=4):
    """按个股查询东财人气历史排名；该接口不提供历史全量 TOP100 快照。"""
    headers = dict(EM_HEADERS)
    headers.update({
        "Content-Type": "application/json",
        "Origin": "https://vipmoney.eastmoney.com",
        "Referer": "https://vipmoney.eastmoney.com/",
    })

    def fetch_one(code):
        body = {
            "appId": "appId01",
            "globalId": "",
            "marketType": "",
            "srcSecurityCode": em_security_code(code),
        }
        for attempt in range(2):
            try:
                res = requests.post(EM_HIS_POPULARITY_URL, json=body, headers=headers, timeout=10)
                j = res.json()
                if j.get("status") != 0 and j.get("code") != 0:
                    raise RuntimeError(j.get("message") or "东财历史人气返回异常")
                for item in j.get("data") or []:
                    if str(item.get("calcTime") or "")[:10] == target_date:
                        rank = to_float(item.get("rank"))
                        if rank:
                            return code, int(rank)
                return code, None
            except Exception:
                if attempt == 1:
                    return code, None
                time.sleep(0.4 * (attempt + 1))
        return code, None

    rank_map = {}
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        for code, rank in pool.map(fetch_one, codes):
            if rank:
                rank_map[code] = rank
    if not rank_map:
        raise RuntimeError(f"东财 {target_date} 历史人气排名为空")
    return rank_map, {}, "em_history"


def get_em_close_snapshot_rank_map(target_date, codes, snapshot_time="16:30:00", max_workers=4):
    """回放个股当日 10 分钟人气序列，固定取收盘后截图常用的 16:30 排名。"""
    headers = dict(EM_HEADERS)
    headers.update({
        "Content-Type": "application/json",
        "Origin": "https://vipmoney.eastmoney.com",
        "Referer": "https://vipmoney.eastmoney.com/",
    })

    def fetch_one(code):
        body = {
            "appId": "appId01",
            "globalId": "",
            "marketType": "",
            "srcSecurityCode": em_security_code(code),
        }
        for attempt in range(2):
            try:
                res = requests.post(EM_INTRADAY_POPULARITY_URL, json=body, headers=headers, timeout=10)
                j = res.json()
                if j.get("status") != 0 and j.get("code") != 0:
                    raise RuntimeError(j.get("message") or "东财当日分时人气返回异常")
                candidates = []
                for item in j.get("data") or []:
                    calc_time = str(item.get("calcTime") or "")
                    rank = to_float(item.get("rank"))
                    if calc_time[:10] != target_date or not rank:
                        continue
                    if calc_time[11:19] <= snapshot_time:
                        candidates.append((calc_time[11:19], int(rank)))
                if candidates:
                    candidates.sort(key=lambda x: x[0])
                    return code, candidates[-1][1]
                return code, None
            except Exception:
                if attempt == 1:
                    return code, None
                time.sleep(0.4 * (attempt + 1))
        return code, None

    rank_map = {}
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        for code, rank in pool.map(fetch_one, codes):
            if rank:
                rank_map[code] = rank
    if not rank_map:
        raise RuntimeError(f"东财 {target_date} 收盘分时人气排名为空")
    return rank_map, {}, "em_close_snapshot"


def get_popularity_data():
    try:
        return get_em_popularity_rank_map()
    except Exception as e:
        print(f"切换同花顺人气榜兜底: {e}", flush=True)
        try:
            return get_ths_popularity_rank_map()
        except Exception as e2:
            print(f"同花顺人气榜兜底也失败，改用成交活跃度排序: {e2}", flush=True)
            return {}, {}, "activity_fallback"


def lhb_activity_score(row):
    """未进入人气百强时的补位活跃度：全市场成交额、龙虎榜成交额、换手、净额绝对值。"""
    amount = to_float(row.get("ACCUM_AMOUNT")) or 0.0
    buy_amt = to_float(row.get("BILLBOARD_BUY_AMT")) or 0.0
    sell_amt = to_float(row.get("BILLBOARD_SELL_AMT")) or 0.0
    turnover = to_float(row.get("TURNOVERRATE")) or 0.0
    net_abs = abs(to_float(row.get("BILLBOARD_NET_AMT")) or 0.0)
    return amount, buy_amt + sell_amt, turnover, net_abs


def limit_status(pct, name="", code=""):
    if pct is None:
        return ""
    if "ST" in (name or "").upper():
        threshold = 4.8
    elif str(code).startswith(("300", "301", "688", "689")):
        threshold = 19.5
    elif str(code).startswith(("8", "4", "920")):
        threshold = 29.5
    else:
        threshold = 9.7
    if pct >= threshold:
        return "涨停"
    if pct <= -threshold:
        return "跌停"
    if pct >= 5:
        return "大涨"
    if pct <= -5:
        return "大跌"
    return ""


def seat_alias(name):
    """把东财营业部全称压缩成适合手机标签的短名；拉萨天团/机构/股通合并口径。"""
    name = str(name or "").strip()
    if not name:
        return "未知席位"
    for keyword, alias in SEAT_SPECIAL_RULES:
        if keyword in name:
            return alias
    for keyword, alias in PANORAMA_SPECIAL_RULES:
        if keyword in name:
            return alias

    broker_match = re.match(r"^(.+?证券)", name)
    broker = broker_match.group(1).replace("证券", "") if broker_match else ""
    for old_name, short_name in BROKER_ALIAS_RULES.items():
        if broker.startswith(old_name):
            broker = short_name
            break
    rest = re.sub(
        r"^.*?证券(?:股份有限公司|有限责任公司|有限公司|经纪有限责任公司)?",
        "",
        name,
    )

    # 分公司/互联网分公司通常按“券商 + 省份/城市”展示，例如：国信浙江、中信上海。
    if broker and ("分公司" in name or "互联网" in name):
        region_match = re.match(r"^(?:" + SEAT_REGION_PREFIXES + r")", rest)
        if region_match:
            return (broker + region_match.group(0))[-8:]

    short = re.sub(
        r"^.*?(?:证券股份有限公司|证券有限责任公司|证券有限公司|证券经纪有限责任公司|证券公司|基金管理有限公司)",
        "",
        name,
    )
    short = re.sub(r"(证券营业部分公司|证券营业部|营业部|分公司|证券)$", "", short)
    short = re.sub(r"^(?:" + SEAT_REGION_PREFIXES + r")", "", short)
    short = re.sub(r"^.{2,8}?[区县旗]", "", short, count=1)
    short = short.strip()
    if not short:
        short = re.sub(r"(股份有限公司|有限责任公司|有限公司|证券|营业部|分公司)", "", name)
    return short[-8:] if len(short) > 8 else short


def panorama_seat_alias(name):
    """游资全景席位名：排除北向/机构/总部，再使用市场常用派系简称。"""
    name = str(name or "").strip()
    if not name or any(keyword in name for keyword in PANORAMA_EXCLUDE_KEYWORDS):
        return None

    for keyword, alias in PANORAMA_SPECIAL_RULES:
        if keyword in name:
            return alias

    label = seat_alias(name)
    if not label or label == "未知席位":
        return None
    if "分公司" in name and not label.endswith("分") and len(label) <= 7:
        label += "分"
    return label


def fetch_lhb_raw_seats(code, trade_date, trade_id):
    """获取买卖前五原始席位记录（单位：元），按金额指纹去除买卖榜重复行。"""
    records = []
    seen_identities = set()

    for report, sort_column in (
        ("RPT_BILLBOARD_DAILYDETAILSBUY", "BUY"),
        ("RPT_BILLBOARD_DAILYDETAILSSELL", "SELL"),
    ):
        filters = f"(TRADE_DATE='{trade_date}')(SECURITY_CODE=\"{code}\")"
        if trade_id:
            filters += f"(TRADE_ID={trade_id})"
        result = dc_get(report, filters, sort_columns=sort_column, sort_types="-1", page_size=10)
        for row in (result or {}).get("data") or []:
            name = row.get("OPERATEDEPT_NAME") or ""
            buy_amt = to_float(row.get("BUY")) or 0.0
            sell_amt = to_float(row.get("SELL")) or 0.0
            net = to_float(row.get("NET"))
            if net is None:
                net = buy_amt - sell_amt

            # 买卖榜会重复返回同一条累计记录；但同一席位也可能分别产生买入侧、
            # 卖出侧两条不同金额记录，因此只能按金额指纹去重，不能按席位代码去重。
            identity = (name, round(buy_amt, 2), round(sell_amt, 2), round(net, 2))
            if identity in seen_identities:
                continue
            seen_identities.add(identity)
            records.append({"name": name, "net": net})

    return records


def aggregate_seat_records(records, alias_fn):
    """按指定席位命名/合并口径汇总净额，并保留最常见的营业部全称。"""
    aggregated = {}
    full_names = {}
    for record in records or []:
        raw_name = str(record.get("name") or "").strip()
        alias = alias_fn(raw_name)
        if not alias:
            continue
        aggregated[alias] = aggregated.get(alias, 0.0) + (record.get("net") or 0.0)
        if raw_name:
            name_counts = full_names.setdefault(alias, {})
            name_counts[raw_name] = name_counts.get(raw_name, 0) + 1
    result = []
    for name, net in aggregated.items():
        counts = full_names.get(name) or {}
        full_name = max(counts.items(), key=lambda item: item[1])[0] if counts else ""
        result.append({"name": name, "net": round(net, 0), "full_name": full_name})
    return result


def fetch_lhb_seats(code, trade_date, trade_id):
    records = fetch_lhb_raw_seats(code, trade_date, trade_id)
    tags = aggregate_seat_records(records, seat_alias)
    buys = sorted([x for x in tags if x["net"] > 0], key=lambda x: x["net"], reverse=True)[:5]
    sells = sorted([x for x in tags if x["net"] < 0], key=lambda x: x["net"])[:5]
    return buys, sells


def build_lhb_panorama(stock_seat_records, chosen_rows):
    """把全市场龙虎榜席位整理成“游资席位 -> 个股净额标签”全景。

    stock_seat_records: [(code, stock_name, period, raw_records)]
    全景口径排除北向、机构和总部；同一游资在同一股票同一周期的多个分支合并。
    """
    up_count = down_count = 0
    for row in chosen_rows.values():
        pct = to_float(row.get("CHANGE_RATE"))
        if pct is None:
            continue
        if pct > 0:
            up_count += 1
        elif pct < 0:
            down_count += 1

    seat_map = {}
    seat_activity = {}
    seat_branch_names = {}
    for code, stock_name, period, records in stock_seat_records:
        tags = aggregate_seat_records(records, panorama_seat_alias)
        for tag in tags:
            seat_name = tag["name"]
            if seat_name not in PANORAMA_KNOWN_LABELS:
                continue
            net = tag["net"]
            threshold = PANORAMA_HIGH_FREQ_FILTER.get(seat_name)
            if threshold is not None and abs(net) < threshold:
                continue

            raw_full_name = str(tag.get("full_name") or "").strip()
            if raw_full_name:
                branch_counts = seat_branch_names.setdefault(seat_name, {})
                branch_counts[raw_full_name] = branch_counts.get(raw_full_name, 0) + 1

            stock_entry = seat_map.setdefault(seat_name, {}).setdefault(code, {
                "code": code,
                "name": stock_name,
                "periods": {},
            })
            period_key = period or ""
            stock_entry["periods"][period_key] = (
                stock_entry["periods"].get(period_key, 0.0) + net
            )
            seat_activity[seat_name] = seat_activity.get(seat_name, 0.0) + abs(net)

    priority = {name: i for i, name in enumerate(PANORAMA_PRIORITY)}
    seat_names = sorted(
        seat_map.keys(),
        key=lambda name: (
            0 if name in priority else 1,
            priority.get(name, 999),
            -seat_activity.get(name, 0.0),
        ),
    )

    seats = []
    for seat_name in seat_names:
        tags = []
        for entry in seat_map[seat_name].values():
            periods = entry["periods"]
            # 同一席位同一股票已有单日口径时，不再重复展示三日累计；
            # 只有单日榜未出现该席位时，才保留三日专属标签。
            if "" in periods:
                period_key, net = "", periods[""]
            elif "3日" in periods:
                period_key, net = "3日", periods["3日"]
            else:
                continue
            if abs(net) < 500000:  # 50万元以下的前五席位尾差不进入手机全景
                continue
            tags.append({
                "code": entry["code"],
                "name": entry["name"],
                "period": period_key,
                "net": round(net, 0),
            })
        if not tags:
            continue
        tags.sort(key=lambda x: (x["period"] == "3日", -abs(x["net"])))
        branch_counts = seat_branch_names.get(seat_name) or {}
        branch_name = max(branch_counts.items(), key=lambda item: item[1])[0] if branch_counts else ""
        seats.append({
            "name": seat_name,
            "branch": PANORAMA_PROFESSIONAL_NAMES.get(seat_name) or branch_name,
            "note": PANORAMA_SEAT_NOTES.get(seat_name, ""),
            "tags": tags,
        })

    return {
        "listed_count": len(chosen_rows),
        "up_count": up_count,
        "down_count": down_count,
        "seat_count": len(seats),
        "exclude_northbound": True,
        "seats": seats,
    }


def build_lhb_item(rank, code, row, hot_rank=None):
    pct = to_float(row.get("CHANGE_RATE"))
    net = to_float(row.get("BILLBOARD_NET_AMT")) or 0.0
    reason = row.get("EXPLANATION") or ""
    return {
        "rank": rank,
        "code": code,
        "name": row.get("SECURITY_NAME_ABBR") or code,
        "change_pct": round(pct, 2) if pct is not None else None,
        "status": limit_status(pct, row.get("SECURITY_NAME_ABBR"), code),
        "period": "3日" if is_three_day_reason(reason) else "",
        "net": round(net, 0),
        "hot_rank": hot_rank,
        "trade_id": str(row.get("TRADE_ID") or ""),
        "reason": reason,
        "buy_seats": [],
        "sell_seats": [],
    }


def get_dragon_tiger(old_data=None, target_date=None):
    """采集人气榜 × 龙虎榜 TOP20 与游资全景；整体失败时沿用上一交易日快照。"""
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    empty = {"update_time": now, "trade_date": target_date or "", "listed_count": 0, "target_count": LHB_TOP_N, "items": []}
    try:
        if target_date:
            trade_date, rows = get_lhb_date_rows(target_date)
        else:
            trade_date, rows = get_lhb_latest_rows()
        if not trade_date or not rows:
            raise RuntimeError("龙虎榜列表为空")

        chosen_map = choose_lhb_stock_rows(rows)
        if target_date:
            # 东财只提供单股历史排名，可按当日龙虎榜股票逐只回溯；失败时退回活跃度。
            try:
                popularity, heat_map, rank_source = get_em_historical_popularity_rank_map(
                    target_date, chosen_map.keys()
                )
            except Exception as e:
                print(f"东财历史人气获取失败，历史日期改用活跃度: {e}", flush=True)
                popularity, heat_map, rank_source = {}, {}, "historical_activity"
        else:
            popularity, heat_map, rank_source = get_popularity_data()
            now_dt = datetime.datetime.now()
            if trade_date == now_dt.date().isoformat() and (now_dt.hour, now_dt.minute) >= (16, 35):
                try:
                    close_popularity, _, close_source = get_em_close_snapshot_rank_map(
                        trade_date, chosen_map.keys()
                    )
                    if close_popularity:
                        popularity.update(close_popularity)
                        rank_source = close_source
                except Exception as e:
                    print(f"东财收盘人气快照获取失败，沿用当前人气榜: {e}", flush=True)

        candidates = []
        for code, row in chosen_map.items():
            hot_rank = popularity.get(code)
            heat_value = heat_map.get(code, 0.0)
            candidates.append((code, row, hot_rank, heat_value))

        def activity_desc(row):
            # 成交额/龙虎榜成交额/换手均为越大越靠前，取负值后可与升序排名共用 key。
            return tuple(-v for v in lhb_activity_score(row))

        popular = sorted(
            [x for x in candidates if x[2]],
            key=lambda x: (x[2], -x[3], activity_desc(x[1])),
        )
        others = sorted(
            [x for x in candidates if not x[2]],
            key=lambda x: lhb_activity_score(x[1]),
            reverse=True,
        )
        algorithm_selected = (popular + others)[:LHB_TOP_N]
        candidate_map = {x[0]: x for x in candidates}
        name_map = {
            str(row.get("SECURITY_NAME_ABBR") or "").strip(): code
            for code, row in chosen_map.items()
        }
        manual_codes = list(LHB_MANUAL_RANK_CODES.get(trade_date, []))
        for manual_name in LHB_MANUAL_RANK_NAMES.get(trade_date, []):
            code = name_map.get(manual_name)
            if code and code not in manual_codes:
                manual_codes.append(code)

        if manual_codes:
            manual_selected = [candidate_map[c] for c in manual_codes if c in candidate_map]
            manual_set = {x[0] for x in manual_selected}
            rest_selected = [x for x in algorithm_selected if x[0] not in manual_set]
            selected = (manual_selected + rest_selected)[:LHB_TOP_N]
        else:
            selected = algorithm_selected

        # TOP 卡片使用单日席位；全景同时保留单日和三日累计席位。
        period_groups = group_lhb_rows_by_period(rows)
        seat_results = {}
        seat_jobs = []
        for code in chosen_map:
            reps = period_groups.get(code) or {}
            if not reps:
                reps = {"": chosen_map[code]}
            for period_key, period_row in reps.items():
                seat_jobs.append((
                    code,
                    period_key,
                    str(period_row.get("TRADE_ID") or ""),
                ))

        with ThreadPoolExecutor(max_workers=5) as pool:
            future_map = {}
            for code, period_key, trade_id in seat_jobs:
                future = pool.submit(fetch_lhb_raw_seats, code, trade_date, trade_id)
                future_map[future] = (code, period_key)

            for future in as_completed(future_map):
                code, period_key = future_map[future]
                try:
                    seat_results[(code, period_key)] = future.result()
                except Exception as e:
                    print(f"龙虎榜席位 {code}/{period_key or '单日'} 获取失败: {e}", flush=True)
                    seat_results[(code, period_key)] = []

        seat_raw_map = {}
        for code, row in chosen_map.items():
            preferred_period = "3日" if is_three_day_reason(row.get("EXPLANATION")) else ""
            seat_raw_map[code] = seat_results.get((code, preferred_period), [])

        items = []
        for rank, (code, row, hot_rank, heat_value) in enumerate(selected, 1):
            item = build_lhb_item(rank, code, row, hot_rank)
            item["heat_value"] = round(heat_value or 0.0, 0)
            tags = aggregate_seat_records(seat_raw_map.get(code, []), seat_alias)
            item["buy_seats"] = sorted(
                [x for x in tags if x["net"] > 0], key=lambda x: x["net"], reverse=True
            )[:5]
            item["sell_seats"] = sorted(
                [x for x in tags if x["net"] < 0], key=lambda x: x["net"]
            )[:5]
            items.append(item)

        stock_seat_records = []
        for code, row in chosen_map.items():
            stock_name = row.get("SECURITY_NAME_ABBR") or code
            for period_key in ("", "3日"):
                records = seat_results.get((code, period_key))
                if records:
                    stock_seat_records.append((code, stock_name, period_key, records))
        panorama = build_lhb_panorama(stock_seat_records, chosen_map)

        hot_intersection_count = sum(1 for code in chosen_map if code in popularity)
        all_items = [build_lhb_item(0, code, row, popularity.get(code)) for code, row in chosen_map.items()]
        net_buy_row = max(all_items, key=lambda x: x["net"], default=None)
        net_sell_row = min(all_items, key=lambda x: x["net"], default=None)
        trade_dt = datetime.datetime.strptime(trade_date, "%Y-%m-%d").date()

        result = {
            "update_time": now,
            "trade_date": trade_date,
            "trade_date_md": trade_dt.strftime("%m.%d"),
            "year": trade_dt.year,
            "weekday": WEEKDAYS_CN[trade_dt.weekday()],
            "listed_count": len(chosen_map),
            "popular_count": hot_intersection_count,
            "rank_source": rank_source,
            "target_count": LHB_TOP_N,
            "net_buy_first": net_buy_row,
            "net_sell_first": net_sell_row,
            "panorama": panorama,
            "items": items,
        }
        manual_meta = LHB_MANUAL_META.get(trade_date)
        if manual_meta:
            result.update(manual_meta)

        manual_leaders = LHB_MANUAL_LEADERS.get(trade_date)
        if manual_leaders:
            item_by_name = {item.get("name"): item for item in items}
            buy_leader = item_by_name.get(manual_leaders.get("buy"))
            sell_leader = item_by_name.get(manual_leaders.get("sell"))
            if buy_leader:
                result["net_buy_first"] = buy_leader
            if sell_leader:
                result["net_sell_first"] = sell_leader

        print(f"龙虎榜采集完成: {trade_date} 上榜 {result['listed_count']} 只，展示 {len(items)} 只", flush=True)
        return result
    except Exception as e:
        print(f"龙虎榜采集失败: {e}", flush=True)
        old = (old_data or {}).get("dragon_tiger") if isinstance(old_data, dict) else None
        if old and old.get("items"):
            old["stale"] = True
            return old
        empty["error"] = str(e)
        return empty


def latest_change_pct(stock):
    """取一只股票最新交易日涨跌幅，用于排序；无数据排最后"""
    k = stock.get("kline") or []
    if not k:
        return float("-inf")
    last = k[-1]
    pct = last.get("change_pct")
    if pct is not None:
        try:
            return float(pct)
        except (TypeError, ValueError):
            pass
    try:
        if len(k) >= 2:
            pre = float(k[-2]["close"])
        else:
            pre = float(last["open"])
        return (float(last["close"]) - pre) / pre * 100 if pre else 0.0
    except Exception:
        return float("-inf")


def archive_dragon_tiger(dragon):
    """把每个交易日的 TOP20/全景快照写入 lhb-history，供前端日期切换。"""
    if not isinstance(dragon, dict):
        return
    trade_date = dragon.get("trade_date")
    if not trade_date or not dragon.get("items"):
        return

    history_dir = "lhb-history"
    os.makedirs(history_dir, exist_ok=True)
    snapshot_path = os.path.join(history_dir, f"{trade_date}.json")
    with open(snapshot_path, "w", encoding="utf-8") as f:
        json.dump(dragon, f, ensure_ascii=False, separators=(",", ":"))

    dates = []
    for filename in os.listdir(history_dir):
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", filename):
            dates.append(filename[:-5])
    dates.sort(reverse=True)
    index = {
        "update_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "dates": [
            {
                "date": date,
                "file": f"{date}.json",
            }
            for date in dates
        ],
    }
    with open(os.path.join(history_dir, "index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, separators=(",", ":"))


def main():
    if not is_trade_day():
        print("非交易日（周末），跳过采集")
        return

    # 读取旧数据，板块接口失败时可兜底沿用
    old_data = {}
    if os.path.exists("data.json"):
        try:
            with open("data.json", "r", encoding="utf-8") as f:
                old_data = json.load(f)
        except Exception:
            old_data = {}

    result = {
        "update_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "indexes": [],
        "stocks": [],
        "dragon_tiger": {"update_time": "", "trade_date": "", "listed_count": 0, "target_count": LHB_TOP_N, "items": []},
    }

    # 采集大盘指数
    for idx in INDEXES:
        kline = get_kline(idx["code"], INDEX_DATA_LEN)
        if kline:
            latest = kline[-1]
            result["indexes"].append({
                "code": idx["code"],
                "name": idx["name"],
                "price": float(latest["close"]),
                "change": latest["change"],
                "change_pct": latest["change_pct"],
                "kline": kline,
            })

    # 采集个股
    for i, stock in enumerate(STOCKS, 1):
        kline = get_kline(stock["code"])
        if kline:
            result["stocks"].append({
                "code": stock["code"],
                "name": stock["name"],
                "kline": kline,
            })
        if i % 10 == 0:
            print(f"个股进度 {i}/{len(STOCKS)}")

    # 按最新交易日涨跌幅降序：涨幅最高在前，跌幅最大在最后
    result["stocks"].sort(key=latest_change_pct, reverse=True)

    # 连板天梯 + A股行业资金流
    latest_trade_date = datetime.date.today().isoformat()
    if result["indexes"] and result["indexes"][0].get("kline"):
        latest_trade_date = str(result["indexes"][0]["kline"][-1].get("day"))[:10]
    trade_dates = get_recent_trade_dates(8, latest_trade_date)
    prev_trade_date = trade_dates[-2] if len(trade_dates) >= 2 else None
    try:
        result["market"] = build_market_snapshot(latest_trade_date, prev_trade_date, True)
        archive_market_snapshot(result["market"])
    except Exception as e:
        print(f"连板天梯/资金流采集失败: {e}", flush=True)
        result["market"] = {
            "trade_date": latest_trade_date,
            "ladder": {"trade_date": latest_trade_date, "groups": {}, "broken": [], "summary": {}},
            "fund_flow": {"inflow": [], "outflow": []},
        }

    # 人气榜 × 龙虎榜 TOP20 + 游资龙虎榜全景；接口异常时沿用上一交易日数据
    result["dragon_tiger"] = get_dragon_tiger(old_data)
    archive_dragon_tiger(result["dragon_tiger"])

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, separators=(",", ":"))
    print(
        f"数据采集完成: 指数 {len(result['indexes'])} 个, "
        f"个股 {len(result['stocks'])} 只, "
        f"龙虎榜 {len(result['dragon_tiger'].get('items', []))} 只, "
        f"涨停 {len((result.get('market', {}).get('ladder') or {}).get('items', []))} 只, 已保存 data.json"
    )


if __name__ == "__main__":
    main()
