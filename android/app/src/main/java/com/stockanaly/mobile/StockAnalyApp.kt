@file:OptIn(androidx.compose.foundation.layout.ExperimentalLayoutApi::class)

package com.stockanaly.mobile

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.KeyboardArrowRight
import androidx.compose.material.icons.rounded.CheckCircle
import androidx.compose.material.icons.rounded.Close
import androidx.compose.material.icons.rounded.Info
import androidx.compose.material.icons.rounded.Refresh
import androidx.compose.material.icons.rounded.Search
import androidx.compose.material.icons.rounded.Settings
import androidx.compose.material.icons.rounded.Tune
import androidx.compose.material.icons.rounded.Warning
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Slider
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import com.stockanaly.mobile.data.ConditionCheck
import com.stockanaly.mobile.data.HealthStatus
import com.stockanaly.mobile.data.ScreenerRow
import com.stockanaly.mobile.ui.ScreenerUiState
import com.stockanaly.mobile.ui.ScreenerViewModel
import com.stockanaly.mobile.ui.StrategyOption
import com.stockanaly.mobile.ui.components.MovingAverageChart
import java.text.NumberFormat
import java.util.Locale

@Composable
fun StockAnalyApp(viewModel: ScreenerViewModel = viewModel()) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    StockAnalyScreen(
        state = state,
        onBaseUrlChange = viewModel::updateBaseUrl,
        onSymbolsChange = viewModel::updateSymbols,
        onStrategySelect = viewModel::selectStrategy,
        onRequireVolumeChange = viewModel::updateRequireVolumeIncrease,
        onRsiWarningChange = viewModel::updateRsiWarningLevel,
        onHealthCheck = viewModel::checkHealth,
        onSearch = viewModel::search,
        onRowClick = viewModel::showDetail,
        onCloseDetail = viewModel::closeDetail,
    )
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun StockAnalyScreen(
    state: ScreenerUiState,
    onBaseUrlChange: (String) -> Unit,
    onSymbolsChange: (String) -> Unit,
    onStrategySelect: (String) -> Unit,
    onRequireVolumeChange: (Boolean) -> Unit,
    onRsiWarningChange: (Float) -> Unit,
    onHealthCheck: () -> Unit,
    onSearch: () -> Unit,
    onRowClick: (ScreenerRow) -> Unit,
    onCloseDetail: () -> Unit,
) {
    Scaffold(
        topBar = {
            TopAppBar(
                title = {
                    Column {
                        Text("조건검색", fontWeight = FontWeight.Bold)
                        Text(
                            "확률 기반 참고 정보",
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            fontSize = 12.sp,
                        )
                    }
                },
                actions = {
                    IconButton(onClick = onHealthCheck) {
                        Icon(Icons.Rounded.Refresh, contentDescription = "서버 확인")
                    }
                },
            )
        },
    ) { padding ->
        LazyColumn(
            modifier = Modifier
                .fillMaxSize()
                .background(MaterialTheme.colorScheme.background)
                .padding(padding),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            item {
                HeaderPanel(
                    health = state.health,
                    baseUrl = state.baseUrl,
                    onBaseUrlChange = onBaseUrlChange,
                    onHealthCheck = onHealthCheck,
                )
            }
            item {
                StrategySection(
                    strategies = state.strategies,
                    selectedStrategyId = state.selectedStrategyId,
                    onStrategySelect = onStrategySelect,
                )
            }
            item {
                ConditionPanel(
                    symbols = state.symbols,
                    requireVolumeIncrease = state.requireVolumeIncrease,
                    rsiWarningLevel = state.rsiWarningLevel,
                    onSymbolsChange = onSymbolsChange,
                    onRequireVolumeChange = onRequireVolumeChange,
                    onRsiWarningChange = onRsiWarningChange,
                    onSearch = onSearch,
                    isLoading = state.isLoading,
                )
            }
            if (state.message != null) {
                item {
                    MessageBanner(message = state.message)
                }
            }
            item {
                ResultHeader(count = state.rows.size)
            }
            if (state.isLoading) {
                item {
                    LoadingPanel()
                }
            } else if (state.rows.isEmpty()) {
                item {
                    EmptyPanel(onSearch = onSearch)
                }
            } else {
                items(state.rows, key = { it.symbol }) { row ->
                    ResultCard(row = row, onClick = { onRowClick(row) })
                }
            }
            item {
                Spacer(modifier = Modifier.height(16.dp))
            }
        }
    }

    state.selectedRow?.let { row ->
        DetailDialog(row = row, onDismiss = onCloseDetail)
    }
}

@Composable
private fun HeaderPanel(
    health: HealthStatus?,
    baseUrl: String,
    onBaseUrlChange: (String) -> Unit,
    onHealthCheck: () -> Unit,
) {
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 18.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Row(
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
            modifier = Modifier.fillMaxWidth(),
        ) {
            Column {
                Text("서버 연결", fontSize = 13.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                Text(
                    health?.service ?: "로컬 PC 서버",
                    fontSize = 22.sp,
                    fontWeight = FontWeight.Bold,
                )
            }
            StatusPill(health)
        }
        OutlinedTextField(
            value = baseUrl,
            onValueChange = onBaseUrlChange,
            leadingIcon = { Icon(Icons.Rounded.Settings, contentDescription = null) },
            label = { Text("서버 주소") },
            supportingText = { Text("실기기: http://PC-IP:8000 · 에뮬레이터: http://10.0.2.2:8000") },
            singleLine = true,
            modifier = Modifier.fillMaxWidth(),
        )
        OutlinedButton(onClick = onHealthCheck, modifier = Modifier.fillMaxWidth()) {
            Icon(Icons.Rounded.Refresh, contentDescription = null, modifier = Modifier.size(18.dp))
            Spacer(modifier = Modifier.width(8.dp))
            Text("서버 상태 확인")
        }
    }
}

@Composable
private fun StatusPill(health: HealthStatus?) {
    val configured = health?.actualDataConfigured == true
    val color = when {
        health == null -> MaterialTheme.colorScheme.surfaceVariant
        configured -> Color(0xFFE7F8F1)
        else -> Color(0xFFFFF4D8)
    }
    val textColor = when {
        health == null -> MaterialTheme.colorScheme.onSurfaceVariant
        configured -> Color(0xFF00815F)
        else -> Color(0xFF865700)
    }
    val label = when {
        health == null -> "확인 전"
        configured -> "실제 데이터"
        else -> "API 설정 필요"
    }
    Surface(color = color, shape = MaterialTheme.shapes.small) {
        Row(
            modifier = Modifier.padding(horizontal = 10.dp, vertical = 7.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(5.dp),
        ) {
            Icon(
                imageVector = if (configured) Icons.Rounded.CheckCircle else Icons.Rounded.Info,
                contentDescription = null,
                tint = textColor,
                modifier = Modifier.size(16.dp),
            )
            Text(label, color = textColor, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
        }
    }
}

@Composable
private fun StrategySection(
    strategies: List<StrategyOption>,
    selectedStrategyId: String,
    onStrategySelect: (String) -> Unit,
) {
    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        SectionTitle("전략 프리셋", "조건의 의미를 먼저 보고 선택합니다.")
        LazyRow(
            contentPadding = androidx.compose.foundation.layout.PaddingValues(horizontal = 18.dp),
            horizontalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            items(strategies, key = { it.id }) { strategy ->
                StrategyCard(
                    strategy = strategy,
                    selected = strategy.id == selectedStrategyId,
                    onClick = { onStrategySelect(strategy.id) },
                )
            }
        }
    }
}

@Composable
private fun StrategyCard(strategy: StrategyOption, selected: Boolean, onClick: () -> Unit) {
    Surface(
        modifier = Modifier
            .width(260.dp)
            .clickable(onClick = onClick),
        shape = MaterialTheme.shapes.medium,
        color = if (selected) Color(0xFFEFF5FF) else MaterialTheme.colorScheme.surface,
        border = BorderStroke(
            width = 1.dp,
            color = if (selected) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.outline,
        ),
    ) {
        Column(
            modifier = Modifier.padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    strategy.title,
                    modifier = Modifier.weight(1f),
                    fontSize = 18.sp,
                    fontWeight = FontWeight.Bold,
                )
                if (selected) {
                    Icon(
                        Icons.Rounded.CheckCircle,
                        contentDescription = null,
                        tint = MaterialTheme.colorScheme.primary,
                    )
                }
            }
            Text(strategy.description, color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 13.sp)
            LabelValue(label = "적합", value = strategy.fit)
            LabelValue(label = "주의", value = strategy.caution)
        }
    }
}

@Composable
private fun ConditionPanel(
    symbols: String,
    requireVolumeIncrease: Boolean,
    rsiWarningLevel: Float,
    onSymbolsChange: (String) -> Unit,
    onRequireVolumeChange: (Boolean) -> Unit,
    onRsiWarningChange: (Float) -> Unit,
    onSearch: () -> Unit,
    isLoading: Boolean,
) {
    Surface(
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 18.dp),
        color = MaterialTheme.colorScheme.surface,
        shape = MaterialTheme.shapes.medium,
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline),
    ) {
        Column(
            modifier = Modifier.padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Icon(Icons.Rounded.Tune, contentDescription = null, tint = MaterialTheme.colorScheme.primary)
                Spacer(modifier = Modifier.width(8.dp))
                Text("조건 설정", fontSize = 18.sp, fontWeight = FontWeight.Bold)
            }
            OutlinedTextField(
                value = symbols,
                onValueChange = onSymbolsChange,
                label = { Text("종목코드/티커") },
                supportingText = { Text("쉼표, 공백, 줄바꿈으로 여러 종목을 입력할 수 있습니다.") },
                minLines = 2,
                modifier = Modifier.fillMaxWidth(),
            )
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween,
            ) {
                Column(modifier = Modifier.weight(1f)) {
                    Text("거래량 증가 조건", fontWeight = FontWeight.SemiBold)
                    Text(
                        "5일 평균 거래량보다 높은지 함께 확인합니다.",
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        fontSize = 12.sp,
                    )
                }
                Switch(checked = requireVolumeIncrease, onCheckedChange = onRequireVolumeChange)
            }
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                ) {
                    Text("RSI 과열 경고", fontWeight = FontWeight.SemiBold)
                    Text("${rsiWarningLevel.toInt()} 이상", color = MaterialTheme.colorScheme.primary)
                }
                Slider(
                    value = rsiWarningLevel,
                    onValueChange = onRsiWarningChange,
                    valueRange = 55f..90f,
                )
            }
            Button(onClick = onSearch, enabled = !isLoading, modifier = Modifier.fillMaxWidth()) {
                if (isLoading) {
                    CircularProgressIndicator(
                        modifier = Modifier.size(18.dp),
                        strokeWidth = 2.dp,
                        color = MaterialTheme.colorScheme.onPrimary,
                    )
                } else {
                    Icon(Icons.Rounded.Search, contentDescription = null, modifier = Modifier.size(18.dp))
                }
                Spacer(modifier = Modifier.width(8.dp))
                Text("조건검색 실행")
            }
        }
    }
}

@Composable
private fun MessageBanner(message: String) {
    Surface(
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 18.dp),
        color = Color(0xFFFFF8E8),
        shape = MaterialTheme.shapes.medium,
    ) {
        Row(
            modifier = Modifier.padding(12.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalAlignment = Alignment.Top,
        ) {
            Icon(Icons.Rounded.Info, contentDescription = null, tint = Color(0xFF865700))
            Text(message, color = Color(0xFF5F4300), fontSize = 13.sp)
        }
    }
}

@Composable
private fun ResultHeader(count: Int) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 18.dp),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.Bottom,
    ) {
        Column {
            Text("검색 결과", fontSize = 20.sp, fontWeight = FontWeight.Bold)
            Text("조건에 잡힌 이유를 상세에서 검증하세요.", color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 12.sp)
        }
        Text("${count}개", color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold)
    }
}

@Composable
private fun LoadingPanel() {
    Box(
        modifier = Modifier
            .fillMaxWidth()
            .padding(28.dp),
        contentAlignment = Alignment.Center,
    ) {
        CircularProgressIndicator()
    }
}

@Composable
private fun EmptyPanel(onSearch: () -> Unit) {
    Surface(
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 18.dp),
        color = MaterialTheme.colorScheme.surface,
        shape = MaterialTheme.shapes.medium,
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline),
    ) {
        Column(
            modifier = Modifier.padding(18.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Text("현재 표시할 종목이 없습니다.", fontSize = 18.sp, fontWeight = FontWeight.Bold)
            Text(
                "서버 연결과 Toss API 설정을 확인하거나 조건을 조금 완화해보세요.",
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                FilterChip(selected = false, onClick = onSearch, label = { Text("다시 검색") })
                FilterChip(selected = false, onClick = onSearch, label = { Text("RSI 완화") })
                FilterChip(selected = false, onClick = onSearch, label = { Text("거래량 조건 확인") })
            }
        }
    }
}

@Composable
private fun ResultCard(row: ScreenerRow, onClick: () -> Unit) {
    Surface(
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 18.dp)
            .clickable(onClick = onClick),
        color = MaterialTheme.colorScheme.surface,
        shape = MaterialTheme.shapes.medium,
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline),
    ) {
        Column(
            modifier = Modifier.padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Row(verticalAlignment = Alignment.Top) {
                Column(modifier = Modifier.weight(1f)) {
                    Text(row.name, fontSize = 19.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    Text(
                        "${row.symbol} · ${row.market}${row.sector?.let { " · $it" }.orEmpty()}",
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        fontSize = 13.sp,
                    )
                }
                ScoreBadge(row.score, row.scoreTone, row.verdict)
            }
            Row(horizontalArrangement = Arrangement.spacedBy(18.dp)) {
                Metric("현재가", row.close.formatWon())
                Metric("등락률", row.changeRate.formatPercent(), toneForChange(row.changeRate))
                Metric("거래량", row.volume.formatCount())
            }
            ConditionChips(row.passedConditions, row.warningConditions)
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    "상세 검증",
                    color = MaterialTheme.colorScheme.primary,
                    fontWeight = FontWeight.SemiBold,
                    modifier = Modifier.weight(1f),
                )
                Icon(Icons.AutoMirrored.Rounded.KeyboardArrowRight, contentDescription = null, tint = MaterialTheme.colorScheme.primary)
            }
        }
    }
}

@Composable
private fun ScoreBadge(score: Double, tone: String, verdict: String) {
    val color = toneColor(tone)
    Surface(color = color.copy(alpha = 0.12f), shape = MaterialTheme.shapes.small) {
        Column(
            modifier = Modifier.padding(horizontal = 10.dp, vertical = 7.dp),
            horizontalAlignment = Alignment.End,
        ) {
            Text("${score.toInt()}점", color = color, fontWeight = FontWeight.Bold)
            Text(verdict, color = color, fontSize = 11.sp)
        }
    }
}

@Composable
private fun Metric(label: String, value: String, color: Color = MaterialTheme.colorScheme.onSurface) {
    Column {
        Text(label, color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 11.sp)
        Text(value, color = color, fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
    }
}

@Composable
private fun ConditionChips(passed: List<String>, warnings: List<String>) {
    FlowRow(horizontalArrangement = Arrangement.spacedBy(7.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
        passed.take(3).forEach {
            StatusChip(text = it, positive = true)
        }
        warnings.take(2).forEach {
            StatusChip(text = it, positive = false)
        }
    }
}

@Composable
private fun StatusChip(text: String, positive: Boolean) {
    val color = if (positive) Color(0xFF00815F) else Color(0xFF865700)
    val background = if (positive) Color(0xFFE7F8F1) else Color(0xFFFFF4D8)
    Surface(color = background, shape = MaterialTheme.shapes.small) {
        Row(
            modifier = Modifier.padding(horizontal = 8.dp, vertical = 5.dp),
            horizontalArrangement = Arrangement.spacedBy(4.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Icon(
                imageVector = if (positive) Icons.Rounded.CheckCircle else Icons.Rounded.Warning,
                contentDescription = null,
                tint = color,
                modifier = Modifier.size(14.dp),
            )
            Text(text, color = color, fontSize = 12.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}

@Composable
private fun DetailDialog(row: ScreenerRow, onDismiss: () -> Unit) {
    Dialog(onDismissRequest = onDismiss) {
        Surface(
            modifier = Modifier.fillMaxWidth(),
            color = MaterialTheme.colorScheme.surface,
            shape = MaterialTheme.shapes.large,
        ) {
            Column(
                modifier = Modifier
                    .padding(16.dp)
                    .verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(14.dp),
            ) {
                Row(verticalAlignment = Alignment.Top) {
                    Column(modifier = Modifier.weight(1f)) {
                        Text("${row.name} ${row.symbol} 조건 검증", fontSize = 20.sp, fontWeight = FontWeight.Bold)
                        Text(
                            "${row.market}${row.sector?.let { " · $it" }.orEmpty()} · ${row.dataDate ?: "기준일 확인 필요"}",
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            fontSize = 13.sp,
                        )
                    }
                    IconButton(onClick = onDismiss) {
                        Icon(Icons.Rounded.Close, contentDescription = "닫기")
                    }
                }
                ScoreBadge(row.score, row.scoreTone, row.verdict)
                LabelValue("사용 데이터", row.dataSource)
                MovingAverageChart(points = row.chartPoints, marker = row.breakoutMarker)
                Column(verticalArrangement = Arrangement.spacedBy(9.dp)) {
                    Text("조건별 검증", fontSize = 17.sp, fontWeight = FontWeight.Bold)
                    row.conditionChecks.forEach { check ->
                        ConditionCheckItem(check)
                    }
                }
                Text(
                    "모든 신호는 확률 기반 참고 정보이며 최종 판단은 사용자에게 있습니다.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    fontSize = 12.sp,
                )
            }
        }
    }
}

@Composable
private fun ConditionCheckItem(check: ConditionCheck) {
    val positive = check.status == "pass"
    val color = if (positive) Color(0xFF00815F) else Color(0xFF865700)
    Surface(
        color = if (positive) Color(0xFFE7F8F1) else Color(0xFFFFF4D8),
        shape = MaterialTheme.shapes.small,
    ) {
        Column(
            modifier = Modifier.padding(10.dp),
            verticalArrangement = Arrangement.spacedBy(4.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Icon(
                    imageVector = if (positive) Icons.Rounded.CheckCircle else Icons.Rounded.Warning,
                    contentDescription = null,
                    tint = color,
                    modifier = Modifier.size(17.dp),
                )
                Spacer(modifier = Modifier.width(6.dp))
                Text(check.title, color = color, fontWeight = FontWeight.Bold)
            }
            Text(check.summary, color = MaterialTheme.colorScheme.onSurface, fontSize = 13.sp)
            check.actual?.let { Text(it, color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 12.sp) }
            check.benchmark?.let { Text(it, color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 12.sp) }
            check.detail?.let { Text(it, color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 12.sp) }
        }
    }
}

@Composable
private fun SectionTitle(title: String, description: String) {
    Column(modifier = Modifier.padding(horizontal = 18.dp)) {
        Text(title, fontSize = 20.sp, fontWeight = FontWeight.Bold)
        Text(description, color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 12.sp)
    }
}

@Composable
private fun LabelValue(label: String, value: String) {
    Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
        Text(label, color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 11.sp)
        Text(value, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
    }
}

private fun toneColor(tone: String): Color {
    return when (tone) {
        "strong" -> Color(0xFF0064FF)
        "weak" -> Color(0xFF865700)
        else -> Color(0xFF00815F)
    }
}

private fun toneForChange(value: Double): Color {
    return when {
        value > 0 -> Color(0xFFE5484D)
        value < 0 -> Color(0xFF0064FF)
        else -> Color(0xFF17191C)
    }
}

private fun Double.formatWon(): String = "${numberFormat.format(this)}원"

private fun Double.formatPercent(): String = "%+.2f%%".format(this)

private fun Long.formatCount(): String = numberFormat.format(this)

private val numberFormat: NumberFormat = NumberFormat.getNumberInstance(Locale.KOREA)
