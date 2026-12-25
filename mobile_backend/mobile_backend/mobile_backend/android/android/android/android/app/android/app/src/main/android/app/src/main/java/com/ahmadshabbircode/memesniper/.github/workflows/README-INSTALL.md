MEME SNIPER

Android control app for the MEME SNIPER backend.

Current version

This is the first Android control-app build. It provides backend connection settings, manual scanner Start/Stop controls, status refresh, and paper-mode selection.

It is not yet a complete trading application. Token analysis, portfolio tracking, alerts, and other advanced features still need to be implemented and tested.

Android APK

1. Open the GitHub Actions tab.
2. Select Build MEME SNIPER APK.
3. Open the latest successful workflow run.
4. Download the "meme-sniper-debug-apk" artifact.
5. Extract the ZIP file on your Android phone.
6. Install "app-debug.apk".

Backend

The backend is configured for deployment through the repository's "render.yaml" file.

After deployment, enter your Render service's HTTPS URL and API key in the Android app.

Safety

- Paper mode is the default.
- Live trading is disabled by the backend.
- Never enter your wallet recovery phrase or private key.
- Test the scanner before considering any real-money activity.
- This software does not guarantee profits or prevent losses.
