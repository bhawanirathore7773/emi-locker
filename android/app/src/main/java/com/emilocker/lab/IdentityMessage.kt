package com.emilocker.lab

object IdentityMessage {
    fun bytes(purpose: String, subject: String, nonce: String = ""): ByteArray =
        "EMI-LAB-IDENTITY-V1\n$purpose\n$subject\n$nonce".toByteArray(Charsets.US_ASCII)
}
