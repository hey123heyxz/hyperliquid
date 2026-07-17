"""短线信号 → Grid 参数适配器 v2

读取短线合约系统的技术面/情绪面/消息面信号，输出 grid 策略的动态调参建议。
新增：紧急平仓信号、方向偏移、新闻面驱动。
"""
import json
import os
import logging
from datetime import datetime, timezone
from typing import Dict, Optional

logger = logging.getLogger(__name__)

# 短线系统数据路径
SHORT_TERM_DATA = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "short-term", "data"
)
SIGNAL_FILE = os.path.join(SHORT_TERM_DATA, "signal.json")
SENTIMENT_FILE = os.path.join(SHORT_TERM_DATA, "sentiment.json")
MARKET_FILE = os.path.join(SHORT_TERM_DATA, "market_snapshot.json")
NEWS_FILE = os.path.join(SHORT_TERM_DATA, "news.json")
EXTRA_FILE = os.path.join(SHORT_TERM_DATA, "extra_data.json")

# 信号过期时间
SIGNAL_MAX_AGE = 7200  # 2小时
NEWS_MAX_AGE = 14400   # 4小时


def _load_json(path: str) -> Optional[Dict]:
    try:
        with open(path, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        logger.debug(f"Failed to load {path}: {e}")
        return None


def _is_fresh(data: Dict, max_age: int = SIGNAL_MAX_AGE) -> bool:
    ts_str = data.get("timestamp")
    if not ts_str:
        return False
    try:
        ts = datetime.fromisoformat(ts_str)
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        age = (datetime.now(timezone.utc) - ts).total_seconds()
        return age < max_age
    except Exception:
        return False


def get_grid_adjustment() -> Dict:
    """获取当前信号对 grid 的调参建议

    Returns:
        {
            "spread_mult": float,      # spread 乘数
            "notional_mult": float,    # notional 乘数
            "pause": bool,             # 暂停挂新单
            "close_position": bool,    # 建议立即平仓
            "bias": str,               # "long" / "short" / "neutral" — 方向偏移
            "reason": str,
        }
    """
    signal = _load_json(SIGNAL_FILE)
    sentiment = _load_json(SENTIMENT_FILE)
    market = _load_json(MARKET_FILE)
    news = _load_json(NEWS_FILE)
    extra = _load_json(EXTRA_FILE)

    result = {
        "spread_mult": 1.0,
        "notional_mult": 1.0,
        "pause": False,
        "close_position": False,
        "bias": "neutral",
        "reason": "默认参数",
    }
    reasons = []

    # ── 1. Fear & Greed ──
    if sentiment and _is_fresh(sentiment):
        fg = sentiment.get("fear_greed_index", {}).get("value")
        if fg is not None:
            if fg <= 10:
                result["spread_mult"] *= 1.3
                result["notional_mult"] *= 0.7
                reasons.append(f"FG={fg}极度恐慌")
            elif fg <= 25:
                result["spread_mult"] *= 1.15
                result["notional_mult"] *= 0.85
                reasons.append(f"FG={fg}恐慌")
            elif fg >= 80:
                result["spread_mult"] *= 1.2
                result["notional_mult"] *= 0.8
                reasons.append(f"FG={fg}极度贪婪")
            elif fg >= 60:
                result["spread_mult"] *= 0.9
                result["notional_mult"] *= 1.1
                reasons.append(f"FG={fg}贪婪，市场活跃")

    # ── 2. 布林带波动率 ──
    if market and _is_fresh(market):
        try:
            bb = market.get("timeframes", {}).get("1h", {}).get(
                "indicators", {}
            ).get("bollinger_bands", {})
            upper = bb.get("upper", 0)
            lower = bb.get("lower", 0)
            middle = bb.get("middle", 0)
            if middle > 0:
                bb_width = (upper - lower) / middle
                if bb_width > 0.03:
                    result["spread_mult"] *= 1.2
                    reasons.append(f"BB宽{bb_width:.2%}高波动")
                elif bb_width < 0.01:
                    result["spread_mult"] *= 0.85
                    reasons.append(f"BB窄{bb_width:.2%}低波动")
        except Exception:
            pass

    # ── 3. 技术面趋势（核心改进）──
    if signal and _is_fresh(signal):
        trend = signal.get("trend_analysis", {})
        advice = signal.get("trading_advice", {})

        # 多时间框架共振
        resonance = trend.get("resonance", {})
        aligned = resonance.get("aligned_count", 0)
        dominant = resonance.get("dominant_direction", "neutral")

        # 4h 趋势
        tf_4h = trend.get("timeframes", {}).get("4h", {})
        tf_4h_dir = tf_4h.get("direction", "neutral")
        tf_4h_score = abs(tf_4h.get("score", 0))

        # 信号得分
        long_score = signal.get("entry_signals", {}).get("long", {}).get("score", 0)
        short_score = signal.get("entry_signals", {}).get("short", {}).get("score", 0)

        # 方向偏移：影响网格挂单的偏移
        if aligned >= 2 and dominant == "bull":
            result["bias"] = "long"
            reasons.append(f"多头共振({aligned}/3)")
        elif aligned >= 2 and dominant == "bear":
            result["bias"] = "short"
            reasons.append(f"空头共振({aligned}/3)")

        # 强趋势 → 做市不利，降仓位
        if tf_4h_score >= 7:
            result["notional_mult"] *= 0.6
            reasons.append(f"4h强趋势(score={tf_4h_score})降仓位")
        elif tf_4h_score >= 5:
            result["notional_mult"] *= 0.8
            reasons.append(f"4h中等趋势(score={tf_4h_score})")

        # 极强单边信号 → 建议平仓
        action = advice.get("action", "WAIT")
        score = advice.get("score", 0)
        if action in ("LONG", "SHORT") and score > 6 and not advice.get("is_counter_trend"):
            result["close_position"] = True
            result["pause"] = True
            reasons.append(f"强{action}信号(score={score:.1f})，建议平仓暂停")

    # ── 4. 新闻面（新增）──
    if news and _is_fresh(news, NEWS_MAX_AGE):
        news_sentiment = news.get("sentiment", "neutral")
        major_events = news.get("major_events", [])

        # 检查高影响事件
        high_impact_bearish = ["监管", "暴雷", "清算", "崩盘", "hack", "ban"]
        high_impact_bullish = ["etf", "降息", "战略储备", "approval"]

        has_major_bearish = False
        has_major_bullish = False
        for evt in major_events[:5]:
            text = (evt.get("event", "") + evt.get("description", "")).lower()
            if any(kw in text for kw in high_impact_bearish):
                has_major_bearish = True
            if any(kw in text for kw in high_impact_bullish):
                has_major_bullish = True

        if has_major_bearish and not has_major_bullish:
            result["spread_mult"] *= 1.2
            result["notional_mult"] *= 0.7
            reasons.append("重大利空新闻，加宽spread降仓位")
        elif has_major_bullish and not has_major_bearish:
            result["notional_mult"] *= 1.1
            reasons.append("重大利好新闻，略增仓位")

        # 新闻情绪整体偏空 → 保守
        if news_sentiment == "negative":
            result["spread_mult"] *= 1.1
            reasons.append("新闻面偏空")

    # ── 5. 扩展数据（CoinGecko/DefiLlama）──
    if extra and _is_fresh(extra, NEWS_MAX_AGE):
        ctx = extra.get("market_context", {})
        bias = ctx.get("overall_bias", "中性")

        btc = extra.get("coingecko_btc")
        if btc:
            pct_7d = btc.get("price_change_7d_pct", 0)
            # 7日跌幅超过15% → 极端行情，保守
            if pct_7d < -15:
                result["spread_mult"] *= 1.3
                result["notional_mult"] *= 0.6
                reasons.append(f"BTC 7d跌{pct_7d:.1f}%极端行情")
            elif pct_7d < -10:
                result["spread_mult"] *= 1.15
                reasons.append(f"BTC 7d跌{pct_7d:.1f}%")
            elif pct_7d > 15:
                result["spread_mult"] *= 1.15
                reasons.append(f"BTC 7d涨{pct_7d:.1f}%波动大")

    # ── 限幅 ──
    result["spread_mult"] = max(0.7, min(2.0, result["spread_mult"]))
    result["notional_mult"] = max(0.4, min(1.3, result["notional_mult"]))

    if reasons:
        result["reason"] = " | ".join(reasons)

    return result
