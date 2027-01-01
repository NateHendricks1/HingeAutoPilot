# Windows setup: emulator, ADB, and Hinge

This guide gets a Pixel emulator running on your Windows PC, puts `adb` on your PATH, and installs Hinge from the Play Store. HingeAutoPilot talks to that emulator from native Windows Python. Run these steps in PowerShell or Command Prompt on Windows itself. WSL is a separate Linux environment and cannot see the emulator the same way, so keep the code, `uv`, and ADB on the Windows side.

You only need this once. After it works, later milestones reuse the same emulator.

## What you are installing

| Piece | Why it is here |
|---|---|
| Android Studio | Official installer for the emulator and the Android SDK |
| Pixel AVD | A virtual phone. AVD means Android Virtual Device |
| Google Play system image | The emulator build that includes the Play Store, so Hinge installs like on a real phone |
| platform-tools (`adb`) | The command-line bridge between your PC and the emulator |
| Hinge | The app this project will read and tap |

## 1. Install Android Studio

1. Download Android Studio from [developer.android.com/studio](https://developer.android.com/studio).
2. Run the installer. Keep the default components, including **Android Virtual Device**.
3. Open Android Studio and finish the setup wizard. The wizard downloads the SDK. That first download is large; leave it running.

The SDK usually lands here:

```text
C:\Users\<you>\AppData\Local\Android\Sdk
```

Android Studio shows the same path under **Settings → Languages & Frameworks → Android SDK**. Copy it; you will use it for PATH.

## 2. Create a Pixel AVD with a Google Play image

Hinge is installed from the Play Store, so the emulator image must include Google Play. Images labeled only **Google APIs** are not enough.

1. On the Android Studio welcome screen, open **More Actions → Virtual Device Manager**. If a project is already open, use **View → Tool Windows → Device Manager**.
2. Click **Create Device** (or the **+** button).
3. Choose a **Phone** profile such as **Pixel 7** or **Pixel 8**, then click **Next**. Prefer a profile that shows the Play Store icon.
4. On the system image screen, pick a recent **Google Play** image (the Play logo, not "Google APIs" alone). If a download arrow is next to it, download it first.
5. Name the device something obvious, for example `Pixel_Hinge`, then click **Finish**.
6. Press the **Play** button next to the AVD and wait until the Android home screen appears.

Leave the emulator window open while you work. Closing it disconnects ADB.

On a typical Intel or AMD PC, an **x86_64** Google Play image is the fast choice. Pick the architecture Android Studio recommends for your machine.

## 3. Put platform-tools (ADB) on PATH

`adb` is the Android Debug Bridge. It is the program that lists devices, opens a shell on the emulator, and lets Python libraries such as uiautomator2 talk to the screen.

1. In Android Studio, open **Settings → Languages & Frameworks → Android SDK → SDK Tools**.
2. Check **Android SDK Platform-Tools** and click **Apply** if it is not already installed.
3. In Windows search, open **Edit the system environment variables**, then **Environment Variables**.
4. Under **User variables**, add or edit:
   - `ANDROID_HOME` = your SDK path, for example `C:\Users\<you>\AppData\Local\Android\Sdk`
5. Edit the user **Path** variable and add:

   ```text
   %ANDROID_HOME%\platform-tools
   ```

6. Close every terminal window and open a new one so PATH reloads.

Check that Windows can find ADB, then that it can see the running emulator:

```powershell
adb version
adb devices
```

`adb devices` should print a line like `emulator-5554    device`. If the list is empty, the emulator is not fully booted, or this terminal was opened before PATH was updated. If the status is `offline` or `unauthorized`, wait for the home screen, or accept the USB debugging prompt on a physical phone.

## 4. Install Hinge from the Play Store

1. In the emulator, open the **Play Store** and sign in with a Google account.
2. Search for **Hinge** (package name `co.hinge.app`) and install it.
3. Open Hinge and log in with the account you will actually use.
4. Stay on the discover feed if you can. Milestone 0's checkpoint is to dump that screen.

Confirm the package is present:

```powershell
adb shell pm path co.hinge.app
```

You should see a `package:` line. If Play Store search cannot find Hinge, the AVD is probably using a Google APIs image without the Play Store. Create a new AVD with a Google Play image.

## 5. Install this project's Python tools (native Windows)

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) in PowerShell if you do not already have it:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Then, from the repo folder:

```powershell
uv sync
uv run python -m hingeautopilot.doctor
```

The doctor command is added in a later commit. After the device helper exists, it checks ADB, the emulator, the uiautomator2 agent, Hinge, and the foreground app.

## Fallback: a cheap physical Android phone over USB

Hinge sometimes refuses to run on an emulator because of device-integrity checks. If that happens, switch to a spare Android phone. The Python code does not change: ADB still sees "a device", and uiautomator2 still reads the same kind of screen.

1. On the phone, open **Settings → About phone** and tap **Build number** seven times to unlock Developer options.
2. Open **Developer options**, turn on **USB debugging**, and connect the phone to the PC with a data USB cable (some charge-only cables will not work).
3. Accept the **Allow USB debugging** prompt on the phone. Check **Always allow from this computer** if you trust the PC.
4. Install Hinge from the Play Store on the phone and log in.
5. In a new PowerShell window:

   ```powershell
   adb devices
   ```

   You want one line with the phone's serial and the status `device`.

Keep the phone unlocked and the screen on while you run doctor or dump the screen. The same `uv run python -m hingeautopilot.doctor` command applies.

## If something fails

- **`adb` is not recognized.** PATH is missing `platform-tools`, or the terminal is stale. Open a new window after editing PATH.
- **`adb devices` is empty.** Start the AVD and wait for the home screen. For a phone, try another cable or USB port and re-accept the debugging prompt.
- **More than one device.** Unplug extras, or set `ANDROID_SERIAL` to the serial you want, for example `emulator-5554`.
- **Hinge will not open on the emulator.** Use the physical-phone fallback above. Later milestones do not depend on the emulator specifically.
