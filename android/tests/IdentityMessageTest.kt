package com.emilocker.lab
fun main() {
    val t = "a".repeat(43); val d = "0123456789abcdef01234567"; val n = "b".repeat(43)
    check(IdentityMessage.bytes("enroll", t).decodeToString() == "EMI-LAB-IDENTITY-V1\nenroll\n$t\n")
    check(IdentityMessage.bytes("renew", d, n).decodeToString() == "EMI-LAB-IDENTITY-V1\nrenew\n$d\n$n")
    check(!IdentityMessage.bytes("renew", d, n).contentEquals(IdentityMessage.bytes("disconnect", d, n)))
    println("3 identity message checks passed")
}
