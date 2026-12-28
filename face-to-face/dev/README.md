# Face2Face local build and test environment

This is the fallback build path when GitHub-hosted Actions cannot allocate a runner.

## Recommended: GitHub Codespaces

1. Open the branch's Codespaces creation page:
   https://github.com/codespaces/new?repo=1489229872&ref=claude%2Fhopeful-archimedes-1xkegq
2. Choose the default machine and press **Create codespace**.
3. Wait for the first-time setup to finish. It installs Java 17, Node 22, Python 3.11, and Android SDK 35.
4. In the Codespaces terminal, run:

   ```bash
   bash face-to-face/dev/verify.sh
   ```

The script runs the server tests, adult-agent tests, JavaScript syntax checks, assembles the Android app, builds a debug APK, and verifies its signature. The APK is written to `face-to-face/FaceToFace-debug.apk`.

## Signing warning

The debug key is generated locally in the Codespace. It is not the same as the signing key used by an existing installed release unless that exact key is deliberately configured. A differently signed APK cannot update an existing installation in place. Do not uninstall the current app or replace its signing key just to test this build.

## GitHub Actions

The repository workflows remain enabled. Their recent failed runs show `runner_id: 0` and zero executed steps, so those failures are occurring before the test/build commands start. This Codespaces path is independent of that runner allocation.
