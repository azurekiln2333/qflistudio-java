plugins {
    id("com.android.application") version "8.11.1"
}

android {
    namespace = "com.azurekiln.qfli.java.toolchain"
    compileSdk = 36
    ndkVersion = "27.0.12077973"

    defaultConfig {
        applicationId = "com.azurekiln.qfli.java.toolchain"
        minSdk = 29
        targetSdk = 36
        versionCode = 1
        versionName = "17.0.20"

        ndk {
            abiFilters += listOf("arm64-v8a", "x86_64")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    sourceSets.getByName("main") {
        jniLibs.srcDir("../../build/toolchain/jniLibs")
        assets.srcDir("../../build/toolchain/assets")
    }

    packaging {
        jniLibs.useLegacyPackaging = true
        jniLibs.keepDebugSymbols += "**/*.so"
    }

    buildTypes {
        getByName("release") {
            // Remove only the unused generated R class before packaging.
            isMinifyEnabled = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"))

            // Optional AGP VCS metadata is outside the extension inventory.
            vcsInfo {
                include = false
            }
            ndk {
                abiFilters.clear()
                abiFilters += listOf("arm64-v8a", "x86_64")
            }
            signingConfig = signingConfigs.getByName("debug")
        }
    }
}
