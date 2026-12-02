package com.stockanaly.mobile.ui.components

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.size
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.stockanaly.mobile.data.BreakoutMarker
import com.stockanaly.mobile.data.ChartPoint
import kotlin.math.abs
import kotlin.math.max

private val Ma5Color = Color(0xFF0064FF)
private val Ma20Color = Color(0xFF00A887)
private val Ma60Color = Color(0xFFFFB020)
private val Ma120Color = Color(0xFF6F7785)
private val UpColor = Color(0xFFE5484D)
private val DownColor = Color(0xFF0064FF)

@Composable
fun MovingAverageChart(
    points: List<ChartPoint>,
    marker: BreakoutMarker?,
    modifier: Modifier = Modifier,
) {
    Column(modifier = modifier.fillMaxWidth()) {
        Canvas(
            modifier = Modifier
                .fillMaxWidth()
                .height(220.dp),
        ) {
            if (points.size < 2) return@Canvas
            val values = points.flatMap {
                listOf(it.high, it.low, it.ma5, it.ma20, it.ma60, it.ma120)
            }.filter { it > 0 }
            val minValue = values.minOrNull() ?: return@Canvas
            val maxValue = values.maxOrNull() ?: return@Canvas
            val paddingX = 18.dp.toPx()
            val paddingTop = 12.dp.toPx()
            val paddingBottom = 18.dp.toPx()
            val chartWidth = size.width - paddingX * 2
            val chartHeight = size.height - paddingTop - paddingBottom
            val range = max(maxValue - minValue, 1.0)

            fun xAt(index: Int): Float {
                return paddingX + chartWidth * (index.toFloat() / (points.lastIndex.toFloat()))
            }

            fun yAt(value: Double): Float {
                val normalized = ((value - minValue) / range).toFloat()
                return paddingTop + chartHeight * (1f - normalized)
            }

            repeat(4) { index ->
                val y = paddingTop + chartHeight * (index / 3f)
                drawLine(
                    color = Color(0xFFE5E8EE),
                    start = Offset(paddingX, y),
                    end = Offset(size.width - paddingX, y),
                    strokeWidth = 1.dp.toPx(),
                )
            }

            val candleWidth = max(3.dp.toPx(), chartWidth / points.size * 0.42f)
            points.forEachIndexed { index, point ->
                val x = xAt(index)
                val rising = point.close >= point.open
                val candleColor = if (rising) UpColor else DownColor
                drawLine(
                    color = candleColor.copy(alpha = 0.7f),
                    start = Offset(x, yAt(point.high)),
                    end = Offset(x, yAt(point.low)),
                    strokeWidth = 1.dp.toPx(),
                )
                val top = yAt(max(point.open, point.close))
                val bottom = yAt(kotlin.math.min(point.open, point.close))
                drawRoundRect(
                    color = candleColor.copy(alpha = 0.68f),
                    topLeft = Offset(x - candleWidth / 2, top),
                    size = Size(candleWidth, max(abs(bottom - top), 2.dp.toPx())),
                    cornerRadius = CornerRadius(2.dp.toPx(), 2.dp.toPx()),
                )
            }

            fun drawSeries(selector: (ChartPoint) -> Double, color: Color, widthDp: Float = 2f) {
                val path = Path()
                points.forEachIndexed { index, point ->
                    val y = yAt(selector(point))
                    val x = xAt(index)
                    if (index == 0) path.moveTo(x, y) else path.lineTo(x, y)
                }
                drawPath(
                    path = path,
                    color = color,
                    style = Stroke(width = widthDp.dp.toPx(), cap = StrokeCap.Round),
                )
            }

            drawSeries({ it.ma120 }, Ma120Color, 1.4f)
            drawSeries({ it.ma60 }, Ma60Color, 1.6f)
            drawSeries({ it.ma20 }, Ma20Color, 1.8f)
            drawSeries({ it.ma5 }, Ma5Color, 2.2f)

            val markerIndex = points.indexOfLast { point ->
                point.breakout || marker?.date == point.date
            }
            if (markerIndex >= 0) {
                val point = points[markerIndex]
                val x = xAt(markerIndex)
                val y = yAt(marker?.price ?: point.ma5)
                drawCircle(color = Color.White, radius = 7.dp.toPx(), center = Offset(x, y))
                drawCircle(color = Ma5Color, radius = 5.dp.toPx(), center = Offset(x, y))
            }
        }

        Spacer(modifier = Modifier.height(8.dp))
        Row(
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            ChartLegend("5일선", Ma5Color)
            ChartLegend("20일선", Ma20Color)
            ChartLegend("60일선", Ma60Color)
            ChartLegend("120일선", Ma120Color)
        }
        if (marker != null) {
            Text(
                text = "${marker.label} · ${marker.date} · ${marker.price.formatPrice()}",
                color = Ma5Color,
                fontSize = 12.sp,
                fontWeight = FontWeight.SemiBold,
            )
        }
    }
}

@Composable
private fun ChartLegend(label: String, color: Color) {
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(5.dp),
    ) {
        Canvas(modifier = Modifier.size(width = 16.dp, height = 3.dp)) {
            drawLine(
                color = color,
                start = Offset(0f, size.height / 2),
                end = Offset(size.width, size.height / 2),
                strokeWidth = size.height,
                cap = StrokeCap.Round,
            )
        }
        Text(
            text = label,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            fontSize = 12.sp,
        )
    }
}

private fun Double.formatPrice(): String = "%,.0f".format(this)
