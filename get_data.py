import requests
import json
import datetime
import os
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
DATA_LEN = 60          # 个股/指数保留的日K条数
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


def get_kline(code):
    """获取单只股票/指数的日线数据（新浪），并计算涨跌额、涨跌幅"""
    url = "https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData"
    params = {"symbol": code, "scale": 240, "ma": "no", "datalen": DATA_LEN}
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


def get_sector_list():
    """获取全部行业板块当日资金流（按主力净流入降序，自动翻页）"""
    raw = []
    total = None
    for pn in range(1, 11):  # 最多10页，每页100
        params = {
            "pn": pn, "pz": 100, "po": 1, "np": 1,
            "fltt": 2, "invt": 2, "fid": "f62",
            "fs": "m:90 t:2",  # 行业板块
            "fields": "f12,f14,f3,f62,f184,f66,f72,f78,f84",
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
        })
    boards = [b for b in boards if b["code"] and b["name"]]
    # 翻页/去重（同一板块代码只保留一条）
    uniq = {}
    for b in boards:
        uniq[b["code"]] = b
    boards = list(uniq.values())
    boards.sort(key=lambda b: b["main"] if b["main"] is not None else float("-inf"), reverse=True)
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
        "sectors": {"update_time": "", "list": [], "history": {}},
    }

    # 采集大盘指数
    for idx in INDEXES:
        kline = get_kline(idx["code"])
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

    # 板块资金流改由浏览器 JSONP 实时获取；Actions 仅保留上次快照作为前端失败兜底，
    # 避免 GitHub 服务器 IP 被东方财富限流导致整个采集任务变慢或失败。
    old_sectors = old_data.get("sectors") if isinstance(old_data, dict) else None
    if old_sectors and old_sectors.get("list"):
        old_sectors["client_fetch"] = True
        old_sectors.pop("stale", None)
        result["sectors"] = old_sectors
    else:
        result["sectors"] = {"update_time": "", "client_fetch": True, "list": [], "history": {}}

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, separators=(",", ":"))
    print(f"数据采集完成: 指数 {len(result['indexes'])} 个, 个股 {len(result['stocks'])} 只, 已保存 data.json")


if __name__ == "__main__":
    main()
