package com.emilocker.lab

/** Accept only the exact lab enrollment origin. Never follow a scanned URL. */
object EnrollmentLink {
    private val pattern = Regex("http://127\\.0\\.0\\.1:8000/enroll#([A-Za-z0-9_-]{43})")
    fun token(raw: String): String? = pattern.matchEntire(raw.trim())?.groupValues?.get(1)
}
