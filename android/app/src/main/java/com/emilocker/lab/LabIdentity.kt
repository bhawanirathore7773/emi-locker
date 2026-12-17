package com.emilocker.lab

import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import java.security.KeyPairGenerator
import java.security.KeyStore
import java.security.Signature
import java.security.spec.ECGenParameterSpec
import org.json.JSONObject

/** User-initiated, local simulation identity; no hardware identifiers or management privileges. */
object LabIdentity {
    private const val alias = "emi-lab-session-v1"
    private fun store() = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
    private fun encode(bytes: ByteArray) = Base64.encodeToString(bytes, Base64.NO_WRAP)
    fun forget() { store().deleteEntry(alias) }
    fun create() {
        forget()
        KeyPairGenerator.getInstance(KeyProperties.KEY_ALGORITHM_EC, "AndroidKeyStore").apply {
            initialize(KeyGenParameterSpec.Builder(alias, KeyProperties.PURPOSE_SIGN)
                .setAlgorithmParameterSpec(ECGenParameterSpec("secp256r1"))
                .setDigests(KeyProperties.DIGEST_SHA256).build())
        }.generateKeyPair()
    }
    fun publicKey(): String = encode(store().getCertificate(alias).publicKey.encoded)
    fun sign(purpose: String, subject: String, nonce: String = ""): String {
        val privateKey = store().getKey(alias, null) as java.security.PrivateKey
        return encode(Signature.getInstance("SHA256withECDSA").run {
            initSign(privateKey)
            update(IdentityMessage.bytes(purpose, subject, nonce))
            sign()
        })
    }
    fun prove(device: String, purpose: String): JSONObject {
        val payload = JSONObject().put("device", device).put("purpose", purpose)
        val challenge = LabApi.request("/api/lab/identity/challenge", payload)
        check(challenge.getString("mode") == "SIMULATION_ONLY")
        val nonce = challenge.getString("nonce")
        require(Regex("[A-Za-z0-9_-]{43}").matches(nonce))
        return LabApi.request("/api/lab/identity/prove", payload.put("nonce", nonce).put("signature", sign(purpose, device, nonce)))
    }
}
