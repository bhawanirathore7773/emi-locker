package com.emilocker.lab
fun main() {
    val token = "a".repeat(43)
    val valid = "http://127.0.0.1:8000/enroll#$token"
    check(EnrollmentLink.token(valid) == token)
    check(EnrollmentLink.token(" $valid ") == token)
    listOf("https://evil.example/enroll#$token", "http://127.0.0.1:8001/enroll#$token", "http://127.0.0.1:8000/enroll?x=1#$token", "http://127.0.0.1:8000/enroll#short", "$valid/", "http://127.0.0.1:8000@evil.com/enroll#$token", "http://127.0.0.1:8000/enroll#${"!".repeat(43)}").forEach { check(EnrollmentLink.token(it) == null) }
    println("9 QR parser checks passed")
}
