# Voice Practice for Android

Native Android shell around the bundled mobile research workspace. It does not contact the Python server. Microphone access is optional. A system document picker allows local PCM WAV import. There is no account, analytics SDK, persistent session database, or INTERNET permission. User-selected source files remain under the control of their owner and file provider.

## Reproduce a build

Use JDK 17, Gradle 8.13 and Android SDK platform 36. From the repository root:

```sh
node --test mobile/signal.test.mjs
gradle -p android lintDebug assembleDebug bundleRelease
```

Install the debug APK on a test device with `adb install -r android/app/build/outputs/apk/debug/app-debug.apk`. The release bundle output is `android/app/build/outputs/bundle/release/app-release.aab`. The build configuration contains no release signing key. CI is configured to produce the debug APK and unsigned bundle. A local unit test is not an Android device test.

## Release checklist

- Test the APK on physical Android devices, especially microphone permission denial, audio routing, screen rotation, backgrounding, file selection, quiet rooms, and clearing reference data. Check TalkBack and large fonts.
- Confirm app ownership and application ID before first Play upload. Create and protect the developer upload key outside this repository. Review dependencies, SDK target, Play testing eligibility, accessibility, privacy policy URL, Data safety and Health apps declarations.
- Verify release signing and device results in the Play internal track before considering a broader release. No Play listing or clinical approval is implied by a successful build.
- Before any patient-facing evaluation, establish the intended use, jurisdiction, clinical oversight, ethics review as applicable, consent, reference-label protocol, false-feedback and abstention endpoints, adverse event handling, and a data governance plan. Do not advertise a cure.
