package com.stockanaly.mobile.ui

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.stockanaly.mobile.data.AppSettingsRepository
import com.stockanaly.mobile.data.HealthStatus
import com.stockanaly.mobile.data.ScreenerQuery
import com.stockanaly.mobile.data.ScreenerRepository
import com.stockanaly.mobile.data.ScreenerRow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class StrategyOption(
    val id: String,
    val title: String,
    val description: String,
    val fit: String,
    val caution: String,
)

data class ScreenerUiState(
    val baseUrl: String = "",
    val symbols: String = "005930,000660,035420,051910,068270",
    val strategies: List<StrategyOption> = defaultStrategies,
    val selectedStrategyId: String = "ma5_breakout",
    val requireVolumeIncrease: Boolean = true,
    val rsiWarningLevel: Float = 70f,
    val health: HealthStatus? = null,
    val rows: List<ScreenerRow> = emptyList(),
    val selectedRow: ScreenerRow? = null,
    val isLoading: Boolean = false,
    val message: String? = null,
)

val defaultStrategies = listOf(
    StrategyOption(
        id = "ma5_breakout",
        title = "5일선 돌파",
        description = "5일 이동평균선이 20/60/120일선을 위로 통과한 구간을 찾습니다.",
        fit = "단기 흐름이 중기선 위로 전환되는 구간",
        caution = "거래량이 약하거나 RSI가 높으면 변동성에 주의",
    ),
    StrategyOption(
        id = "ma5_prebreakout",
        title = "돌파 임박",
        description = "5일선이 주요 이동평균선에 가까워진 종목을 관찰합니다.",
        fit = "돌파 전 후보를 미리 추적할 때",
        caution = "실제 돌파 전에는 조건이 되돌아갈 수 있음",
    ),
    StrategyOption(
        id = "volume_accumulation",
        title = "거래량 축적",
        description = "가격 변동보다 거래 참여가 먼저 늘어나는 흐름을 봅니다.",
        fit = "관심 증가가 가격보다 먼저 나타나는 구간",
        caution = "뉴스성 거래량은 빠르게 식을 수 있음",
    ),
)

class ScreenerViewModel(application: Application) : AndroidViewModel(application) {
    private val settingsRepository = AppSettingsRepository(application)
    private val screenerRepository = ScreenerRepository()

    private val _uiState = MutableStateFlow(ScreenerUiState())
    val uiState: StateFlow<ScreenerUiState> = _uiState

    init {
        viewModelScope.launch {
            settingsRepository.serverUrl.collect { url ->
                _uiState.update { state -> state.copy(baseUrl = url) }
            }
        }
    }

    fun updateBaseUrl(value: String) {
        _uiState.update { it.copy(baseUrl = value) }
    }

    fun updateSymbols(value: String) {
        _uiState.update { it.copy(symbols = value) }
    }

    fun selectStrategy(id: String) {
        _uiState.update { it.copy(selectedStrategyId = id) }
    }

    fun updateRequireVolumeIncrease(value: Boolean) {
        _uiState.update { it.copy(requireVolumeIncrease = value) }
    }

    fun updateRsiWarningLevel(value: Float) {
        _uiState.update { it.copy(rsiWarningLevel = value) }
    }

    fun checkHealth() {
        val baseUrl = uiState.value.baseUrl.trim()
        if (baseUrl.isBlank()) {
            _uiState.update { it.copy(message = "서버 주소를 입력해주세요.") }
            return
        }
        viewModelScope.launch {
            settingsRepository.saveServerUrl(baseUrl)
            _uiState.update { it.copy(isLoading = true, message = null) }
            screenerRepository.checkHealth(baseUrl)
                .onSuccess { health ->
                    _uiState.update {
                        it.copy(
                            health = health,
                            isLoading = false,
                            message = if (health.actualDataConfigured) "서버 연결이 정상입니다." else health.dataUnavailableMessage,
                        )
                    }
                }
                .onFailure { error ->
                    _uiState.update {
                        it.copy(
                            isLoading = false,
                            message = error.message ?: "서버 연결 상태를 확인해주세요.",
                        )
                    }
                }
        }
    }

    fun search() {
        val state = uiState.value
        val parsedSymbols = parseSymbols(state.symbols)
        if (parsedSymbols.isEmpty()) {
            _uiState.update { it.copy(message = "조회할 종목코드나 티커를 입력해주세요.") }
            return
        }
        viewModelScope.launch {
            settingsRepository.saveServerUrl(state.baseUrl)
            _uiState.update { it.copy(isLoading = true, message = null, rows = emptyList()) }
            val query = ScreenerQuery(
                baseUrl = state.baseUrl,
                symbols = parsedSymbols,
                condition = state.selectedStrategyId,
                requireVolumeIncrease = state.requireVolumeIncrease,
                rsiWarningLevel = state.rsiWarningLevel.toDouble(),
            )
            screenerRepository.search(query)
                .onSuccess { rows ->
                    _uiState.update {
                        it.copy(
                            rows = rows,
                            isLoading = false,
                            message = if (rows.isEmpty()) "현재 조건에 맞는 종목이 없습니다. 조건을 조금 완화해보세요." else null,
                        )
                    }
                }
                .onFailure { error ->
                    _uiState.update {
                        it.copy(
                            isLoading = false,
                            message = error.message ?: "조건검색 결과를 불러올 수 없습니다.",
                        )
                    }
                }
        }
    }

    fun showDetail(row: ScreenerRow) {
        _uiState.update { it.copy(selectedRow = row) }
    }

    fun closeDetail() {
        _uiState.update { it.copy(selectedRow = null) }
    }

    private fun parseSymbols(value: String): List<String> {
        return value
            .split(',', '\n', '\t', ' ')
            .map { it.trim().uppercase() }
            .filter { it.isNotBlank() }
            .distinct()
    }
}
