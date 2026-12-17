package com.emilocker.lab

/** Presentation rules for local support fixtures. No device control. */
object CustomerSupport {
    val categories = listOf("restoration", "payment_dispute", "permanent_release")
    fun categoryLabel(category: String): String? = when(category) {
        "restoration" -> "Access restoration"
        "payment_dispute" -> "Payment dispute"
        "permanent_release" -> "Permanent release"
        else -> null
    }
    fun statusLabel(status: String): String? = when(status) {
        "OPEN" -> "Open"
        "IN_REVIEW" -> "In review"
        "AWAITING_EVIDENCE" -> "Awaiting evidence"
        "SIMULATED_RESOLVED" -> "Simulated resolution recorded (actual access unverified)"
        else -> null
    }
    fun ticketText(id: String, device: String, expectedDevice: String, category: String,
                   status: String, mode: String, actualRestoration: Boolean, actualRelease: Boolean): String {
        require(mode == "SIMULATION_ONLY" && !actualRestoration && !actualRelease)
        require(device == expectedDevice && id.matches(Regex("[0-9a-f]{32}")))
        val name = requireNotNull(categoryLabel(category))
        val label = requireNotNull(statusLabel(status))
        return "Ticket $id\n$name · $label"
    }
}
