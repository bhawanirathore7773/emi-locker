package com.emilocker.lab
fun main() {
    val id = "a".repeat(32)
    fun render(device: String = "d1", category: String = "restoration", status: String = "OPEN", mode: String = "SIMULATION_ONLY", restore: Boolean = false, release: Boolean = false, ticket: String = id) =
        CustomerSupport.ticketText(ticket, device, "d1", category, status, mode, restore, release)
    check(CustomerSupport.categories.size == 3)
    check(render().contains("Access restoration · Open"))
    check(render(category = "payment_dispute").contains("Payment dispute"))
    check(render(category = "permanent_release", status = "SIMULATED_RESOLVED").contains("actual access unverified"))
    check(render(status = "AWAITING_EVIDENCE").contains("Awaiting evidence"))
    check(runCatching { render(device = "d2") }.isFailure)
    check(runCatching { render(category = "unknown") }.isFailure)
    check(runCatching { render(status = "UNLOCKED") }.isFailure)
    check(runCatching { render(mode = "LIVE") }.isFailure)
    check(runCatching { render(restore = true) }.isFailure)
    check(runCatching { render(release = true) }.isFailure)
    check(runCatching { render(ticket = "invalid") }.isFailure)
    println("12 customer support presentation checks passed")
}
