package com.stockanaly.mobile.data

import android.content.Context
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import com.stockanaly.mobile.BuildConfig
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.withContext
import org.json.JSONObject

private val Context.settingsDataStore by preferencesDataStore(name = "mobile_settings")

class AppSettingsRepository(private val context: Context) {
    private val serverUrlKey = stringPreferencesKey("server_url")

    val serverUrl: Flow<String> = context.settingsDataStore.data.map { preferences ->
        preferences[serverUrlKey] ?: BuildConfig.DEFAULT_BASE_URL
    }

    suspend fun saveServerUrl(value: String) {
        context.settingsDataStore.edit { preferences ->
            preferences[serverUrlKey] = value.trim().trimEnd('/')
        }
    }
}

class ScreenerRepository {
    suspend fun checkHealth(baseUrl: String): Result<HealthStatus> = withContext(Dispatchers.IO) {
        runCatching {
            parseHealth(request(baseUrl = baseUrl, path = "/api/health", method = "GET"))
        }
    }

    suspend fun search(query: ScreenerQuery): Result<List<ScreenerRow>> = withContext(Dispatchers.IO) {
        runCatching {
            val body = query.toRequestJson()
            parseScreenerRows(
                request(
                    baseUrl = query.baseUrl,
                    path = "/api/screener",
                    method = "POST",
                    body = body,
                ),
            )
        }
    }

    private fun request(baseUrl: String, path: String, method: String, body: String? = null): String {
        val normalizedBaseUrl = baseUrl.trim().trimEnd('/')
        val connection = URL("$normalizedBaseUrl$path").openConnection() as HttpURLConnection
        connection.requestMethod = method
        connection.connectTimeout = 7_000
        connection.readTimeout = 15_000
        connection.setRequestProperty("Accept", "application/json")

        if (body != null) {
            connection.doOutput = true
            connection.setRequestProperty("Content-Type", "application/json; charset=utf-8")
            connection.outputStream.use { output ->
                output.write(body.toByteArray(Charsets.UTF_8))
            }
        }

        val code = connection.responseCode
        val stream = if (code in 200..299) connection.inputStream else connection.errorStream
        val response = stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }.orEmpty()
        connection.disconnect()

        if (code !in 200..299) {
            throw IOException(readErrorMessage(code, response))
        }
        return response
    }

    private fun readErrorMessage(code: Int, body: String): String {
        val detail = runCatching { JSONObject(body).optString("detail") }.getOrNull()
        if (!detail.isNullOrBlank()) return detail
        return "서버 응답을 확인해주세요. HTTP $code"
    }
}
