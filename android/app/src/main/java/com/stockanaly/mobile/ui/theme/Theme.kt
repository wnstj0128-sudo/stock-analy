package com.stockanaly.mobile.ui.theme

import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.Typography
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp

private val StockLightColors = lightColorScheme(
    primary = Color(0xFF0064FF),
    onPrimary = Color.White,
    secondary = Color(0xFF00A887),
    onSecondary = Color.White,
    tertiary = Color(0xFFFFB020),
    onTertiary = Color(0xFF211600),
    error = Color(0xFFE5484D),
    background = Color(0xFFF7F8FA),
    onBackground = Color(0xFF17191C),
    surface = Color.White,
    onSurface = Color(0xFF17191C),
    surfaceVariant = Color(0xFFEDEFF3),
    onSurfaceVariant = Color(0xFF5E6470),
    outline = Color(0xFFD7DBE2),
)

private val StockShapes = Shapes(
    extraSmall = RoundedCornerShape(6.dp),
    small = RoundedCornerShape(8.dp),
    medium = RoundedCornerShape(8.dp),
    large = RoundedCornerShape(8.dp),
    extraLarge = RoundedCornerShape(8.dp),
)

@Composable
fun StockAnalyTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = StockLightColors,
        typography = Typography(),
        shapes = StockShapes,
        content = content,
    )
}
