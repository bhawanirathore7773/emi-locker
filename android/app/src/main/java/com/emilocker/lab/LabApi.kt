package com.emilocker.lab

import org.json.JSONObject
import org.json.JSONArray
import java.net.HttpURLConnection
import java.net.URL

object LabApi {
    private const val base = "http://127.0.0.1:8000"
    fun request(path: String, body: JSONObject? = null, session: String? = null): JSONObject {
        return JSONObject(exchange(path, body, session))
    }
    fun supportList(session: String): JSONArray = JSONArray(exchange("/api/mobile/support", null, session))
    fun supportCreate(category: String, session: String): JSONObject {
        require(CustomerSupport.categoryLabel(category) != null)
        return JSONObject(exchange("/api/mobile/support", JSONObject().put("category", category), session))
    }
    private fun exchange(path: String, body: JSONObject?, session: String?): String {
        check(BuildConfig.DEBUG)
        require(path in setOf("/api/mobile/enroll", "/api/mobile/status", "/api/mobile/disconnect", "/api/mobile/support", "/api/lab/identity/enroll", "/api/lab/identity/challenge", "/api/lab/identity/prove"))
        val conn = URL(base + path).openConnection() as HttpURLConnection
        try {
            conn.instanceFollowRedirects = false
            conn.connectTimeout = 5000
            conn.readTimeout = 5000
            conn.useCaches = false
            conn.setRequestProperty("Accept", "application/json")
            session?.let { conn.setRequestProperty("Authorization", "Bearer $it") }
            if (body != null) {
                conn.requestMethod = "POST"
                conn.doOutput = true
                conn.setRequestProperty("Content-Type", "application/json")
                conn.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            }
            val status = conn.responseCode
            if (status !in 200..299) throw IllegalStateException("Server returned HTTP $status")
            return conn.inputStream.bufferedReader().use { reader ->
                val result = StringBuilder()
                val buffer = CharArray(4096)
                while (true) {
                    val count = reader.read(buffer)
                    if (count < 0) break
                    check(result.length + count <= 524288) { "Lab response too large" }
                    result.append(buffer, 0, count)
                }
                result.toString()
            }
        } finally { conn.disconnect() }
    }
}
