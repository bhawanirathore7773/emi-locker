package com.emilocker.lab

import android.os.Bundle
import android.os.Build
import android.graphics.Color
import android.widget.*
import androidx.activity.ComponentActivity
import com.journeyapps.barcodescanner.ScanContract
import com.journeyapps.barcodescanner.ScanOptions
import org.json.JSONObject
import java.util.concurrent.Executors

class MainActivity : ComponentActivity() {
    // Intentionally memory-only; process restart requires a fresh enrollment.
    companion object {
        private var session: String? = null
        private var device: String? = null
        // No identity recovery after process death; discard any stale lab key.
        init { runCatching { LabIdentity.forget() } }
    }
    private val worker = Executors.newSingleThreadExecutor()
    private lateinit var qr: EditText
    private lateinit var label: EditText
    private lateinit var consent: CheckBox
    private lateinit var shareProfile: CheckBox
    private lateinit var profile: JSONObject
    private lateinit var status: TextView
    private lateinit var enroll: Button
    private lateinit var refresh: Button
    private lateinit var disconnect: Button
    private lateinit var renew: Button
    private lateinit var scan: Button
    private lateinit var supportStatus: TextView
    private lateinit var supportCategory: Spinner
    private lateinit var supportRefresh: Button
    private lateinit var supportSubmit: Button
    private var busy = false
    private val scanner = registerForActivityResult(ScanContract()) { result ->
        result.contents?.let {
            if (EnrollmentLink.token(it) != null) { qr.setText(it); status.text = "QR accepted. Review consent before enrolling." }
            else { qr.setText(""); status.text = "Invalid lab QR. No request sent." }
        }
    }
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(36, 40, 36, 32) }
        fun text(value: String, size: Float = 16f) = TextView(this).apply { text = value; textSize = size; setPadding(0, 12, 0, 12); root.addView(this) }
        fun button(value: String, action: () -> Unit) = Button(this).apply { text = value; setOnClickListener { action() }; root.addView(this) }
        text("EMI Locker", 30f)
        text("Native provisioning lab · SIMULATION ONLY").setTextColor(Color.rgb(150, 75, 0))
        text("No phone restrictions, tracking, or administrator access. You may exit or uninstall at any time.")
        val feature = packageManager.hasSystemFeature("android.software.device_lock")
        fun clean(value: String, limit: Int) = value.filter { it.code >= 32 && it.code != 127 }.trim().take(limit).ifBlank { "Unknown" }
        profile = JSONObject().put("manufacturer", clean(Build.MANUFACTURER, 64))
            .put("brand", clean(Build.BRAND, 64)).put("model", clean(Build.MODEL, 96))
            .put("android_release", clean(Build.VERSION.RELEASE, 32)).put("sdk", Build.VERSION.SDK_INT)
            .put("device_lock_feature", feature).put("share_consent", true)
        text("Local compatibility: ${profile.getString("manufacturer")} / ${profile.getString("model")}\nAndroid ${Build.VERSION.RELEASE} · API ${Build.VERSION.SDK_INT}\nPlatform feature: ${if (feature) "reported present" else "reported absent"}\nFinancing eligibility: UNVERIFIED")
        qr = EditText(this).apply { hint = "Paste enrollment link"; setSingleLine(true); inputType = android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_URI; isSaveEnabled = false; root.addView(this) }
        label = EditText(this).apply { hint = "Demo device label (no personal data)"; setSingleLine(true); filters = arrayOf(android.text.InputFilter.LengthFilter(80)); root.addView(this) }
        consent = CheckBox(this).apply { text = "I agree to register a test label and view simulated status."; root.addView(this) }
        shareProfile = CheckBox(this).apply { text = "Optional: share the above model, brand, Android version and feature flag with the local lab."; isChecked = false; isSaveEnabled = false; root.addView(this) }
        scan = button("Scan QR") { scanner.launch(ScanOptions().setDesiredBarcodeFormats(ScanOptions.QR_CODE).setPrompt("Scan local lab enrollment QR").setBeepEnabled(false)) }
        enroll = button("Enroll demo device") { enrollDevice() }
        refresh = button("Refresh demo status") { refreshStatus() }
        renew = button("Renew demo session") { renewSession() }
        disconnect = button("Disconnect demo session") { disconnectSession() }
        status = text(if (device != null) "Demo identity active. Refresh or renew to view status." else "Not enrolled", 18f)
        text("Customer support", 24f)
        text("Local demo requests only. Submitting a ticket does not change your phone or verify payment. Do not enter personal or financial information.")
        supportCategory = Spinner(this).apply {
            adapter = ArrayAdapter(this@MainActivity, android.R.layout.simple_spinner_dropdown_item,
                CustomerSupport.categories.map { CustomerSupport.categoryLabel(it)!! })
            root.addView(this)
        }
        supportSubmit = button("Submit demo support request") { submitSupport() }
        supportRefresh = button("Refresh support history") { refreshSupport() }
        supportStatus = text("Enroll a demo device to view support history.")
        supportStatus.accessibilityLiveRegion = android.view.View.ACCESSIBILITY_LIVE_REGION_POLITE
        text("Payment history", 24f)
        text("Unavailable: the separate staff payment simulator is not linked to customer identities. No real payments are accepted or verified in this app.")
        setContentView(ScrollView(this).apply { addView(root) })
        updateButtons()
    }
    private fun updateButtons() {
        enroll.isEnabled = !busy && device == null; scan.isEnabled = !busy && device == null
        refresh.isEnabled = !busy && session != null; disconnect.isEnabled = !busy && device != null; renew.isEnabled = !busy && device != null
        supportRefresh.isEnabled = !busy && session != null; supportSubmit.isEnabled = !busy && session != null
        supportCategory.isEnabled = !busy && session != null
        qr.isEnabled = !busy && device == null; label.isEnabled = !busy && device == null; consent.isEnabled = !busy && device == null; shareProfile.isEnabled = !busy && device == null
    }
    private fun runRequest(task: () -> JSONObject, supportRequest: Boolean = false, success: (JSONObject) -> Unit) {
        if (busy) return
        busy = true; updateButtons(); status.text = "Contacting local lab…"
        worker.execute {
            val result = runCatching(task)
            runOnUiThread {
                if (isDestroyed) return@runOnUiThread
                busy = false
                result.fold({ data -> runCatching { success(data) }.onFailure { status.text = "Unexpected lab response" } }, { error -> if (error.message == "Server returned HTTP 401") { session = null; supportStatus.text = "Session invalid. Renew to view support history."; status.text = if (device != null) "Session expired or invalid. Try Renew, or disconnect and enroll again." else "Enrollment proof rejected. Generate a fresh QR and retry." } else { status.text = "Request failed. Check local server and ADB reverse." } })
                if (supportRequest && (status.text.toString().startsWith("Request failed") || status.text == "Unexpected lab response")) {
                    supportStatus.text = "Support result unavailable. Retry after reconnecting; the request may already have been recorded."
                }
                updateButtons()
            }
        }
    }
    private fun enrollDevice() {
        val token = EnrollmentLink.token(qr.text.toString()) ?: run { status.text = "Invalid local enrollment QR"; return }
        val name = label.text.toString().trim()
        if (!consent.isChecked || name.isBlank()) { status.text = "Enter a demo label and confirm consent"; return }
        val payload = JSONObject().put("token", token).put("label", name).put("consent", true)
        if (shareProfile.isChecked) payload.put("profile", profile)
        runRequest({
            LabIdentity.create()
            payload.put("proof", JSONObject().put("public_key", LabIdentity.publicKey()).put("signature", LabIdentity.sign("enroll", token)))
            LabApi.request("/api/lab/identity/enroll", payload)
        }) {
            check(it.getString("mode") == "SIMULATION_ONLY")
            val newDevice = it.getString("id"); val newSession = it.getString("session")
            device = newDevice; session = newSession; supportStatus.text = "Refresh to view support history."; qr.setText(""); consent.isChecked = false; shareProfile.isChecked = false; showState(it)
        }
    }
    private fun refreshStatus() {
        val key = session ?: return
        runRequest({ LabApi.request("/api/mobile/status", session = key) }) { showState(it) }
    }
    private fun showState(data: JSONObject) {
        check(data.getString("mode") == "SIMULATION_ONLY" && data.getString("id") == device)
        val state = when (data.getString("state")) { "ACTIVE" -> "Active (simulated)"; "SIMULATED_LOCKED" -> "Restricted (simulated — phone remains usable)"; "RELEASED" -> "Released (simulated)"; else -> "Unknown" }
        val compatibility = data.optJSONObject("compatibility")
        status.text = "Demo device: ${device}\nStatus: $state\nReported framework: ${compatibility?.optString("framework") ?: "NOT_REPORTED"}\nFinancing eligibility: UNVERIFIED"
    }
    private fun renderTicket(ticket: JSONObject, expectedDevice: String): String {
        val heading = CustomerSupport.ticketText(ticket.getString("id"), ticket.getString("device"), expectedDevice,
            ticket.getString("category"), ticket.getString("status"), ticket.getString("mode"),
            ticket.getBoolean("actual_restoration_verified"), ticket.getBoolean("actual_release_verified"))
        val history = ticket.getJSONArray("history")
        check(history.length() in 1..60)
        val transitions = (0 until history.length()).map { index ->
            CustomerSupport.statusLabel(history.getJSONObject(index).getString("status")) ?: error("Unknown support status")
        }
        return "$heading\nHistory: ${transitions.joinToString(" → ")}"
    }
    private fun refreshSupport() {
        val key = session ?: return
        val id = device ?: return
        supportStatus.text = "Loading support history…"
        runRequest({ JSONObject().put("tickets", LabApi.supportList(key)) }, supportRequest = true) { data ->
            check(device == id && session == key)
            val tickets = data.getJSONArray("tickets")
            check(tickets.length() <= 30)
            supportStatus.text = if (tickets.length() == 0) "No demo requests yet."
                else (0 until tickets.length()).joinToString("\n\n") { renderTicket(tickets.getJSONObject(it), id) }
            status.text = "Support history refreshed. Refresh demo status for device state."
        }
    }
    private fun submitSupport() {
        val key = session ?: return
        val id = device ?: return
        val category = CustomerSupport.categories.getOrNull(supportCategory.selectedItemPosition) ?: return
        supportStatus.text = "Submitting demo request…"
        runRequest({ LabApi.supportCreate(category, key) }, supportRequest = true) { data ->
            check(device == id && session == key)
            supportStatus.text = renderTicket(data, id) + "\n\nRefresh support history to view all requests."
            status.text = "Demo support request recorded. Device access unchanged."
        }
    }
    private fun renewSession() {
        val id = device ?: return
        runRequest({ LabIdentity.prove(id, "renew") }) {
            check(it.getString("mode") == "SIMULATION_ONLY" && it.getString("id") == id)
            session = it.getString("session")
            supportStatus.text = "Session renewed. Refresh support history."
            status.text = "Demo session renewed. Refresh to see status."
        }
    }
    private fun disconnectSession() {
        val id = device ?: return
        // No hidden background agent: local opt-out is immediate, even offline.
        session = null; device = null; busy = true; supportStatus.text = "Disconnected. Support history cleared locally."; updateButtons()
        status.text = "Disconnected locally; attempting server revocation…"
        worker.execute {
            val revoked = runCatching { LabIdentity.prove(id, "disconnect").getBoolean("disconnected") }.getOrDefault(false)
            val deleted = runCatching { LabIdentity.forget() }.isSuccess
            runOnUiThread {
                if (!isDestroyed) {
                    busy = false
                    status.text = if (revoked && deleted) "Disconnected and revoked" else "Disconnected locally. Server revocation or key removal could not be confirmed."
                    updateButtons()
                }
            }
        }
    }
    override fun onDestroy() { worker.shutdownNow(); super.onDestroy() }
}
