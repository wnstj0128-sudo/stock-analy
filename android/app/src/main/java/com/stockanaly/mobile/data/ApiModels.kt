package com.stockanaly.mobile.data

import org.json.JSONArray
import org.json.JSONObject

data class HealthStatus(
    val status: String,
    val service: String,
    val actualDataConfigured: Boolean,
    val accountConfigured: Boolean,
    val tradingEnabled: Boolean,
    val dataUnavailableMessage: String,
)

data class ScreenerQuery(
    val baseUrl: String,
    val symbols: List<String>,
    val condition: String,
    val requireVolumeIncrease: Boolean,
    val rsiWarningLevel: Double,
)

data class ScreenerRow(
    val symbol: String,
    val name: String,
    val market: String,
    val sector: String?,
    val theme: String?,
    val condition: String,
    val score: Double,
    val probability: Double,
    val close: Double,
    val changeRate: Double,
    val volume: Long,
    val verdict: String,
    val scoreTone: String,
    val passedConditions: List<String>,
    val warningConditions: List<String>,
    val conditionChecks: List<ConditionCheck>,
    val dataDate: String?,
    val dataSource: String,
    val chartPoints: List<ChartPoint>,
    val breakoutMarker: BreakoutMarker?,
)

data class ConditionCheck(
    val title: String,
    val summary: String,
    val passed: Boolean,
    val status: String,
    val actual: String?,
    val benchmark: String?,
    val detail: String?,
)

data class ChartPoint(
    val date: String,
    val open: Double,
    val high: Double,
    val low: Double,
    val close: Double,
    val ma5: Double,
    val ma20: Double,
    val ma60: Double,
    val ma120: Double,
    val breakout: Boolean,
)

data class BreakoutMarker(
    val label: String,
    val date: String,
    val price: Double,
)

fun parseHealth(json: String): HealthStatus {
    val root = JSONObject(json)
    return HealthStatus(
        status = root.optString("status", "unknown"),
        service = root.optString("service", "Stock AI Analyzer"),
        actualDataConfigured = root.optBoolean("actual_data_configured", false),
        accountConfigured = root.optBoolean("account_configured", false),
        tradingEnabled = root.optBoolean("trading_enabled", false),
        dataUnavailableMessage = root.optString("data_unavailable_message"),
    )
}

fun parseScreenerRows(json: String): List<ScreenerRow> {
    val array = JSONArray(json)
    return List(array.length()) { index ->
        val item = array.getJSONObject(index)
        ScreenerRow(
            symbol = item.optString("symbol"),
            name = item.optString("name", "종목명 조회 필요"),
            market = item.optString("market"),
            sector = item.optNullableString("sector"),
            theme = item.optNullableString("theme"),
            condition = item.optString("condition"),
            score = item.optDouble("score", 0.0),
            probability = item.optDouble("probability", 0.0),
            close = item.optDouble("close", 0.0),
            changeRate = item.optDouble("change_rate", 0.0),
            volume = item.optLong("volume", 0L),
            verdict = item.optString("verdict", "관찰"),
            scoreTone = item.optString("score_tone", "watch"),
            passedConditions = item.optJSONArray("passed_conditions").toStringList(),
            warningConditions = item.optJSONArray("warning_conditions").toStringList(),
            conditionChecks = item.optJSONArray("condition_checks").toConditionChecks(),
            dataDate = item.optNullableString("data_date"),
            dataSource = item.optString("data_source", "Toss API"),
            chartPoints = item.optJSONArray("chart_points").toChartPoints(),
            breakoutMarker = item.optJSONObject("breakout_marker")?.toBreakoutMarker(),
        )
    }
}

fun ScreenerQuery.toRequestJson(): String {
    return JSONObject()
        .put("symbols", JSONArray(symbols))
        .put("condition", condition)
        .put("min_trading_value", 0)
        .put("rsi_min", 0)
        .put("rsi_max", 100)
        .put("ma_alignment", false)
        .put("ma_period", 5)
        .put("confirm_previous", true)
        .put("require_volume_increase", requireVolumeIncrease)
        .put("volume_ma_period", 5)
        .put("prefer_above_ma20", true)
        .put("rsi_warning_level", rsiWarningLevel)
        .toString()
}

private fun JSONArray?.toStringList(): List<String> {
    if (this == null) return emptyList()
    return List(length()) { index -> optString(index) }.filter { it.isNotBlank() }
}

private fun JSONArray?.toConditionChecks(): List<ConditionCheck> {
    if (this == null) return emptyList()
    return List(length()) { index ->
        val item = getJSONObject(index)
        ConditionCheck(
            title = item.optString("title"),
            summary = item.optString("summary"),
            passed = item.optBoolean("passed", false),
            status = item.optString("status", "info"),
            actual = item.optNullableString("actual"),
            benchmark = item.optNullableString("benchmark"),
            detail = item.optNullableString("detail"),
        )
    }
}

private fun JSONArray?.toChartPoints(): List<ChartPoint> {
    if (this == null) return emptyList()
    return List(length()) { index ->
        val item = getJSONObject(index)
        ChartPoint(
            date = item.optString("date"),
            open = item.optDouble("open", 0.0),
            high = item.optDouble("high", 0.0),
            low = item.optDouble("low", 0.0),
            close = item.optDouble("close", 0.0),
            ma5 = item.optDouble("ma5", 0.0),
            ma20 = item.optDouble("ma20", 0.0),
            ma60 = item.optDouble("ma60", 0.0),
            ma120 = item.optDouble("ma120", 0.0),
            breakout = item.optBoolean("breakout", false),
        )
    }
}

private fun JSONObject.toBreakoutMarker(): BreakoutMarker {
    return BreakoutMarker(
        label = optString("label", "5일선 돌파"),
        date = optString("date"),
        price = optDouble("price", 0.0),
    )
}

private fun JSONObject.optNullableString(name: String): String? {
    if (!has(name) || isNull(name)) return null
    return optString(name).takeIf { it.isNotBlank() }
}
