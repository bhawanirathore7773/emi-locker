plugins { id("com.android.application"); id("org.jetbrains.kotlin.android") }
android {
    namespace = "com.emilocker.lab"
    compileSdk = 35
    buildToolsVersion = "34.0.0"
    defaultConfig { applicationId = "com.emilocker.lab"; minSdk = 24; targetSdk = 35; versionCode = 5; versionName = "0.1.10" }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    kotlinOptions { jvmTarget = "17" }
    buildFeatures { buildConfig = true }
}
// A lab only. No distributable release variant.
androidComponents { beforeVariants(selector().withBuildType("release")) { it.enable = false } }
dependencies {
    implementation("androidx.activity:activity-ktx:1.9.3")
    implementation("com.journeyapps:zxing-android-embedded:4.3.0")
}
